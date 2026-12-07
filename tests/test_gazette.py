"""M11: the Gazette's rules and issues (docs/APP.md 9.4), on a synthetic run (analysis/fake_run.py).

Every printed number of three rules (the oldest death, the largest inheritance, the longest couple),
of the hungry year and of the numbers box is recomputed here from the logs, by hand."""
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from app_fixtures import ROOT  # noqa: I001 (puts analysis/ and src/ on the path first)
import fake_run
import gazette as GZ
from load import Run
from settings import app_settings

SETTINGS = app_settings()


@pytest.fixture(scope="module")
def fake(tmp_path_factory):
    path = tmp_path_factory.mktemp("gz") / "fake_s7"
    f = fake_run.Fake(200, 60, 7)
    f.run()
    fake_run.write(str(path), f, 200, 60, 7)
    # add deaths of hunger: 3 in year 24 and 1 in year 27 (the fake engine has none)
    ev = pq.read_table(path / "events.parquet").to_pydict()
    for day, pid in ((24 * 365 + 10, 3), (24 * 365 + 40, 5), (24 * 365 + 90, 8), (27 * 365 + 5, 11)):
        for k, v in (("day", day), ("year", day / 365), ("type", "death"), ("person", pid), ("other", -1),
                     ("value", 50.0), ("info", "starvation")):
            ev[k].append(v)
    pq.write_table(pa.table(ev), path / "events.parquet")
    return path


@pytest.fixture(scope="module")
def gz(fake):
    return GZ.compute(fake, SETTINGS)


def stories(gz):
    for i in gz["issues"]:
        for s in ([i["lead"]] if i["lead"] else []) + i["shorts"]:
            yield i, s


def test_issues_cover_the_run_in_decades(gz):
    iss = gz["issues"]
    assert [i["issue"] for i in iss] == list(range(6))
    assert [i["years"] for i in iss] == [[10 * k, 10 * k + 9] for k in range(6)]
    for i in iss:
        if i["quiet"]:
            assert i["lead"] is None and i["shorts"] == []
        else:
            assert len(i["shorts"]) >= 2 and len(i["shorts"]) <= SETTINGS["gazette"]["short_max"]
            page = [i["lead"]] + i["shorts"]
            order = SETTINGS["gazette"]["rules"]
            assert [(-s["score"], order.index(s["rule"])) for s in page] == sorted((-s["score"], order.index(s["rule"])) for s in page)
            assert len({s["rule"] for s in page}) == len(page)                     # one story per rule
            assert all(s["why"].startswith("chosen because: ") for s in page)


def test_the_score_is_the_percentile_within_the_rule(fake):
    run = Run(str(fake))
    F = GZ.Facts(run, SETTINGS["gazette"])
    gz = GZ.compute(fake, SETTINGS)
    for rule in SETTINGS["gazette"]["rules"]:
        vals = []
        for k in range(F.n_issues):
            cs = GZ.RULES[rule](F, k, 10 * k, 10 * k + 10)
            if cs:
                vals.append(max(c["value"] for c in cs))
        for _, s in stories(gz):
            if s["rule"] == rule:
                assert s["score"] == pytest.approx(sum(v <= s["value"] + 1e-9 for v in vals) / len(vals))


def test_oldest_death_by_hand(fake, gz):
    ev = pq.read_table(fake / "events.parquet").to_pydict()
    seen = 0
    for i, s in stories(gz):
        if s["rule"] != "oldest":
            continue
        y0, y1 = i["years"][0], i["years"][1] + 1
        deaths = [(a, p) for t, yr, a, p in zip(ev["type"], ev["year"], ev["value"], ev["person"])
                  if t == "death" and y0 <= math.floor(yr) < y1]
        age, pid = max(deaths, key=lambda d: (d[0], -d[1]))
        assert s["value"] == pytest.approx(age)
        assert s["people"][0]["id"] == pid
        assert str(math.floor(age)) in s["title"]
        assert str(math.floor(age)) in s["text"] and s["people"][0]["name"] in s["text"] + s["title"]
        seen += 1
    assert seen >= 2


def test_largest_inheritance_by_hand(fake, gz):
    ev = pq.read_table(fake / "events.parquet").to_pydict()
    seen = 0
    for i, s in stories(gz):
        if s["rule"] != "inheritance":
            continue
        y0, y1 = i["years"][0], i["years"][1] + 1
        tot, heirs = {}, {}
        for t, yr, p, o, v in zip(ev["type"], ev["year"], ev["person"], ev["other"], ev["value"]):
            if t == "inherit" and y0 <= math.floor(yr) < y1:
                tot[o] = tot.get(o, 0) + v
                heirs.setdefault(o, []).append(p)
        dead = max(tot, key=lambda d: (tot[d], -d))
        assert s["value"] == pytest.approx(tot[dead])
        assert s["people"][0]["id"] == dead
        assert GZ.money(tot[dead]) in s["title"] + s["text"]
        assert {p["id"] for p in s["people"][1:]} <= set(heirs[dead])
        n = len(heirs[dead])
        assert (f"{n} heir" in s["title"] + s["text"]) or n == 1 or "went to" in s["text"]
        seen += 1
    assert seen >= 2


