"""Data of the "live world" mockup (app/static/design/liveworld/): one real run, compact.

The app must be running on the run asked for:
    python analysis/export_liveworld_mockup.py --app http://localhost:8766 --run <run id>
Writes app/static/design/liveworld/data.json. The mockup only reads it; the app never does.
"""
import argparse
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "app" / "static" / "design" / "liveworld" / "data.json"
WORDS = {"money": "Money", "body": "Body", "mind": "Mind", "family": "Family", "learning": "Learning", "genes": "Genes"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", default="http://localhost:8766")
    ap.add_argument("--run", required=True)
    a = ap.parse_args()

    def get(path, **q):
        with urllib.request.urlopen(f"{a.app}/api/{path}?{urllib.parse.urlencode({'run': a.run, **q})}") as r:
            return json.load(r)

    def series(sid):
        d = get("series/" + urllib.parse.quote(sid), split="none")
        s = d["series"][0]
        return {"title": d["title"], "unit": d.get("unit") or "", "x": d["x"],
                "y": [None if v is None else round(v, 4) for v in s["y"]]}

    def name(pid):
        hit = [p for p in get(f"runs/{a.run}/search", q=pid)["results"] if str(p["id"]) == str(pid)]
        return hit[0]["name"] if hit else f"#{pid}"

    scene, money = get("scene/years"), get("lens/money")
    rules, findings = get("scene/rules"), get("scene/findings")
    says = {i["open"]: i["value"].split(" · ", 1)[-1] for g in rules["lists"] for i in g["items"] if "open" in i}
    data = {
        "ctx": scene["context"], "every": scene["sample_every"],
        "years": [{"year": r["year"], "pop": r["pop"], "trees": r["trees"], "graves": r["graves"]} for r in scene["timeline"]],
        # a home: [household, condition 0-4, everyone ate, slot, wealth class, [[person, H %, slump %, need], ...]]
        "homes": [[[h[0], h[1], h[2], slot[h[0]][0], slot[h[0]][1:], [m[:4] for m in h[3]]] for h in homes]
                  for homes, slot in ((hs, {v[0]: (v[2], *next(w[1:] for w in ml if w[0] == v[0])) for v in vl})
                                      for hs, vl, ml in zip(scene["homes"], scene["lens"]["at"], money["at"]))],
        # a person: [0 woman or 1 man, year of birth, year of death or null, name]
        "people": {pid: [*p[:3], name(pid)] for pid, p in scene["people"].items()},
        "money": {"names": money["names"], "years": [{k: y[k] for k in ("share", "n", "bridges")} for y in money["years"]], "used": money["used"]},
        "places": {o["id"]: {"title": o["sheet"]["title"], "claim": o["sheet"]["claim"], "series": series(o["sheet"]["series"][0])}
                   for o in scene["objects"] if o["sheet"].get("series")},
        # the time bar: happiness is the number of today's time bar (everyone, end of the year), read from its sentence
        "bar": {k: series(s) for k, s in (("gini", "gini_wealth"), ("food", "p_food"))}
               | {"happy": {"y": [float(re.search(r"happiness ([\d.]+)", r["say"])[1]) for r in scene["timeline"]]}},
        "rules": [{"id": o["id"], "label": o["label"], "topic": o["topic"], "word": WORDS[o["topic"]], "say": says.get(o["id"], "")}
                  for o in rules["objects"] if o["kind"] == "hut"],
        "edges": [[e["from"], e["to"], e["via"]] for e in rules["edges"]],
        "flags": [{k: o[k] for k in ("id", "place", "verdict", "word", "topic")} | {"claim": o["sheet"]["claim"]}
                  for o in findings["objects"] if o["kind"] == "flag"],
    }
    OUT.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"{OUT}: {OUT.stat().st_size / 1e3:.0f} kB, {len(data['people'])} people, {len(data['homes'])} years")


if __name__ == "__main__":
    main()
