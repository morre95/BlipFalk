import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

MODES = ("Passiv BLE", "Aktiv BLE", "Klassisk BR/EDR")
NA = "N/A"


def clock():
    # CLOCK_BOOTTIME includes Linux suspend time.
    if hasattr(time, "CLOCK_BOOTTIME"):
        return time.clock_gettime(time.CLOCK_BOOTTIME)
    return time.monotonic()


@dataclass(frozen=True)
class Adapter:
    name: str
    powered: bool
    passive: bool
    features: str


@dataclass(frozen=True)
class Observation:
    address: str
    rssi: int
    t: float
    name: str = NA
    kind: str = NA
    company: int | None = None
    services: tuple[str, ...] = ()
    tx: int | None = None
    paired: bool = False

    @property
    def maker(self):
        if self.company is None:
            return NA
        return {117: "Samsung", 76: "Apple", 6: "Microsoft", 224: "Google", 89: "Nordic"}.get(
            self.company, f"0x{self.company:04X}"
        )


class BluetoothBackend(Protocol):
    simulated: bool

    async def probe(self) -> list[Adapter]: ...
    async def start(self, adapter: str, mode: str, emit: Callable[[Observation], None]) -> None: ...
    async def stop(self) -> None: ...
