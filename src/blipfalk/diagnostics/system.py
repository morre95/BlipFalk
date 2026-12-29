import asyncio
import platform
import sys
from dataclasses import asdict
from importlib.metadata import version

from PySide6.QtCore import qVersion

from blipfalk.bluetooth.base import NA
from blipfalk.storage.reports import mask


async def environment():
    bluez = NA
    try:
        proc = await asyncio.create_subprocess_exec(
            "bluetoothctl",
            "--version",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout, _ = await asyncio.wait_for(proc.communicate(), 2)
        bluez = stdout.decode().strip() or NA
    except (OSError, TimeoutError):
        pass
    return {
        "OS": platform.freedesktop_os_release().get("PRETTY_NAME", platform.system())
        if sys.platform == "linux"
        else platform.system(),
        "Kärna": platform.release(),
        "Python": platform.python_version(),
        "Qt": qVersion(),
        "BlueZ (klient)": bluez,
        "Bleak": version("bleak"),
    }


def status(backend):
    return {
        "Backend": type(backend).__name__,
        "D-Bus": getattr(backend, "bus_status", NA),
        "Bluetooth-tjänst": getattr(backend, "service", NA),
    }


async def diagnostics(backend):
    info = await environment()
    try:
        info["Adaptrar"] = [asdict(a) for a in await backend.probe()]
    except Exception as exc:  # noqa: BLE001 - visa även okända fel från plattformens drivrutiner
        info["Fel"] = mask(str(exc) or type(exc).__name__)
    return {
        "BlipFalk": "SIMULATION MODE" if backend.simulated else "Linux",
        "Skanning": "Stoppad",
        **info,
        **status(backend),
    }
