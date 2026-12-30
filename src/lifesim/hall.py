"""The village hall's books (MODEL.md A16): coins, land, harvest. State only; the rules are in systems/."""
from dataclasses import dataclass


@dataclass
class Hall:
    coins: float = 0.0             # above 0 a grain store, below 0 a debt
    land: float = 0.0              # people the cleared land feeds, on top of malthus.N_ref
    q: float = 1.0                 # this year's harvest
    year_wages: float = 0.0        # a year of the village's wages (moving average)
    bankrupt: int = -1             # the day nobody lent any more, -1 = never
    taxes: float = 0.0             # everything since the books were opened
    spent_land: float = 0.0
    spent_help: float = 0.0
    spent_bread: float = 0.0
    interest: float = 0.0

    def balance(self) -> float:
        """What the coins must be: taxes - land - help - bread - interest."""
        return self.taxes - self.spent_land - self.spent_help - self.spent_bread - self.interest

    def close(self):
        """No hall any more: its store and its debt are gone. The cleared land stays."""
        self.coins = self.taxes = self.spent_land = self.spent_help = self.spent_bread = self.interest = 0.0


def on(cfg) -> bool:
    return bool("village" in cfg and cfg.village.enabled)


def keep(cfg) -> float:
    """The share of a wage the worker takes home, 1 - tau (1 without a village hall)."""
    return 1.0 - cfg.village.tau if on(cfg) else 1.0
