"""Generate a small SYNTHETIC run folder with the exact output schema of the engine.

This is NOT the model (see docs/MODEL.md); it is a crude yearly-step toy with plausible
numbers, used only to develop and test the analysis code before the real engine exists.

    python analysis/fake_run.py runs/_fake [--n0 300] [--years 60] [--seed 7]
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import yaml

TRAITS = ["I", "D", "A", "W", "P", "C", "G"]
D = 365

CONFIG = {
    "world": {"N0": 300, "seed": 7, "years": 60},
    "life": {"R": 65, "p_b": 0.15, "c_child": 0.3},
    "mortality": {"a_G": 0.0001, "b_G": 0.085},
    "traits": {"rho_T": 0.5, "sigma_T": 0.15},
    "inheritance": {"tau": 0.0},
    "_note": "synthetic run produced by analysis/fake_run.py (not the real model)",
}


class Fake:
    def __init__(self, n0, years, seed):
        self.rng = np.random.default_rng(seed)
        self.years = years
        self.P = {}       # id -> dict(person)
        self.H = {}       # hh id -> dict(money, members set)
        self.next_id = 0
        self.next_hh = 0
        self.events = []  # (day, type, person, other, value, info)
        self.yearly = {k: [] for k in YEARLY_COLS}
        self.daily_rows = []
        self._init_population(n0)

    # ---------------------------------------------------------------- creation
    def new_hh(self, money):
        h = self.next_hh
        self.next_hh += 1
        self.H[h] = {"money": float(money), "members": set(), "K": 0.0, "asp": 1.0}
        return h

    def new_person(self, sex, birth_day, hh, mother=-1, father=-1, traits=None):
        pid = self.next_id
        self.next_id += 1
        if traits is None:
            traits = self.rng.beta(2, 2, size=7)
        self.P[pid] = dict(id=pid, sex=sex, bday=birth_day, hh=hh, partner=-1,
                           mother=mother, father=father, T=traits,
                           skill=float(self.rng.uniform(0.1, 0.4)), alive=True,
                           retired=False, hunger=0.0, H=0.5)
        self.H[hh]["members"].add(pid)
        return pid

    def child_traits(self, m, f):
        mean = (self.P[m]["T"] + self.P[f]["T"]) / 2
        t = 0.5 * mean + 0.5 * 0.5 + self.rng.normal(0, 0.15, 7)
        return np.clip(t, 0, 1)

    def _init_population(self, n0):
        rng = self.rng
        while self.next_id < n0:
            r = rng.random()
            if r < 0.65:  # couple, maybe with kids
                agem = rng.uniform(22, 62)
                agef = np.clip(agem + rng.normal(-2, 3), 19, 70)
                h = self.new_hh(rng.lognormal(np.log(200), 1.0))
                m = self.new_person(1, -agem * D, h)
                f = self.new_person(0, -agef * D, h)
                self.P[m]["partner"], self.P[f]["partner"] = f, m
                for _ in range(rng.integers(0, 4)):
                    ca = agef - rng.uniform(18, 38)
                    if ca > 0.2:
                        c = self.new_person(int(rng.integers(0, 2)), -ca * D, h, f, m,
                                            self.child_traits(f, m))
                        self.P[c]["skill"] = 0.05 + 0.01 * ca
            else:
                age = rng.uniform(18, 80)
                h = self.new_hh(rng.lognormal(np.log(150), 1.0))
                self.new_person(int(rng.integers(0, 2)), -age * D, h)

    # ---------------------------------------------------------------- helpers
    def age(self, pid, day):
        return (day - self.P[pid]["bday"]) / D

    def alive_ids(self):
        return [p for p, v in self.P.items() if v["alive"]]

    def ev(self, day, type_, person, other=-1, value=0.0, info=""):
        self.events.append((int(day), type_, int(person), int(other), float(value), info))

    def rday(self, y):
        return int(y * D + self.rng.integers(0, D))

    # ---------------------------------------------------------------- one year
    def step_year(self, y):
        rng = self.rng
        day_end = (y + 1) * D - 1
        stats = {}  # person -> per-year values
        flows = dict(wages=0.0, pensions=0.0, food=0.0, comfort=0.0, lost=0.0)
        hhstats = {}
        wages_all = []
        # --- economy, household by household
        for h, hd in list(self.H.items()):
            mem = [p for p in hd["members"] if self.P[p]["alive"]]
            if not mem:
                continue
            n = len(mem)
            mpc = hd["money"] / n
            lam = 1.0 / (mpc / 100.0 + 0.3)  # shadow price: high when poor
            income = 0.0
            for p in mem:
                P = self.P[p]
                a = self.age(p, y * D)
                I, Dd, A, W, Pp, C, G = P["T"]
                eff = wage = 0.0
                if 18 <= a < 65:
                    eff = float(np.clip(0.25 + 0.35 * Dd + 0.12 * lam + 0.1 * A
                                        + rng.normal(0, 0.06), 0, 1))
                    P["skill"] = float(np.clip(P["skill"] + 0.3 * (0.5 + I) * eff * (1 - P["skill"]) * 0.3
                                               - 0.05 * P["skill"] * (1 - eff), 0, 1))
                    wage = max(0.0, 1.5 * (0.3 + P["skill"]) * (0.5 + eff)
                               * np.exp(rng.normal(0, 0.15)))
                    wages_all.append(wage)
                    income += wage * D
                    flows["wages"] += wage * D
                elif a < 18:
                    P["skill"] = float(min(1, P["skill"] + 0.01 * (0.5 + I)))
                stats[p] = dict(eff=eff, wage=wage)
            # pensions
            for p in mem:
                if self.age(p, y * D) >= 65:
                    pen = 0.6 * D
                    income += pen
                    flows["pensions"] += pen
            money = hd["money"] + income
            food_need = 0.25 * D * n
            food = min(food_need, money * 0.95)
            money -= food
            Pmean = np.mean([self.P[p]["T"][4] for p in mem])
            Amean = np.mean([self.P[p]["T"][2] for p in mem])
            comfort = money * (0.15 + 0.35 * (1 - Pmean) * (0.5 + Amean))
            comfort = min(comfort, money)
            money -= comfort
            flows["food"] += food
            flows["comfort"] += comfort
            hd["money"] = money
            hd["K"] = hd["K"] * np.exp(-0.002 * D) + comfort / n
            hd["asp"] += 0.3 * (hd["K"] - hd["asp"])
            hunger = float(np.clip(1 - food / food_need, 0, 1))
            hhstats[h] = dict(income=income, food=food, comfort=comfort, lam=lam, hunger=hunger, n=n)
        # --- happiness
        mpcs = {h: self.H[h]["money"] / max(1, len(self.H[h]["members"])) for h in hhstats}
        med = np.median(list(mpcs.values())) if mpcs else 1
        for p in stats:
            P = self.P[p]
            h = P["hh"]
            I, Dd, A, W, Pp, C, G = P["T"]
            hs = hhstats[h]
            H = (0.35 + 0.08 * np.log1p(max(mpcs[h], 0) / 50) + (0.12 + 0.1 * W) * (P["partner"] >= 0)
                 - 0.4 * hs["hunger"] - 0.1 * (1 - C) * np.tanh(np.log((med + 1) / (mpcs[h] + 1)))
                 - 0.1 * stats[p]["eff"] * (1 - G) + rng.normal(0, 0.04))
            P["H"] = float(np.clip(H, 0, 1))
            P["hunger"] = hs["hunger"] * 0.9 + rng.uniform(0, 0.05)
        # --- deaths
        for p in self.alive_ids():
            if p not in stats:
                continue
            a = self.age(p, y * D)
            mu = 0.0001 * np.exp(0.085 * a)
            starving = self.P[p]["hunger"] > 0.5
            if starving:
                mu = mu * 4 + 0.05
            if rng.random() < 1 - np.exp(-mu):
                day = self.rday(y)
                self.die(p, day, "starvation" if starving and rng.random() < 0.7 else "old_age")
        # --- retire events
        for p in self.alive_ids():
            if not self.P[p]["retired"] and self.age(p, day_end) >= 65:
                self.P[p]["retired"] = True
                if self.age(p, y * D) < 65:
                    d = int(self.P[p]["bday"] + 65 * D)
                    self.ev(d, "retire", p, value=65.0)
        # --- leaving home
        for p in self.alive_ids():
            P = self.P[p]
            a = self.age(p, y * D)
            if P["partner"] < 0 and a >= 18 and self.with_parent(p) and rng.random() < 0.18:
                self.leave_home(p, self.rday(y))
        # --- pairing
        singles = [p for p in self.alive_ids() if self.P[p]["partner"] < 0
                   and 18 <= self.age(p, y * D) < 50]
        men = [p for p in singles if self.P[p]["sex"] == 1]
        women = [p for p in singles if self.P[p]["sex"] == 0]
        rng.shuffle(men)
        for m in men:
            if not women or rng.random() > 0.22:
                continue
            cand = women[: 8]
            comp = np.array([1 - np.mean(np.abs(self.P[m]["T"] - self.P[w]["T"]))
                             - 0.03 * abs(self.age(m, y * D) - self.age(w, y * D)) for w in cand])
            w = cand[int(np.argmax(comp + rng.normal(0, 0.05, len(cand))))]
            if self.related(m, w):
                continue
            women.remove(w)
            self.pair(m, w, self.rday(y))
        # --- births
        for f in self.alive_ids():
            P = self.P[f]
            if P["sex"] != 0 or P["partner"] < 0:
                continue
            a = self.age(f, y * D)
            if 18 <= a < 42 and rng.random() < 0.17:
                h = P["hh"]
                day = self.rday(y)
                m = P["partner"]
                c = self.new_person(int(rng.integers(0, 2)), day, h, f, m, self.child_traits(f, m))
                self.P[c]["skill"] = 0.0
                self.ev(day, "birth", c, f, float(m), "")
        # --- snapshot
        mean_wage = float(np.mean(wages_all)) if wages_all else 0.0
        for p in self.alive_ids():
            P = self.P[p]
            h = P["hh"]
            hd = self.H[h]
            n = len(hd["members"])
            hs = hhstats.get(h, dict(income=0, food=0, comfort=0, lam=1, hunger=0))
            st = stats.get(p, dict(eff=0, wage=0))
            row = dict(year=y, id=p, sex=P["sex"], age=int(self.age(p, day_end)), hh=h, n_hh=n,
                       partner=P["partner"], mother=P["mother"], father=P["father"],
                       money_hh=hd["money"], money_pc=hd["money"] / n, K_pc=hd["K"],
                       aspiration=hd["asp"], skill=P["skill"], effort_mean=st["eff"],
                       H_mean=P["H"], hunger_mean=P["hunger"], wage_mean=st["wage"],
                       hh_income_year=hs["income"], hh_food_year=hs["food"],
                       hh_comfort_year=hs["comfort"], lambda_mean=hs["lam"])
            for i, t in enumerate(TRAITS):
                row[t] = float(P["T"][i])
            for k, v in row.items():
                self.yearly[k].append(v)
        self._daily(y, flows, mean_wage)

    def _daily(self, y, flows, mean_wage):
        rows = [i for i in range(len(self.yearly["year"])) if self.yearly["year"][i] == y]
        ages = np.array([self.yearly["age"][i] for i in rows])
        H = np.array([self.yearly["H_mean"][i] for i in rows])
        eff = np.array([self.yearly["effort_mean"][i] for i in rows])
        sk = np.array([self.yearly["skill"][i] for i in rows])
        hung = np.array([self.yearly["hunger_mean"][i] for i in rows])
        lam = np.array([self.yearly["lambda_mean"][i] for i in rows])
        work = (ages >= 18) & (ages < 65)
        n = max(len(rows), 1)
        fc, fw, fr = (ages < 18).mean(), work.mean(), (ages >= 65).mean()
        ev_days = [(e[0], e[1], e[5]) for e in self.events if y * D <= e[0] < (y + 1) * D]
        pop_end = len(rows)
        b_by = np.zeros(D, int)
        d_by = np.zeros(D, int)
        ds_by = np.zeros(D, int)
        for d, t, info in ev_days:
            if t == "birth":
                b_by[d - y * D] += 1
            elif t == "death":
                d_by[d - y * D] += 1
                ds_by[d - y * D] += info == "starvation"
        pop = pop_end - np.cumsum((b_by - d_by)[::-1])[::-1] + (b_by - d_by)
        total_money = sum(h["money"] for h in self.H.values())
        n_hh = len({self.P[p]["hh"] for p in self.alive_ids()})
        n_c = sum(1 for p in self.alive_ids() if self.P[p]["partner"] >= 0) // 2
        rng = self.rng
        for k in range(D):
            nz = lambda v, s=0.02: float(v * (1 + rng.normal(0, s)))
            pk = int(pop[k])
            self.daily_rows.append(dict(
                day=y * D + k, year=(y * D + k) / D, pop=pk, n_households=n_hh,
                n_children=int(round(fc * pk)), n_workers=int(round(fw * pk)),
                n_retired=pk - int(round(fc * pk)) - int(round(fw * pk)),
                births=int(b_by[k]), deaths=int(d_by[k]), deaths_starvation=int(ds_by[k]),
                mean_H=nz(H.mean() if len(H) else 0), mean_hunger=nz(hung.mean() if len(H) else 0),
                mean_effort=nz(eff[work].mean() if work.any() else 0),
                mean_skill=nz(sk[work].mean() if work.any() else 0), mean_wage=nz(mean_wage),
                mean_lambda=nz(lam.mean() if len(lam) else 0), total_money=nz(total_money, 0.005),
                wages=nz(flows["wages"] / D, 0.1), pensions=nz(flows["pensions"] / D, 0.05),
                food_spend=nz(flows["food"] / D, 0.05), comfort_spend=nz(flows["comfort"] / D, 0.1),
                estate_lost=float(flows["lost"] / D), n_couples=n_c))

    # ---------------------------------------------------------------- life events
    def with_parent(self, p):
        P = self.P[p]
        mem = self.H[P["hh"]]["members"]
        return P["mother"] in mem or P["father"] in mem

    def related(self, a, b):
        A, B = self.P[a], self.P[b]
        pa = {A["mother"], A["father"]} - {-1}
        pb = {B["mother"], B["father"]} - {-1}
        return bool(pa & pb) or a in pb or b in pa

    def move(self, p, h):
        self.H[self.P[p]["hh"]]["members"].discard(p)
        self.P[p]["hh"] = h
        self.H[h]["members"].add(p)

    def leave_home(self, p, day):
        old = self.H[self.P[p]["hh"]]
        dowry = 0.15 * old["money"] / max(1, len(old["members"]))
        old["money"] -= dowry
        h = self.new_hh(dowry)
        self.move(p, h)
        self.ev(day, "leave_home", p, value=float(h))

    def pair(self, m, w, day):
        for p in (m, w):
            if self.with_parent(p):
                self.leave_home(p, day)
        hm, hw = self.P[m]["hh"], self.P[w]["hh"]
        if hm != hw:
            others = [q for q in self.H[hw]["members"] if q != w]
            if not others:  # woman alone -> merge into man's household
                self.H[hm]["money"] += self.H[hw]["money"]
                self.H[hw]["money"] = 0.0
                self.move(w, hm)
                del self.H[hw]
            else:  # woman has children from before: man moves in
                if len(self.H[hm]["members"]) == 1:
                    self.H[hw]["money"] += self.H[hm]["money"]
                    self.H[hm]["money"] = 0.0
                    old = hm
                    self.move(m, hw)
                    del self.H[old]
                else:
                    self.move(m, hw)
        self.P[m]["partner"], self.P[w]["partner"] = w, m
        self.ev(day, "pair", m, w)

    def die(self, p, day, cause):
        P = self.P[p]
        P["alive"] = False
        self.ev(day, "death", p, value=self.age(p, day), info=cause)
        if P["partner"] >= 0:
            self.P[P["partner"]]["partner"] = -1
        h = P["hh"]
        hd = self.H[h]
        hd["members"].discard(p)
        alive_mem = [q for q in hd["members"] if self.P[q]["alive"]]
        adults = [q for q in alive_mem if self.age(q, day) >= 18]
        if adults:
            return
        heirs = [c for c, v in self.P.items() if v["alive"] and p in (v["mother"], v["father"])]
        money = hd["money"]
        hd["money"] = 0.0
        if heirs:
            share = money / len(heirs)
            for c in heirs:
                self.H[self.P[c]["hh"]]["money"] += share
                self.ev(day, "inherit", c, p, share)
        else:
            self.ev(day, "estate_lost", p, value=money)
        for c in alive_mem:  # orphans
            targets = [q for q in self.alive_ids() if self.age(q, day) >= 18 and self.P[q]["hh"] != h]
            if not targets:
                continue
            sib = [q for q in targets if self.related(q, c)]
            t = sib[0] if sib else targets[int(self.rng.integers(len(targets)))]
            nh = self.P[t]["hh"]
            self.H[nh]["money"] += self.H[h]["money"]
            self.H[h]["money"] = 0.0
            self.move(c, nh)
            self.ev(day, "orphan_moved", c, value=float(nh))
        if not hd["members"] and hd["money"] == 0:
            del self.H[h]

    def run(self):
        for y in range(self.years):
            self.step_year(y)


YEARLY_COLS = ["year", "id", "sex", "age", "hh", "n_hh", "partner", "mother", "father",
               "money_hh", "money_pc", "K_pc", "aspiration", "skill", "effort_mean", "H_mean",
               "hunger_mean", "wage_mean", "hh_income_year", "hh_food_year", "hh_comfort_year",
               "lambda_mean"] + TRAITS
INT_COLS = {"year", "id", "sex", "age", "hh", "n_hh", "partner", "mother", "father"}


def write(out, f: Fake, n0, years, seed):
    os.makedirs(out, exist_ok=True)
    y = {k: pa.array(v, type=pa.int64() if k in INT_COLS else pa.float64())
         for k, v in f.yearly.items()}
    pq.write_table(pa.table(y), os.path.join(out, "yearly.parquet"))
    ev = sorted(f.events, key=lambda e: e[0])
    pq.write_table(pa.table({
        "day": pa.array([e[0] for e in ev], pa.int64()),
        "year": pa.array([e[0] / D for e in ev], pa.float64()),
        "type": pa.array([e[1] for e in ev], pa.string()),
        "person": pa.array([e[2] for e in ev], pa.int64()),
        "other": pa.array([e[3] for e in ev], pa.int64()),
        "value": pa.array([e[4] for e in ev], pa.float64()),
        "info": pa.array([e[5] for e in ev], pa.string()),
    }), os.path.join(out, "events.parquet"))
    cols = list(f.daily_rows[0].keys())
    pq.write_table(pa.table({c: [r[c] for r in f.daily_rows] for c in cols}),
                   os.path.join(out, "daily.parquet"))
    cfg = json.loads(json.dumps(CONFIG))
    cfg["world"].update(N0=n0, seed=seed, years=years)
    with open(os.path.join(out, "config.yaml"), "w", encoding="utf-8") as fh:
        yaml.safe_dump(cfg, fh, sort_keys=False)
    with open(os.path.join(out, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(seed=seed, years=years, n0=n0, runtime_s=0.0, version="fake-0",
                       n_persons_ever=f.next_id, invariant_errors=0), fh, indent=2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--n0", type=int, default=300)
    ap.add_argument("--years", type=int, default=60)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    f = Fake(a.n0, a.years, a.seed)
    f.run()
    write(a.out, f, a.n0, a.years, a.seed)
    print(f"fake run written to {a.out}: {f.next_id} persons ever, {len(f.events)} events, "
          f"{len(f.yearly['year'])} person-years, {len(f.alive_ids())} alive at end")


if __name__ == "__main__":
    main()
