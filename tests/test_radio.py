import asyncio
from itertools import islice
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from dbus_fast import MessageType, Variant

from blipfalk.bluetooth import linux
from blipfalk.bluetooth.base import MODES, Observation
from blipfalk.bluetooth.simulation import SCENARIOS, SimulationBackend
from blipfalk.diagnostics.system import diagnostics
from blipfalk.ui.controller import Controller


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_reproducibility(scenario):
    def series(seed):
        return list(islice(SimulationBackend(scenario, seed).stream(), 90))

    assert series(24) == series(24)
    assert series(24) != series(21)


def test_signal_changes_not_cache(monkeypatch):
    monkeypatch.setattr(linux, "clock", lambda: 123.0)
    backend = linux.LinuxBlueZBackend()
    backend.path = "/org/bluez/hci0"
    backend.mode = MODES[1]
    result = []
    backend.emit = result.append
    path = backend.path + "/dev_A"

    def event(member, body, source=path):
        backend._signal(
            SimpleNamespace(member=member, body=body, path=source, message_type=MessageType.SIGNAL)
        )

    props = {"Address": Variant("s", "AA:BB:CC:DD:EE:FF"), "RSSI": Variant("n", -72)}
    event("InterfacesAdded", [path, {linux.DEVICE: props}], "/")
    label = {"Name": Variant("s", "demo"), "Icon": Variant("s", "phone")}
    event("PropertiesChanged", [linux.DEVICE, label, []])
    assert backend.label(result[0]) == ("demo", True)
    assert backend.last_payload("AA:BB:CC:DD:EE:FF") is None
    data = {"ManufacturerData": Variant("a{qv}", {117: Variant("ay", b"test")})}
    event("PropertiesChanged", [linux.DEVICE, data, []])
    assert backend.last_payload("AA:BB:CC:DD:EE:FF") == 123.0
    assert len(result) == 1
    monkeypatch.setattr(linux, "clock", lambda: 124.0)
    event("PropertiesChanged", [linux.DEVICE, {"Name": Variant("s", "demo")}, []])
    assert backend.last_payload("AA:BB:CC:DD:EE:FF") == 123.0
    event("PropertiesChanged", [linux.DEVICE, props, []], "/org/bluez/hci1/dev_A")
    event("PropertiesChanged", [linux.DEVICE, {"RSSI": Variant("n", -72)}, []])
    assert len(result) == 2 and result[-1].name == "demo"
    change = {"Address": Variant("s", "AA:BB:CC:DD:11:22"), "RSSI": Variant("n", -87)}
    event("PropertiesChanged", [linux.DEVICE, change, []])
    assert backend.label(result[-1]) == ("N/A", False)
    assert result[-1].company is None
    event("InterfacesRemoved", [path, [linux.DEVICE]], "/")
    assert not backend.cache
    assert backend.last_payload("AA:BB:CC:DD:EE:FF") is None
    event("InterfacesRemoved", [backend.path, [linux.ADAPTER]], "/")
    assert backend.failure


@pytest.mark.parametrize("mode", MODES)
def test_linux_lifecycle(monkeypatch, mode):
    from unittest.mock import Mock

    bus = Mock()
    bus.connect = AsyncMock(return_value=bus)
    monkeypatch.setattr(linux, "MessageBus", lambda **kw: bus)
    fake = {
        "/org/bluez/hci0": {
            linux.ADAPTER: {"Powered": Variant("b", True)},
            linux.MONITOR: {"SupportedMonitorTypes": Variant("as", ["or_patterns"])},
        },
        "/org/bluez/hci1": {linux.ADAPTER: {"Powered": Variant("b", False)}},
    }
    monkeypatch.setattr(linux, "objects", AsyncMock(return_value=fake))
    call = AsyncMock()
    scanner = AsyncMock()
    factory = Mock(return_value=scanner)
    monkeypatch.setattr(linux, "call", call)
    monkeypatch.setattr(linux, "BleakScanner", factory)

    async def run():
        b = linux.LinuxBlueZBackend()
        assert len(await b.probe()) == 2
        with pytest.raises(RuntimeError):
            await b.start("hci1", mode, print)
        await b.start("hci0", mode, print)
        await b.stop()
        await b.stop()
        assert b.bus is None and b.emit is None

    asyncio.run(run())
    methods = [c.args[3] for c in call.await_args_list]
    if mode == MODES[2]:
        assert methods == ["AddMatch", "SetDiscoveryFilter", "StartDiscovery", "StopDiscovery"]
        filters = call.await_args_list[1].args[5][0]
        assert linux.plain(filters) == {"Transport": "bredr", "RSSI": -127}
        factory.assert_not_called()
    else:
        assert methods == ["AddMatch"]
        assert factory.call_args.kwargs["scanning_mode"] == (
            "passive" if mode == MODES[0] else "active"
        )
        assert factory.call_args.kwargs["bluez"]["adapter"] == "hci0"
        bluez = factory.call_args.kwargs["bluez"]
        if mode == MODES[1]:
            assert bluez["filters"] == {"DuplicateData": True, "RSSI": -127}
        else:
            assert bluez["or_patterns"] and "filters" not in bluez
        scanner.start.assert_awaited_once()
        scanner.stop.assert_awaited_once()


