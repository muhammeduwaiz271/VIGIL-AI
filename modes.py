"""Manual policy selection. A future trusted source can implement current()."""
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Policy:
    width: float
    moderate: float
    high: float
    persistence: float
    repeat: float


MODES = {
    "highway": Policy(.85, 5.5, 2.6, .16, 4),
    "city": Policy(1.12, 4, 2, .32, 9),
    "stationary": Policy(1, 3.5, 2, .36, 7),
}


class ModeSource(Protocol):
    def current(self) -> str: ...


class ManualMode:
    def __init__(self, name):
        self.name = name

    def current(self):
        return self.name

    def key(self, key):
        if key in (49,50,51):
            self.name = tuple(MODES)[key-49]

