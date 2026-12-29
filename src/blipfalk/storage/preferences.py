"""App preferences only. No selection, addresses, session or measurement data."""

import json
import os
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from tempfile import NamedTemporaryFile

from blipfalk.bluetooth.base import MODES
from blipfalk.signal.processing import Config

DEFAULT_AUDIO = {"volume": 20, "hz": 720, "fast": 125, "slow": 2000}


def valid_audio(values):
    return (
        isinstance(values, dict)
        and values.keys() == DEFAULT_AUDIO.keys()
        and all(type(v) is int for v in values.values())
        and 0 <= values["volume"] <= 100
        and 100 <= values["hz"] <= 2400
        and 80 <= values["fast"] <= values["slow"] <= 5000
    )


@dataclass(frozen=True)
class Preferences:
    config: Config = field(default_factory=Config)
    mode: str = MODES[0]
    adapter: str = ""
    audio: dict = field(default_factory=DEFAULT_AUDIO.copy)

    def __post_init__(self):
        if self.mode not in MODES or not valid_audio(self.audio):
            raise ValueError("Ogiltig skanningsmetod eller ljudinställning.")
        if not isinstance(self.adapter, str) or not re.fullmatch(
            r"(?:(?:hci|sim)[0-9]+)?", self.adapter
        ):
            raise ValueError("Ogiltigt adapternamn.")
        c = self.config
        if (
            any(type(n) is not int for n in (c.window, c.minimum, c.stale, c.hysteresis, *c.limits))
            or type(c.threshold) not in (int, float)
            or not (c.threshold * 10).is_integer()
        ):
            raise ValueError("Ogiltiga filterinställningar.")


def location(simulated):
    root = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    if not root.is_absolute():
        root = Path.home() / ".config"
    return root / "blipfalk" / ("simulation.json" if simulated else "settings.json")


def load(simulated):
    try:
        data = json.loads(location(simulated).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return Preferences()
    try:
        config = data["config"]
        config["limits"] = tuple(config["limits"])
        return Preferences(Config(**config), data["mode"], data["adapter"], data["audio"])
    except (KeyError, TypeError, OverflowError) as exc:
        raise ValueError("Ogiltig inställningsfil.") from exc


def save(simulated, settings):
    path = location(simulated)
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temp = Path(file.name)
        try:
            json.dump(asdict(settings), file, ensure_ascii=False, indent=2)
            file.flush()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