@pytest.mark.parametrize("scenario", ["Saknad adapter", "Avstängd Bluetooth"])
def test_adapter_errors(scenario):
    async def run():
        backend = SimulationBackend(scenario)
        assert (await diagnostics(backend))["BlipFalk"] == "SIMULATION MODE"
        with pytest.raises(RuntimeError):
            await backend.start("sim0", MODES[0], print)
        await backend.stop()

    asyncio.run(run())


def test_simulation_no_auto_switch_and_disconnect():
    async def run():
        radio = SimulationBackend("Förlorad identifierare")
        ctl = Controller(radio, asyncio.get_running_loop())
        await asyncio.gather(*ctl.tasks)
        await ctl.start()
        await asyncio.sleep(0.01)
        assert ctl.scanning and len(ctl.devices) == 1
        ctl.action("select", {"value": 0})
        ctl.action("follow", {})
        addr = ctl.selected
        last = ctl.devices[addr][0]
        ctl.observe(last)
        assert ctl.devices[addr][1] == 1
        ctl.observe(Observation("other", -30, last.t + 1))
        assert not ctl.processor.samples and ctl.selected == addr
        ctl.begin_test({"own": True, "note": "egen provsignal", "verified": True, "phone": "demo"})
        radio.scenario = "Saknad adapter"
        await ctl.probe()
        assert not ctl.follow and not ctl.scanning and radio.task is None
        assert ctl.experiment.report()["result"] == "INCONCLUSIVE"
        await ctl.shutdown()
        assert not ctl.tasks

    asyncio.run(run())


def test_discovery_can_record_a_negative_result_or_accept_one_selection():
    async def run():
        radio = SimulationBackend("Flera enheter")
        ctl = Controller(radio, asyncio.get_running_loop())
        await asyncio.gather(*ctl.tasks)
        await ctl.start()
        await asyncio.sleep(0.01)
        args = {"own": True, "note": "", "verified": False, "phone": "Galaxy S24"}
        ctl.action("test", args)
        assert ctl.testing and ctl.state["selectable"]
        ctl.experiment.tick(ctl.experiment.started + 60)
        assert ctl.experiment.report()["result"] == "INCONCLUSIVE"
        ctl.action("test", args)
        ctl.action("select", {"value": 0})
        assert ctl.follow and not ctl.state["selectable"]
        addr = ctl.selected
        ctl.action("select", {"value": 1})
        assert ctl.selected == addr
        ctl.action("identify", {"value": "egen identifiering"})
        assert ctl.experiment.verified
        ctl.action("uncertain", {})
        assert not ctl.experiment.verified
        await ctl.shutdown()

    asyncio.run(run())


def test_payload_without_rssi_does_not_fake_a_measurement(monkeypatch):
    from blipfalk.signal.processing import LOST
    from blipfalk.ui.controller import WAITING_RSSI

    async def run():
        now = 100.0
        radio = SimulationBackend()
        times = {}
        monkeypatch.setattr(radio, "last_payload", times.get)
        monkeypatch.setattr("blipfalk.ui.controller.clock", lambda: now)
        ctl = Controller(radio, asyncio.get_running_loop())
        await asyncio.gather(*ctl.tasks)
        ctl.scanning = True
        ctl.observe(Observation("A", -61, 99))
        ctl.action("select", {"value": 0})
        ctl.action("follow", {})
        ctl.observe(Observation("A", -60, 100))
        ctl.begin_test({"own": True, "note": "", "verified": False, "phone": "demo"})
        now = 104
        ctl.refresh()
        assert ctl.state["fresh"]
        now = 105
        times["A"] = 104.9
        ctl.refresh()
        assert ctl.state["trend"] == WAITING_RSSI
        assert ctl.state["chosen"]["status"] == "RSSI saknas"
        assert not ctl.state["fresh"] and ctl.state["value"] == "—"
        assert len(ctl.processor.samples) == 1
        assert not ctl.experiment.processor.samples
        assert ctl.processor.trend(now) == LOST
        assert not any(level == "WARNING" for level, _ in ctl.logs)
        now = 109
        ctl.refresh()
        now = 110
        times["B"] = now
        ctl.observe(Observation("B", -33, now))
        ctl.refresh()
        ctl.refresh()
        assert ctl.state["trend"] == LOST
        assert sum(level == "WARNING" for level, _ in ctl.logs) == 1
        assert "Andra adresser" in ctl.notice
        assert ctl.scanning and ctl.follow and ctl.selected == "A"
        ctl.observe(Observation("A", -59, 110))
        ctl.refresh()
        assert ctl.state["fresh"] and ctl.processor.samples[-1].gap
        assert len(ctl.experiment.processor.samples) == 1
        await ctl.shutdown()

    asyncio.run(run())
