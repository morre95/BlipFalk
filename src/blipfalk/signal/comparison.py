"""Compare live, per-address RSSI distributions across three stationary positions."""

from collections import Counter
from dataclasses import dataclass, field

from blipfalk.bluetooth.base import Observation

MIN_SAMPLES = 4
MIN_SPAN = 3
MIN_DELTA = 8


@dataclass(frozen=True)
class Reading:
    count: int = 0
    median: float | None = None
    low: int | None = None
    high: int | None = None


@dataclass
class Distribution:
    levels: Counter = field(default_factory=Counter)
    first: float | None = None
    last: float | None = None

    def add(self, obs: Observation):
        if self.last is not None and obs.t <= self.last:
            return
        if self.first is None:
            self.first = obs.t
        self.last = obs.t
        self.levels[obs.rssi] += 1

    def summarize(self):
        n = self.levels.total()
        if n < MIN_SAMPLES or self.last - self.first < MIN_SPAN:
            return Reading(n)

        def rank(index):
            for level in sorted(self.levels):
                index -= self.levels[level]
                if index < 0:
                    return level

        # Use outer ranks for quartiles so a noisy small sample is conservative.
        q = (n - 1) // 4
        median = (rank((n - 1) // 2) + rank(n // 2)) / 2
        return Reading(n, median, rank(q), rank(n - 1 - q))


class Comparison:
    """Only keep counters during a measurement. No auto-start between positions."""

    def __init__(self, duration=12):
        self.duration = duration
        self.steps: list[dict[str, Reading]] = []
        self.pending: dict[str, Distribution] = {}
        self.started: float | None = None

    @property
    def done(self):
        return len(self.steps) == 3

    def start(self, now):
        if not self.done and self.started is None:
            self.started = now

    def observe(self, obs: Observation):
        if self.started is None or not self.started <= obs.t < self.started + self.duration:
            return
        if not -127 <= obs.rssi <= 20:
            return
        if obs.address not in self.pending:
            self.pending[obs.address] = Distribution()
        self.pending[obs.address].add(obs)

    def tick(self, now):
        if self.started is not None and now >= self.started + self.duration:
            self.steps.append({k: v.summarize() for k, v in self.pending.items()})
            self.pending.clear()
            self.started = None

    def result(self, address):
        near, far, back = (step.get(address, Reading()) for step in self.steps)
        readings = (near, far, back)
        if any(r.median is None for r in readings):
            return readings, None, False
        delta = min(near.median, back.median) - far.median
        clear = delta >= MIN_DELTA and min(near.low, back.low) > far.high
        return readings, delta, clear
