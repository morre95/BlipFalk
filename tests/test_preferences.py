import asyncio
import json
from unittest.mock import Mock

import pytest

from blipfalk.bluetooth.base import MODES, Observation
from blipfalk.bluetooth.simulation import SimulationBackend
from blipfalk.signal.processing import Config
from blipfalk.storage import preferences
from blipfalk.ui.controller import Controller


def test_settings_restore_for_matching_backend_only():
    async def run():
        loop = asyncio.get_running_loop()
        ctl = Controller(SimulationBackend(), loop)
        await asyncio.gather(*ctl.tasks)
        ctl.action("mode", {"value": MODES[1]})
        ctl.action("adapter", {"value": "sim0"})
        ctl.action("paired", {})
        ctl.action("reveal", {})
        ctl.action("sound", {})
        ctl.selected = "AA:BB:CC:DD:EE:FF"
        ctl.action("config", {"method": "Kalman", "minimum": 7, "threshold": 1.4})
        ctl.action("limits", {"value": "-95 -78 -70 -55 -42"})
        audio = {"fast": 140, "slow": 1700, "volume": 30, "hz": 550}
        ctl.action("audio", audio)
        await ctl.shutdown()
        path = preferences.location(True)
        assert path.stat().st_mode & 0o777 == 0o600
        assert set(json.loads(path.read_text())) == {"config", "mode", "adapter", "audio"}
        assert "AA:BB" not in path.read_text()
        assert preferences.load(False) == preferences.Preferences()
        assert not preferences.location(False).exists()
        other = Controller(SimulationBackend(), loop)
        await asyncio.gather(*other.tasks)
        assert other.config == ctl.config == other.processor.config
        assert other.settings == audio and other.scan_mode == MODES[1]
        assert other.preferred_adapter == "sim0"
        assert not any((other.reveal, other.sound, other.paired, other.selected, other.scanning))
        await other.shutdown()

    asyncio.run(run())


@pytest.mark.parametrize("data", ["{", "[]", "null", '{"config": {}}', '{"config":{"limits":8}}'])
def test_invalid_preferences_fall_back_without_overwriting(data):
    async def run():
        path = preferences.location(True)
        path.parent.mkdir(parents=True)
        path.write_text(data)
        ctl = Controller(SimulationBackend(), asyncio.get_running_loop())
        await asyncio.gather(*ctl.tasks)
        assert ctl.config == Config() and ctl.state["settingsError"]
        assert path.read_text() == data
        ctl.action("mode", {"value": MODES[1]})
        assert preferences.load(True).mode == MODES[1] and not ctl.state["settingsError"]
        await ctl.shutdown()

    asyncio.run(run())


def test_settings_reject_invalid_values():
    with pytest.raises(ValueError):
        preferences.Preferences(adapter="AA:BB:CC:DD:EE:FF")
    with pytest.raises(ValueError):
        preferences.Preferences(audio={**preferences.DEFAULT_AUDIO, "volume": 101})
    with pytest.raises(ValueError):
        preferences.Preferences(config=Config(minimum=4.5))


def test_preview_is_explicit_and_expires(monkeypatch):
    async def run():
        now = 100.0
        monkeypatch.setattr("blipfalk.ui.controller.clock", lambda: now)
        ctl = Controller(SimulationBackend(), asyncio.get_running_loop())
        await asyncio.gather(*ctl.tasks)
        ctl.audio = Mock()
        ctl.action("preview", {})
        ctl.audio.preview.assert_called_once_with(20, 720)
        assert not ctl.sound and not ctl.processor.samples
        now += 1
        ctl.sound_tick()
        assert not ctl.preview_until and ctl.audio.stop.called
        ctl.follow = True
        ctl.action("preview", {})
        assert ctl.audio.preview.call_count == 1
        await ctl.shutdown()

    asyncio.run(run())


def test_suspension_stops_stale_audio_and_lab_before_accepting_data(monkeypatch):
    async def run():
        now = 104.0
        monkeypatch.setattr("blipfalk.ui.controller.clock", lambda: now)
        ctl = Controller(SimulationBackend(), asyncio.get_running_loop())
        await asyncio.gather(*ctl.tasks)
        ctl.scanning = True
        ctl.audio = Mock()
        ctl.observe(Observation("A", -72, now - 1))
        ctl.action("select", {"value": 0})
        ctl.action("follow", {})
        ctl.action("sound", {})
        ctl.action("test", {"own": True, "note": "", "verified": False, "phone": "demo"})
        ctl.observe(Observation("A", -70, now))
        now += 60
        ctl.observe(Observation("A", -50, now))
        ctl.sound_tick()
        await asyncio.gather(*ctl.tasks)
        assert ctl.audio.stop.called and not ctl.audio.play.called
        assert not ctl.scanning and not ctl.follow and not ctl.testing
        assert ctl.experiment.report()["result"] == "INCONCLUSIVE"
        assert len(ctl.processor.samples) == 1
        await ctl.shutdown()

    asyncio.run(run())
