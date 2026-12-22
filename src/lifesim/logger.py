"""Logs for analysis: events, yearly person snapshots, daily aggregates -> parquet.

Format documented in docs/ARCHITECTURE.md ("Output format").
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import yaml

from . import households as Hh
from .state import GENES, TRAITS


class Logger:
    def __init__(self):
        self.events = {k: [] for k in ("day", "type", "person", "other", "value", "info")}
        self.daily = {}
        self.yearly = {}
        self.pairs = {}        # one row per couple formed: who, and what each perceived of the other

    # ---- events
    def event(self, day, type_, person, other, value, info):
        e = self.events
        e["day"].append(int(day))
        e["type"].append(type_)
        e["person"].append(int(person))
        e["other"].append(int(other))
        e["value"].append(float(value))
        e["info"].append(info)

    # ---- couples formed (for assortative mating)
    def pair(self, row: dict):
        for k, v in row.items():
            self.pairs.setdefault(k, []).append(v)

    # ---- daily aggregates
    def daily_row(self, w):
        st, cfg = w.st, w.cfg
        p, hh = st.p, st.hh
        ids = st.alive_ids()
        hids = st.alive_households()
        age = w.age(ids)
        workers = (age >= cfg.life.adult_age) & (age < cfg.life.R)
        L = w.ledger.today
        row = {
            "day": w.day,
            "year": w.day / 365.0,
            "pop": ids.size,
            "n_households": hids.size,
            "n_children": int((age < cfg.life.adult_age).sum()),
            "n_workers": int(workers.sum()),
            "n_retired": int((age >= cfg.life.R).sum()),
            "births": w.today["births"],
            "deaths": w.today["deaths"],
            "deaths_starvation": w.today["deaths_starvation"],
            "mean_H": _mean(p.H[ids]),
            "mean_hunger": _mean(p.h[ids]),
            "mean_effort": _mean(p.e[ids][workers]),
            "mean_skill": _mean(p.S[ids][workers]),
            "mean_wage": _mean(p.wage[ids][workers]),
            "mean_lambda": w.today.get("mean_lambda", 0.0),
            "p_food": w.p_food,
            "total_money": float(hh.m[hids].sum()),
            "wages": L["wages"],
            "pensions": L["pensions"],
            "food_spend": -L["food"],
            "comfort_spend": -L["comfort"],
            "tuition": -L["tuition"],
            "estate_lost": -L["estate_lost"],
            "n_couples": int((p.partner[ids] >= 0).sum() // 2),
        }
        for k, v in row.items():
            self.daily.setdefault(k, []).append(v)

    # ---- yearly snapshot of every living person, then reset accumulators
    def yearly_snapshot(self, w, year):
        st = w.st
        p, hh = st.p, st.hh
        ids = st.alive_ids()
        hid = p.hh[ids]
        n = np.bincount(hid, minlength=hh.n).astype(float)[hid]
        days = np.maximum(p.acc_days[ids], 1.0)
        workdays = np.maximum(p.acc_workdays[ids], 1.0)
        hdays = np.maximum(hh.acc_days[hid], 1.0)
        cols = {
            "year": np.full(ids.size, year, dtype=np.int64),
            "id": ids,
            "sex": p.sex[ids].astype(np.int64),
            "age": w.age(ids),
            "hh": hid,
            "n_hh": n.astype(np.int64),
            "partner": p.partner[ids],
            "mother": p.mother[ids],
            "father": p.father[ids],
            "money_hh": hh.m[hid],
            "money_pc": hh.m[hid] / n,
            "K_pc": hh.K[hid] / n,
            "aspiration": hh.a[hid],
            "skill": p.S[ids],
            "effort_mean": p.acc_e[ids] / workdays,
            "H_mean": p.acc_H[ids] / days,
            "hunger_mean": p.acc_h[ids] / days,
            "wage_mean": p.acc_w[ids] / workdays,
            "hh_income_year": hh.acc_income[hid],
            "hh_food_year": hh.acc_food[hid],
            "hh_comfort_year": hh.acc_comfort[hid],
            "hh_start_year": hh.m_start[hid],            # these seven: a household's year (MODEL A9.1)
            "hh_inherited_year": hh.acc_inherited[hid],
            "hh_brought_year": hh.acc_brought[hid],
            "hh_food_minors_year": hh.acc_food_minors[hid],
            "hh_tuition_year": hh.acc_tuition[hid],
            "hh_given_year": hh.acc_given[hid],
            "hh_minors": np.bincount(hid, weights=w.age(ids) < w.cfg.life.adult_age, minlength=hh.n)[hid].astype(np.int64),
            "lambda_mean": hh.acc_lam[hid] / hdays,
            "care_mean": p.acc_care[ids] / days,
            "n_children": Hh.living_children(st)[ids],
            "edu": p.edu[ids].astype(np.int64),
            "school": p.school[ids].astype(np.int64),
        }
        for i, t in enumerate(TRAITS):
            cols[t] = p.traits[ids, i]
        for i, gname in enumerate(GENES):
            cols["g_" + gname] = p.genome[ids, i]
        for k, v in cols.items():
            self.yearly.setdefault(k, []).append(np.asarray(v))
        for name in ("acc_e", "acc_H", "acc_h", "acc_w", "acc_days", "acc_workdays", "acc_care"):
            getattr(p, name)[: p.n] = 0.0
        for name in ("acc_income", "acc_food", "acc_comfort", "acc_lam", "acc_days", "acc_inherited",
                     "acc_brought", "acc_food_minors", "acc_tuition", "acc_given"):
            getattr(hh, name)[: hh.n] = 0.0
        hh.m_start[: hh.n] = hh.m[: hh.n]          # the next year starts with what is left

    # ---- write
    def write(self, out: Path, cfg, meta: dict):
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        ev = dict(self.events)
        ev["year"] = [d / 365.0 for d in ev["day"]]
        pq.write_table(pa.table(ev), out / "events.parquet")
        pq.write_table(pa.table({k: np.asarray(v) for k, v in self.daily.items()}), out / "daily.parquet")
        if self.pairs:
            pq.write_table(pa.table({k: np.asarray(v) for k, v in self.pairs.items()}), out / "pairs.parquet")
        if self.yearly:
            pq.write_table(pa.table({k: np.concatenate(v) for k, v in self.yearly.items()}),
                           out / "yearly.parquet")
        with open(out / "config.yaml", "w", encoding="utf-8") as f:
            yaml.safe_dump(cfg.to_dict(), f, sort_keys=False)
        with open(out / "meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)


def _mean(x):
    return float(x.mean()) if x.size else 0.0
