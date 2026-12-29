"""Styrda prov med separat tidsbas, filter och provserie per steg."""

from dataclasses import asdict
from statistics import median

from .processing import Processor, statistics

TESTS = ("Grundtest", "Låst skärm", "Upptäckbarhet", "Avstånd", "Rörelse", "Stabilitet")
POSITIONS = [
    "0,5 m",
    "1 m",
    "2 m",
    "3 m",
    "5 m",
    "10 m (valfritt)",
    "Angränsande rum",
    "Stängd dörr",
    "Under soffkudde",
]
LOCK = "Lås telefonen och stäng Bluetooth-inställningarna."
INSTRUCTIONS = [
    "Lägg mobilen nära datorn. Välj en kandidat i skannern och beskriv hur du känner igen den.",
    LOCK + " Låt den ligga still i fem minuter.",
    "Behåll samma plats under båda stegen. Ändra bara skärmläget.",
    LOCK + " Flytta datorn till varje angiven position innan du startar steget.",
    LOCK + " Markera Mot eller Från varje gång du börjar röra datorn. Växla håll flera gånger.",
    LOCK + " Kontrollera identiteten igen vid slutet. Byt aldrig till en ny adress.",
]
COMMON = (
    "PASS kräver styrkt identitet. Avbrott i hårdvaran eller oklar identitet ger INCONCLUSIVE. "
)
CRITERIA = [
    "PASS vid minst 4 prov. PARTIAL vid 1–3. FAIL vid 0.",
    "PASS vid ≥ 0,2 prov/s, högst 15 s lucka och färsk slutsignal. PARTIAL vid viss synlighet, FAIL vid 0 prov.",
    "PASS om båda lägena har ≥ 0,2 prov/s och färsk slutsignal. PARTIAL om något syns, FAIL vid 0 prov.",
    "Minst tre avstånd med ≥ 4 prov var krävs. PASS om medianen faller ≥ 6 dB från närmast till längst, PARTIAL vid mindre fall, FAIL annars.",
    "Minst tre markeringar krävs. PASS vid ≥ 75 % rätt och PARTIAL vid ≥ 40 %. Färre ger FAIL. Helt osäkert ger INCONCLUSIVE.",
    "PASS vid ≥ 0,2 prov/s, högst 15 s lucka och färsk slutsignal. PARTIAL vid viss synlighet, FAIL vid 0. Bekräfta på nytt efter testet.",
]


def plan(index, minutes=5):
    return [
        (["Nära datorn"], 60),
        (["Låst"], 300),
        (["Bluetooth-inställningar öppna", "Låst"], 60),
        (POSITIONS, 30),
        (["Rörelse"], 60),
        (["Låst"], minutes * 60),
    ][index]


def movement(samples, marks, end):
    directions = [m for m in marks if m["label"] in ("Mot", "Från")]
    results = []
    for i, m in enumerate(directions):
        until = directions[i + 1]["t"] if i + 1 < len(directions) else end
        region = [p for p in samples if m["t"] <= p.t < until]
        expected = "Starkare" if m["label"] == "Mot" else "Svagare"
        delay = next((round(p.t - m["t"], 2) for p in region if p.trend == expected), None)
        votes = [p.trend for p in region if p.t >= m["t"] + 1]
        correct = votes.count(expected)
        wrong = votes.count("Svagare" if expected == "Starkare" else "Starkare")
        score = (
            "Rätt" if correct > len(votes) / 2 else "Fel" if wrong > len(votes) / 2 else "Osäker"
        )
        results.append(dict(**m, score=score, delay=delay))
    return results


def evaluate(index, results, valid):
    if not valid or not results:
        return "INCONCLUSIVE", "Mätningen är ofullständig eller identiteten är osäker."
    results = [r for r in results if not r["skipped"]]
    if not results:
        return "INCONCLUSIVE", "Alla positioner hoppades över."
    stats = [r["stats"] for r in results]
    count = sum(s["count"] for s in stats)
    if not count and index not in (3, 4):
        return "FAIL", "Inga RSSI-observationer för vald identifierare under provet."
    if index == 0:
        return ("PASS" if count >= 4 else "PARTIAL"), f"{count} observationer nära datorn."
    if index == 3:
        measured = [
            r["stats"]["median"]
            for r in results
            if r["step"] in POSITIONS[:6] and r["stats"]["count"] >= 4
        ]
        if len(measured) < 3:
            return "INCONCLUSIVE", "För få jämförbara positioner."
        diff = measured[0] - measured[-1]
        return (
            "PASS" if diff >= 6 else "PARTIAL" if diff > 0 else "FAIL"
        ), f"Medianens fall från första till sista avståndet är {diff:.1f} dB."
    if index == 4:
        moves = results[0]["movement"]
        right = sum(m["score"] == "Rätt" for m in moves)
        wrong = sum(m["score"] == "Fel" for m in moves)
        delays = [m["delay"] for m in moves if m["delay"] is not None]
        message = f"{right} rätt, {wrong} fel, {len(moves) - right - wrong} osäkra."
        if delays:
            message += f" Fördröjning i median {median(delays):.1f} s."
        if len(moves) < 3 or not (right + wrong):
            return "INCONCLUSIVE", message
        ratio = right / len(moves)
        return ("PASS" if ratio >= 0.75 else "PARTIAL" if ratio >= 0.4 else "FAIL"), message
    if index == 2:
        good = all(r["fresh"] and (r["stats"]["rate"] or 0) >= 0.2 for r in results)
        note = " · ".join(
            f"{r['step']} {r['stats']['count']} prov, slut {'ja' if r['fresh'] else 'nej'}"
            for r in results
        )
        if stats[0]["count"] and not stats[-1]["count"]:
            note += ". Endast tillfällig synlighet med öppna inställningar."
        return ("PASS" if good else "PARTIAL"), note
    good = results[0]["fresh"] and stats[0]["longest"] <= 15 and (stats[0]["rate"] or 0) >= 0.2
    return ("PASS" if good else "PARTIAL"), "Färsk signal vid slutet." if results[0][
        "fresh"
    ] else "Ingen färsk slutsignal."


