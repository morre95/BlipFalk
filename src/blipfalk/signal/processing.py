"""Tider i sekunder från en monoton klocka. Ingen interpolation av RSSI."""

import itertools
import math
from collections import Counter, deque
from dataclasses import dataclass
from statistics import fmean, linear_regression, median, pstdev

FILTERS = ("Rå", "Glidande medel", "EMA", "Adaptiv", "Median", "Kalman")
LEVELS = ("Mycket svag", "Svag", "Måttlig", "God", "Stark", "Mycket stark")
UNKNOWN = "Otillräckliga data"
LOST = "Förlorad signal"


@dataclass(frozen=True)
class Config:
    method: str = "Adaptiv"
    window: float = 4
    minimum: int = 4
    stale: float = 5
    threshold: float = 1.0
    hysteresis: float = 2
    limits: tuple[int, ...] = (-90, -80, -70, -60, -50)

    def __post_init__(self):
        if self.method not in FILTERS or not (
            1 <= self.window <= 60
            and 2 <= self.minimum <= 100
            and 1 <= self.stale <= 120
            and 0 < self.threshold <= 20
            and 0 <= self.hysteresis <= 10
        ):
            raise ValueError("Kontrollera filter, tidsgränser och provantal.")
        if (
            len(self.limits) != 5
            or sorted(set(self.limits)) != list(self.limits)
            or not (-127 <= self.limits[0] and self.limits[-1] <= 20)
        ):
            raise ValueError("Ange fem stigande gränser mellan −127 och 20 dBm.")


@dataclass(frozen=True)
class Sample:
    t: float
    raw: int
    filtered: float
    slope: float | None
    trend: str
    level: int
    peak: int
    gap: bool


def adaptive(previous, last_raw, raw, dt, window):
    """Speed up for sustained changes. Limit the effect of a lone outlier."""
    delta = raw - previous
    prior = last_raw - previous
    agreement = min(abs(delta), abs(prior)) if delta * prior > 0 else 0
    # Two observations on the same side of the estimate are needed for fast
    # tracking. Blend smoothly between quiet (<=2 dB) and fast (>=6 dB).
    weight = min(1.0, max(0.0, (agreement - 2) / 4))
    gain = -math.expm1(-(1.2 + 10.8 * weight) * dt / window)
    limit = max(3.0, 2 * agreement)
    return previous + gain * max(-limit, min(limit, delta))


def trend_input(filtered, raw):
    # Reduce lag on gradual turns without letting raw spikes dominate the fit.
    # Each observation can move its regression input by at most 2 dB.
    return filtered + max(-2, min(2, (raw - filtered) * 2 / 3))


def statistics(samples, start, end):
    """Include leading and trailing silence. Rate denominator is elapsed measurement time."""
    values = [p.raw for p in samples]
    times = [p.t for p in samples]
    dt = [b - a for a, b in itertools.pairwise(times)]
    elapsed = max(0, end - start)
    return {
        "count": len(values),
        "rate": len(values) / elapsed if elapsed else None,
        "minimum": min(values, default=None),
        "maximum": max(values, default=None),
        "mean": fmean(values) if values else None,
        "median": median(values) if values else None,
        "deviation": pstdev(values) if values else None,
        "interval": fmean(dt) if dt else None,
        "longest": max([times[0] - start, *dt, end - times[-1]]) if times else elapsed,
        "age": max(0, end - times[-1]) if times else None,
    }


class Processor:
    def __init__(self, config=Config()):
        self.config = config
        self.window = deque()
        self.samples = []
        self.peak = None
        self.filtered = None
        self.variance = 16
        self.level = None
        self.direction = 0
        self.histogram = Counter()
        self.longest = 0

    def live_stats(self, start, end):
        """Bound work per refresh by the RSSI range even for hour-long sessions."""
        n = len(self.samples)
        if not n:
            return statistics([], start, end)
        first, last = self.samples[0].t, self.samples[-1].t
        levels = sorted(self.histogram)
        mean = sum(k * self.histogram[k] for k in levels) / n
        variance = sum((k - mean) ** 2 * self.histogram[k] for k in levels) / n

        def rank(index):
            for k in levels:
                index -= self.histogram[k]
                if index < 0:
                    return k

        return {
            "count": n,
            "rate": n / (end - start) if end > start else None,
            "minimum": levels[0],
            "maximum": levels[-1],
            "mean": mean,
            "median": (rank(n // 2) + rank((n - 1) // 2)) / 2,
            "deviation": math.sqrt(variance),
            "interval": (last - first) / (n - 1) if n > 1 else None,
            "longest": max(first - start, self.longest, end - last),
            "age": max(0, end - last),
        }

    def reset_peak(self):
        self.peak = None

    def trend(self, now):
        if not self.samples:
            return UNKNOWN
        p = self.samples[-1]
        return LOST if now - p.t >= self.config.stale else p.trend

    def add(self, t, raw):
        if not isinstance(raw, int) or not -127 <= raw <= 20 or not math.isfinite(t):
            return None
        cfg = self.config
        w = self.window
        dt = t - w[-1].t if w else 0
        if w and dt <= 0:
            return None
        gap = dt >= cfg.stale
        while w and (gap or t - w[0].t > cfg.window):
            w.popleft()
        if not w:
            self.variance = 16
            self.level = None
            self.direction = 0
        value = float(raw)
        if w:
            if cfg.method == "Median":
                value = median([p.raw for p in w] + [raw])
            elif cfg.method == "Glidande medel":
                value = fmean([p.raw for p in w] + [raw])
            elif cfg.method == "EMA":
                value = raw + (self.filtered - raw) * math.exp(-3 * dt / cfg.window)
            elif cfg.method == "Adaptiv":
                value = adaptive(self.filtered, w[-1].raw, raw, dt, cfg.window)
            elif cfg.method == "Kalman":
                prediction = self.variance + 12 * dt / cfg.window
                gain = prediction / (prediction + 9)
                self.variance = (1 - gain) * prediction
                value = self.filtered + gain * (raw - self.filtered)
        self.filtered = value
        if self.level is None:
            self.level = sum(value >= v for v in cfg.limits)
        else:
            h = cfg.hysteresis / 2
            while self.level < 5 and value >= cfg.limits[self.level] + h:
                self.level += 1
            while self.level > 0 and value < cfg.limits[self.level - 1] - h:
                self.level -= 1
        slope = None
        trend = UNKNOWN
        if len(w) + 1 >= cfg.minimum and t - w[0].t >= min(1, cfg.window / 2):
            if cfg.method == "Adaptiv":
                ys = [trend_input(p.filtered, p.raw) for p in w] + [trend_input(value, raw)]
            else:
                ys = [p.filtered for p in w] + [value]
            slope = linear_regression([p.t - t for p in w] + [0], ys).slope
            if abs(slope) >= cfg.threshold:
                self.direction = 1 if slope > 0 else -1
            elif slope * self.direction < cfg.threshold * 0.6:
                self.direction = 0
            trend = {-1: "Svagare", 0: "Stabil", 1: "Starkare"}[self.direction]
        self.peak = raw if self.peak is None else max(self.peak, raw)
        sample = Sample(t, raw, value, slope, trend, self.level, self.peak, gap)
        w.append(sample)
        self.histogram[raw] += 1
        self.longest = max(self.longest, dt)
        self.samples.append(sample)
        return sample
