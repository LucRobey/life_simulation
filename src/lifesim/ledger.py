"""Money accounting for the open economy (MODEL.md A9).

Every money flow that enters or leaves the world is recorded. Each day:
  total_after - total_before == sum of flows   (exactly, up to float rounding)
"""
import numpy as np

FLOWS = ("wages", "pensions", "food", "comfort", "tuition", "estate_lost", "tax", "help")   # the last two: a village hall (A16)


class LedgerError(AssertionError):
    pass


class Ledger:
    def __init__(self):
        self.today = {k: 0.0 for k in FLOWS}
        self.total_before = 0.0

    def begin_day(self, total_money: float):
        self.today = {k: 0.0 for k in FLOWS}
        self.total_before = total_money

    def flow(self, name: str, amount: float):
        self.today[name] += float(amount)

    def check(self, total_after: float, day: int):
        expected = self.total_before + sum(self.today.values())
        tol = 1e-7 * max(1.0, abs(self.total_before), abs(total_after))
        if not np.isfinite(total_after) or abs(total_after - expected) > tol:
            raise LedgerError(
                f"day {day}: money {total_after:.6f} != expected {expected:.6f} (flows {self.today})")
