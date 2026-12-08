"""The typical person of a run in a year (docs/MODEL.md C7): each variable is the median of its
column over the people of working age (18 <= age < R) in yearly.parquet, taken separately (a
"median person", not a real one), with the world's price, population and N_e.
Used by the ripple (T5) as its starting values and by the test tube (T6) as the builder's defaults.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from lifesim.state import TRAITS  # noqa: E402  (src/ is on the path, see app/__init__.py)

COLS = ["year", "age", "hunger_mean", "skill", "effort_mean", "care_mean", "wage_mean", "lambda_mean", "edu",
        "n_hh", "money_hh", "K_pc", "aspiration", "hh_income_year", "hh_food_year", "n_children",
        *TRAITS, "g_d_child", "g_altruism", "g_b_wealth", "g_theta", "sex"]


def typical(run_dir, year, cfg) -> dict:
    """{var: median} of the run's working-age people in the year nearest to `year` (None = the last)."""
    path = Path(run_dir) / "yearly.parquet"
    if not path.exists():
        raise LookupError("This run's logs were deleted: there is no typical person to take.")
    ys = np.unique(pq.read_table(path, columns=["year"]).column("year").to_numpy())
    y = int(ys[-1]) if year in (None, "") else int(ys[np.argmin(np.abs(ys - int(float(year))))])
    names = pq.read_schema(path).names
    t = pq.read_table(path, columns=[c for c in COLS if c in names], filters=[("year", "=", y)])
    r = {c: t.column(c).to_numpy(zero_copy_only=False).astype(float) for c in t.column_names}
    ok = (r["age"] >= float(cfg.life.adult_age)) & (r["age"] < float(cfg.life.R))
    if not ok.any():
        raise LookupError(f"Nobody of working age lives in year {y}.")
    med = {c: float(np.median(v[ok])) for c, v in r.items() if c != "year"}
    n = max(1, int(round(med["n_hh"])))
    x = {"year": y, "age": med["age"], "h": med["hunger_mean"], "S": med["skill"], "e": med["effort_mean"],
         "t": med["care_mean"], "w_med": med["wage_mean"], "lam": med["lambda_mean"], "E": int(round(med["edu"])),
         "n": n, "m": med["money_hh"], "kappa": med["K_pc"], "K": med["K_pc"] * n, "a": med["aspiration"],
         "y": med["hh_income_year"] / 365.0, "n_c": med.get("n_children", 0.0),
         "traits": {k: med.get(k, 0.5) for k in TRAITS},
         "g": {k: med.get(f"g_{k}", 0.0) for k in ("d_child", "altruism", "b_wealth", "theta")}}
    x.update(world(run_dir, y, cfg))
    x["phi"] = med["hh_food_year"] / (365.0 * x["p"] * n) if x["p"] > 0 else 1.0
    return x


def world(run_dir, year: int, cfg) -> dict:
    """The world of the year: mean food price p and population N (digest/yearly_totals), N_e of the
    last generation (digest/genes; 1000 when there is none)."""
    d = Path(run_dir) / "digest"
    p, N = float(cfg.prices.p_food), float(cfg.malthus.N_ref)
    if (d / "yearly_totals.parquet").exists():
        t = pq.read_table(d / "yearly_totals.parquet", columns=["year", "pop", "p_food"]).to_pandas()
        row = t.iloc[int(np.argmin(np.abs(t["year"].to_numpy() - year)))]
        p, N = float(row["p_food"]), float(row["pop"])
    Ne = 1000.0
    if (d / "genes.parquet").exists():
        g = pq.read_table(d / "genes.parquet", columns=["gen", "Ne"]).to_pandas()
        if not g.empty:
            Ne = float(g.sort_values("gen")["Ne"].iloc[-1])
    return {"p": p, "N": N, "Ne": Ne}