class Experiment:
    def __init__(self, index, minutes, config, meta):
        self.index = index
        self.steps, self.duration = plan(index, minutes)
        self.config = config
        self.meta = meta
        self.results = []
        self.errors = []
        self.state = "ready"
        self.elapsed = 0
        self.started = 0
        self.processor = Processor(config)
        self.marks = []
        self.uncertain = False
        self.rechecked = False

    @property
    def step(self):
        return self.steps[len(self.results)] if len(self.results) < len(self.steps) else "Klart"

    def seconds(self, now):
        return min(
            self.duration, self.elapsed + (now - self.started if self.state == "running" else 0)
        )

    def start(self, now):
        if self.state not in ("ready", "paused"):
            return
        self.started = now
        self.state = "running"

    def add(self, obs):
        if (
            self.state == "running"
            and obs.t >= self.started
            and self.seconds(obs.t) < self.duration
        ):
            self.processor.add(self.seconds(obs.t), obs.rssi)

    def mark(self, now, label):
        if self.state == "running":
            self.marks.append({"t": self.seconds(now), "label": label})

    def pause(self, now):
        if self.state == "running":
            self.mark(now, "Paus")
            self.elapsed = self.seconds(now)
            self.state = "paused"
            # Do not let a filter or regression span a manual pause.
            self.processor.window.clear()

    def tick(self, now):
        if self.state == "running" and self.seconds(now) >= self.duration:
            self.finish(now)

    def finish(self, now, skip=False, error=""):
        if self.state == "done":
            return
        if error:
            self.errors.append(error)
        end = self.seconds(now)
        samples = self.processor.samples
        stats = statistics(samples, 0, end)
        fresh = stats["age"] is not None and stats["age"] < self.config.stale
        self.results.append(
            {
                "step": self.step,
                "duration": end,
                "skipped": skip,
                "stats": stats,
                "fresh": fresh,
                "marks": self.marks,
                "movement": movement(samples, self.marks, end),
                "series": samples,
            }
        )
        self.state = "done" if error or len(self.results) == len(self.steps) else "ready"
        self.elapsed = 0
        self.processor = Processor(self.config)
        self.marks = []

    @property
    def verified(self):
        return (
            self.meta["verified"]
            and not self.uncertain
            and (self.index != 5 or self.state != "done" or self.rechecked)
        )

    def outcome(self):
        if self.errors:
            return "INCONCLUSIVE", " · ".join(self.errors)
        if self.meta.get("discovery") and not self.verified:
            return "INCONCLUSIVE", "Ingen styrkt kandidat under grundtestet."
        if self.state == "done" and not self.verified and self.index in (2, 3, 4):
            # Keep the observed comparison, even when it cannot be tied to the phone.
            _, comparison = evaluate(self.index, self.results, True)
            return "INCONCLUSIVE", "Obekräftad identitet. " + comparison
        return evaluate(self.index, self.results, self.state == "done" and self.verified)

    def report(self):
        verified = self.verified
        code, conclusion = self.outcome()
        limitations = [
            "Endast operativsystemets observationer. Antal sända och förlorade paket är okänt.",
            "Ingen säker position eller avstånd. Roterande adresser länkas aldrig.",
        ]
        if self.meta["simulation"]:
            limitations.append("SIMULATION MODE · inga fysiska observationer.")
        else:
            limitations.append(
                "Radioläget kan inte verifieras. BlueZ kan dela discovery med andra program."
            )
        return {
            **self.meta,
            "verified": verified,
            "app": "BlipFalk",
            "test": TESTS[self.index],
            "identity": "Manuellt styrkt" if verified else "Obekräftad",
            "criteria": COMMON + CRITERIA[self.index],
            "config": asdict(self.config),
            "errors": self.errors,
            "limitations": limitations,
            "result": code,
            "conclusion": conclusion,
            "results": [{**r, "series": [asdict(p) for p in r["series"]]} for r in self.results],
        }
