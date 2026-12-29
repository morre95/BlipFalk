"""Compare synthetic turn detection and quiet periods at several sampling rates."""

from random import Random
from statistics import mean, median

from blipfalk.signal.lab import movement
from blipfalk.signal.processing import Config, Processor

MARKS = [{"label": "Mot", "t": 0}, {"label": "Från", "t": 20}, {"label": "Mot", "t": 40}]


def run(method, rate, seeds=range(24, 56)):
    delays = []
    quiet_errors = []
    correct = 0
    for seed in seeds:
        rng = Random(seed)
        moving = Processor(Config(method=method))
        for i in range(60 * rate):
            t = i / rate
            offset = t % 20 if int(t // 20) % 2 == 0 else 20 - t % 20
            moving.add(t, round(-82 + offset * 1.7 + rng.gauss(0, 2)))
        segments = movement(moving.samples, MARKS, 60)
        delays.extend(m["delay"] for m in segments[1:] if m["delay"] is not None)
        correct += sum(m["score"] == "Rätt" for m in segments)

        quiet = Processor(Config(method=method))
        for i in range(60 * rate):
            quiet.add(i / rate, round(-70 + rng.gauss(0, 2)))
        false = sum(s.trend in ("Starkare", "Svagare") for s in quiet.samples)
        quiet_errors.append(false / len(quiet.samples))
    return {
        "turns": len(delays),
        "delay": median(delays) if delays else None,
        "false": mean(quiet_errors),
        "correct": correct,
    }


if __name__ == "__main__":
    print("SIMULATION MODE   ·   fyra sekunders fönster   ·   32 frön")
    for rate in (2, 4, 8):
        for method in ("EMA", "Adaptiv"):
            result = run(method, rate)
            print(
                f"{rate} prov/s   {method:8}   {result['turns']}/64 vändningar   "
                f"median {result['delay']} s   fel i vila {result['false']:.1%}   "
                f"{result['correct']}/96 rätt"
            )
