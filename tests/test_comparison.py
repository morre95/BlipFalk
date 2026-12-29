import asyncio

import pytest

from blipfalk.bluetooth.base import Observation
from blipfalk.bluetooth.simulation import SimulationBackend
from blipfalk.signal.comparison import Comparison
from blipfalk.ui.controller import Controller


def test_comparison_uses_only_stationary_windows_and_same_address():
    check = Comparison()
    for i, strength in enumerate((-43, -80, -48)):
        start = i * 30
        check.start(start)
        check.start(start + 1)
        check.observe(Observation("A", -1, start - 1))
        for j in range(10):
            t = start + j
            check.observe(Observation("A", strength if j else -100, t))
            check.observe(Observation("A", -2, t))
            check.observe(Observation("B", -92 - j % 2, t))
            check.observe(Observation("C" if i == 0 else "D", strength, t))
            check.observe(Observation("burst", strength, start + j / 100))
        check.observe(Observation("A", -3, start + check.duration))
        check.tick(start + check.duration)
        assert not check.pending
        check.observe(Observation("during move", -40, start + 20))
        assert not check.pending
    assert check.done
    readings, delta, clear = check.result("A")
    assert [r.count for r in readings] == [10, 10, 10]
    assert [r.median for r in readings] == [-43, -80, -48]
    assert delta == 32 and clear
    assert check.result("B")[1:] == (0, False)
    for name in ("C", "D", "burst", "during move"):
        assert check.result(name)[1:] == (None, False)


@pytest.mark.parametrize(
    ("back", "clear"),
    [
        ([-85] * 8, False),  # Did not return.
        ([-73] * 8, False),  # Below the 8 dB threshold.
        ([-72] * 8, True),
        ([-89, -88, -85, -55, -54, -53, -52, -51], False),  # Overlapping distributions.
        ([-42] * 3, False),
    ],
)
def test_requires_two_separated_near_measurements(back, clear):
    check = Comparison()
    for start, levels in enumerate(([-45] * 8, [-80] * 8, back)):
        check.start(start * 20)
        for t, raw in enumerate(levels):
            check.observe(Observation("A", raw, start * 20 + t))
        check.tick(start * 20 + 12)
    assert check.result("A")[2] is clear


def test_comparison_does_not_change_selection_or_create_other_histories(monkeypatch):
    async def run():
        now = 0
        monkeypatch.setattr("blipfalk.ui.controller.clock", lambda: now)
        ctl = Controller(SimulationBackend(), asyncio.get_running_loop())
        await asyncio.gather(*ctl.tasks)
        ctl.scanning = True
        addr = "AA:BB:CC:DD:11:22"
        ctl.observe(Observation("stationary", -92, now))
        ctl.action("select", {"value": 0})
        ctl.action("follow", {})
        ctl.action("compare", {})
        with pytest.raises(ValueError, match="jämförelsen"):
            ctl.begin_test({})
        for strength in (-45, -80, -43):
            ctl.action("measure", {})
            for _ in range(12):
                now += 1
                ctl.observe(Observation(addr, strength, now))
                ctl.observe(Observation("paired", -50, now, paired=True))
                ctl.observe(Observation("stationary", -93, now))
                ctl.refresh()
        results = ctl.state["comparison"]["results"]
        assert [r["key"] for r in results] == [1, 0]
        assert [r["clear"] for r in results] == [True, False]
        assert addr not in str(ctl.state)
        assert ctl.follow and ctl.selected == "stationary"
        assert set(ctl.processor.histogram) == {-93}
        assert ctl.experiment is None and not ctl.state["lab"]["verified"]
        ctl.action("select", {"value": results[0]["key"]})
        assert ctl.selected == addr and not ctl.follow and not ctl.comparison
        ctl.action("compare", {})
        ctl.action("measure", {})
        await ctl.stop()
        assert not ctl.comparison and not ctl.state["comparison"]["results"]
        await ctl.shutdown()

    asyncio.run(run())
