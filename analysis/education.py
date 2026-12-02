"""Education analysis (MODEL.md A14, findings F-006).

Usage: python analysis/education.py runs/edu_s42 runs/edu_s7 ... [--burn 100]
For each run: enrolment in secondary and higher by parents' wealth quintile (household money +
possessions per member at age 14) and by intelligence; "wasted talent" (intelligent children of the
poorest fifth not enrolled); wage premium of each level (adults 30–55).
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from load import Run  # noqa: E402


def analyse(path, burn):
    r = Run(path)
    y, e = r.yearly, r.events
    # parents' wealth when the child is 14 (the year before the decision), ranked within the year
    k14 = (np.floor(y["age"]) == 14) & (y["year"] >= burn)
    ids14 = y["id"][k14]
    wealth = y["money_pc"][k14] + y["K_pc"][k14]
    yr14 = y["year"][k14]
    rank = np.zeros(ids14.size)
    for yy in np.unique(yr14):
        m = yr14 == yy
        order = wealth[m].argsort().argsort()
        rank[m] = (order + 0.5) / m.sum()
    q = np.minimum((rank * 5).astype(int), 4)
    intel = y["I"][k14]
    start = e["type"] == "school_start"
    sec = set(e["person"][start & (e["value"] == 1)].tolist())
    hig = set(e["person"][start & (e["value"] == 2)].tolist())
    in_sec = np.array([i in sec for i in ids14.tolist()])
    in_hig = np.array([i in hig for i in ids14.tolist()])
    out = {"n children": ids14.size}
    for qq in range(5):
        m = q == qq
        out[f"secondary, wealth Q{qq + 1}"] = in_sec[m].mean() if m.any() else np.nan
    for qq in range(5):
        m = q == qq
        out[f"higher, wealth Q{qq + 1}"] = in_hig[m].mean() if m.any() else np.nan
    smart = intel >= np.quantile(intel, 0.75)
    out["secondary, top-25% intelligence, poorest fifth"] = in_sec[smart & (q == 0)].mean()
    out["secondary, top-25% intelligence, richest fifth"] = in_sec[smart & (q == 4)].mean()
    out["wasted talent: smart & poorest, never enrolled"] = 1 - in_sec[smart & (q == 0)].mean()
    # wage premium by completed level (adults 30-55)
    kw = (y["year"] >= burn) & (y["age"] >= 30) & (y["age"] < 55) & (y["wage_mean"] > 0)
    base = y["wage_mean"][kw & (y["edu"] == 0)].mean()
    for E in (1, 2):
        mm = kw & (y["edu"] == E)
        out[f"wage premium edu {E} vs 0"] = y["wage_mean"][mm].mean() / base - 1 if mm.any() else np.nan
    for E in (0, 1, 2):
        out[f"share of adults with edu {E}"] = (kw & (y["edu"] == E)).sum() / kw.sum()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--burn", type=float, default=100)
    a = ap.parse_args()
    res = [analyse(p, a.burn) for p in a.runs]
    print(f"{'':48s}" + "".join(f"{Path(p).name:>11s}" for p in a.runs))
    for k in res[0]:
        print(f"{k:48s}" + "".join(f"{r[k]:11.3f}" if isinstance(r[k], float) else f"{r[k]:11d}" for r in res))


if __name__ == "__main__":
    main()