def test_longest_couple_by_hand(fake, gz):
    y = pq.read_table(fake / "yearly.parquet").to_pydict()
    together = {}
    for yr, i, sex, p in zip(y["year"], y["id"], y["sex"], y["partner"]):
        if sex == 0 and p >= 0:
            together.setdefault((i, p), []).append(yr)
    seen = 0
    for iss, s in stories(gz):
        if s["rule"] != "couple":
            continue
        end = iss["years"][1]
        alive = {c: sum(t <= end for t in yrs) for c, yrs in together.items() if end in yrs}
        best = max(alive, key=lambda c: (alive[c], -c[0]))
        assert s["value"] == alive[best]
        assert [p["id"] for p in s["people"]] == list(best)
        assert str(alive[best]) in s["title"] + s["text"]
        assert str(min(together[best])) in s["text"] or str(alive[best]) in s["title"]
        seen += 1
    assert seen >= 2


def test_hungry_year_by_hand(gz):
    iss = gz["issues"][2]
    s = next((x for _, x in stories({"issues": [iss]}) if x["rule"] == "hungry"), None)
    assert s is not None
    assert s["value"] == 3 and s["years"] == [24]
    assert [p["id"] for p in s["people"]] == [3, 5, 8]
    assert "24" in s["title"] + s["text"] and "3" in s["title"] + s["text"]


def test_numbers_box_by_hand(fake, gz):
    d = pq.read_table(fake / "daily.parquet").to_pydict()
    y = pq.read_table(fake / "yearly.parquet").to_pydict()
    for i in gz["issues"]:
        y0, y1 = i["years"][0], i["years"][1] + 1
        days = [k for k, yr in enumerate(d["year"]) if y0 <= math.floor(yr) < y1]
        assert i["raw"]["births"] == sum(d["births"][k] for k in days)
        assert i["raw"]["deaths"] == sum(d["deaths"][k] for k in days)
        assert i["raw"]["alive"] == sum(1 for yr in y["year"] if yr == y1 - 1)
        H = [h for yr, h in zip(y["year"], y["H_mean"]) if yr == y1 - 1]
        assert i["raw"]["H"] == pytest.approx(np.mean(H))
        rows = dict(i["numbers"])
        assert rows["Births"] == f"{i['raw']['births']:,.0f}" and rows[f"People alive (year {y1 - 1})"] == f"{i['raw']['alive']:,}"
        assert all(isinstance(a, str) and isinstance(b, str) for a, b in i["numbers"])   # [label, value] pairs


def test_headlines_are_stable_and_seeded(fake, gz):
    again = GZ.compute(fake, SETTINGS)
    assert [s["title"] for _, s in stories(again)] == [s["title"] for _, s in stories(gz)]
    F = GZ.Facts(Run(str(fake)), SETTINGS["gazette"])
    picks = {F.pick(k, r, 3) for k in range(6) for r in GZ.RULES}
    assert len(picks) > 1                                   # the templates do vary
    for _, s in stories(gz):
        for p in s["people"]:
            assert p["name"] == F.name(p["id"]) and p["name"] in s["title"] + s["text"]


def test_the_cache_follows_the_digest_version(fake, tmp_path):
    gz1 = GZ.load(fake, SETTINGS)
    path = fake / "digest" / "gazette.json"
    assert path.exists() and gz1["key"]["digest_version"] == 0
    stamp = path.stat().st_mtime_ns
    GZ.load(fake, SETTINGS)
    assert path.stat().st_mtime_ns == stamp                   # read from the cache
    (fake / "digest" / "meta.json").write_text(json.dumps({"digest_version": 99}), encoding="utf-8")
    gz2 = GZ.load(fake, SETTINGS)
    assert gz2["key"]["digest_version"] == 99
    (fake / "digest" / "meta.json").unlink()
    assert [i["lead"] and i["lead"]["title"] for i in gz2["issues"]] == [i["lead"] and i["lead"]["title"] for i in gz1["issues"]]
    lst = GZ.listing(gz2)
    assert lst[0]["lead"] == ("A quiet decade" if gz2["issues"][0]["quiet"] else gz2["issues"][0]["lead"]["title"])


def real_run(name):
    for base in (os.environ.get("LIFESIM_RUNS"), ROOT / "runs", ROOT.parents[2] / "runs"):
        if base and (Path(base) / name / "yearly.parquet").exists():
            return Path(base) / name
    return None


@pytest.mark.skipif(real_run("fstable_s42") is None, reason="the reference run fstable_s42 is not here")
def test_done_when_on_fstable_s42():
    t0 = time.time()
    gz = GZ.compute(real_run("fstable_s42"), SETTINGS)
    dt = time.time() - t0
    iss = gz["issues"]
    assert len(iss) == 30 and dt < 15
    quiet = sum(i["quiet"] for i in iss)
    assert quiet <= 0.1 * len(iss)
    assert all(i["quiet"] or (i["lead"] and len(i["shorts"]) >= 2) for i in iss)
