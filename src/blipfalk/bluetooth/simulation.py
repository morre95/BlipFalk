import asyncio
import random
from contextlib import suppress

from .base import Adapter, Observation, clock

SCENARIOS = (
    "Närmande",
    "Bortgående",
    "Nära",
    "Långt bort",
    "Brus",
    "Avbrott",
    "Återkomst",
    "Saknad adapter",
    "Avstängd Bluetooth",
    "Flera enheter",
    "Förlorad identifierare",
)


class SimulationBackend:
    simulated = True
    task = None

    def __init__(self, scenario=SCENARIOS[0], seed=24):
        self.scenario = scenario
        self.seed = seed

    def last_payload(self, address: str) -> float | None:
        # This backend generates only RSSI observations.
        return None

    def label(self, observation):
        return observation.name, False

    async def probe(self):
        if self.scenario == "Saknad adapter":
            return []
        return [
            Adapter(
                "sim0",
                self.scenario != "Avstängd Bluetooth",
                True,
                "BLE · BR/EDR · monitor (simulerad)",
            )
        ]

    def stream(self):
        rng = random.Random(self.seed)
        n = 0
        while True:
            t = n / 4
            s = self.scenario
            delta = min(t * 1.35, 48)
            level = {
                "Närmande": -93 + delta,
                "Bortgående": -46 - delta,
                "Nära": -47,
                "Långt bort": -94,
            }.get(s, -68)
            noise = 10 if s == "Brus" else 2
            addr = (
                "DE:00:00:00:00:24"
                if s != "Förlorad identifierare" or t < 12
                else "DE:00:00:00:01:99"
            )
            observations = []
            if not ((s == "Avbrott" and t >= 10) or (s == "Återkomst" and 8 <= t < 18)):
                observations.append(
                    Observation(
                        addr,
                        round(level + rng.gauss(0, noise)),
                        t,
                        "Galaxy S24 · demo",
                        "random",
                        117,
                        ("0x180F",),
                        -8,
                    )
                )
            if n % 4 == 0:
                observations.append(
                    Observation(
                        "DE:00:00:00:00:01",
                        rng.randint(-80, -70),
                        t,
                        "Egen testmobil",
                        "public",
                        117,
                        paired=True,
                    )
                )
                if s == "Flera enheter":
                    observations.extend(
                        [
                            Observation("DE:00:00:00:00:13", -59, t, "Högtalare", "public", 89),
                            Observation("DE:00:00:00:00:42", -83, t),
                        ]
                    )
            yield observations
            n += 1

    async def start(self, adapter, mode, emit):
        adapters = await self.probe()
        if not adapters or adapter != adapters[0].name or not adapters[0].powered:
            raise RuntimeError("Simulerad adapter saknas eller är avstängd.")
        await self.stop()

        async def run():
            from dataclasses import replace

            for batch in self.stream():
                for obs in batch:
                    emit(replace(obs, t=clock()))
                await asyncio.sleep(0.25)

        self.task = asyncio.create_task(run())

    async def stop(self):
        if self.task:
            self.task.cancel()
            with suppress(asyncio.CancelledError):
                await self.task
            self.task = None
