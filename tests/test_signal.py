import math

import pytest

from blipfalk.audio.pulse import period, tone
from blipfalk.signal.processing import FILTERS, LOST, UNKNOWN, Config, Processor, statistics


@pytest.mark.parametrize("method", FILTERS)
@pytest.mark.parametrize(
    ("readings", "expected"),
    [
        ([-80, -75, -70, -65, -60], "Starkare"),
        ([-55, -60, -65, -70, -75], "Svagare"),
        ([-60] * 5, "Stabil"),
    ],
)
def test_trends_and_return(method, readings, expected):
    p = Processor(Config(method=method))
    for t, value in enumerate(readings):
        point = p.add(t, value)
        if t < 3:
            assert point.trend == UNKNOWN
    assert point.trend == expected
    assert p.trend(9) == LOST
    assert len(p.samples) == 5
    after = p.add(10, -90)
    assert after.gap and after.trend == UNKNOWN and after.filtered == -90
    assert after.peak == max(readings)
    p.reset_peak()
    assert p.peak is None and p.add(11, -92).peak == -92


def test_time_window_hysteresis_and_extremes():
    p = Processor(Config(method="Rå", minimum=2))
    assert p.add(0, -127).level == 0
    assert p.add(1, -90).level == 0
    assert p.add(2, -89).level == 1
    assert p.add(3, -90).level == 1
    assert p.add(4, 20).level == 5
    for t, x in [(4, -70), (3, -30), (5, 127), (5, -128), (math.inf, -50)]:
        assert p.add(t, x) is None
    assert len(p.samples) == 5
    with pytest.raises(ValueError):
        Config(limits=(-90, -90, -70, -60, -50))
    p = Processor(Config(method="Glidande medel", window=2))
    assert p.add(1, -70).filtered == -70
    assert p.add(2, -50).filtered == -60
    assert p.add(4, -60).filtered == -55


@pytest.mark.parametrize("direction", [-1, 1])
def test_adaptive_filter_rejects_spikes_and_catches_sustained_changes(direction):
    baseline = -70
    change = baseline + 20 * direction
    adaptive = Processor(Config(method="Adaptiv"))
    ema = Processor(Config(method="EMA"))
    for proc in (adaptive, ema):
        for i in range(12):
            proc.add(i / 4, baseline)
        proc.add(3, change)
    assert abs(adaptive.filtered - baseline) < 0.3 < abs(ema.filtered - baseline)
    for proc in (adaptive, ema):
        proc.add(3.25, baseline)
        for i in range(4):
            proc.add(3.5 + i / 4, change)
    assert abs(change - adaptive.filtered) < 3 < abs(change - ema.filtered)
    assert adaptive.samples[-1].raw == change
    assert adaptive.add(15, baseline).filtered == baseline


def test_adaptive_filter_reduces_stationary_jitter():
    from statistics import pstdev

    def jitter(method):
        proc = Processor(Config(method=method))
        for i, noise in enumerate([0, 2, -1, -2, 1, -1, 2, -2] * 8):
            proc.add(i / 4, -70 + noise)
        return pstdev(p.filtered for p in proc.samples)

    assert jitter("Adaptiv") < jitter("EMA")


def test_adaptive_turns_on_reproducible_walk():
    from scripts.compare_filters import run

    adaptive = run("Adaptiv", 4)
    ema = run("EMA", 4)
    assert adaptive["turns"] == ema["turns"] == 64
    assert adaptive["delay"] < ema["delay"]
    assert adaptive["correct"] >= ema["correct"]
    assert adaptive["false"] < 0.03


def test_statistics_count_gaps_and_empty():
    p = Processor()
    empty = statistics([], 0, 4)
    assert empty["longest"] == 4 and empty["median"] is None
    for t, x in [(1, -50), (2, -70), (5, -60), (10, -100)]:
        p.add(t, x)
        assert p.live_stats(0, 20) == pytest.approx(statistics(p.samples, 0, 20))
    s = statistics(p.samples, 0, 20)
    assert s["longest"] == 10 and s["interval"] == 3 and s["rate"] == 0.2
    assert s["median"] == -65 and s["mean"] == -70


def test_tone_bounds():
    assert period(-100, 0.125, 2) == 2
    assert period(-40, 0.125, 2) == 0.125
    assert len(tone(720)) == 3840 and tone(720) != tone(440)


def test_mute_after_signal_loss_and_follow_stop(monkeypatch):
    import asyncio
    from unittest.mock import Mock

    from blipfalk.bluetooth.simulation import SimulationBackend
    from blipfalk.ui.controller import Controller

    async def run():
        ctl = Controller(SimulationBackend(), asyncio.get_running_loop())
        await asyncio.gather(*ctl.tasks)
        ctl.audio = Mock()
        ctl.sound = ctl.follow = True
        ctl.processor.add(0, -50)
        monkeypatch.setattr("blipfalk.ui.controller.clock", lambda: 1)
        ctl.sound_tick()
        ctl.audio.play.assert_called_once()
        monkeypatch.setattr("blipfalk.ui.controller.clock", lambda: 6)
        ctl.sound_tick()
        ctl.audio.stop.assert_called_once()
        ctl.stop_follow("Stopp")
        ctl.sound_tick()
        ctl.audio.play.assert_called_once()
        await ctl.shutdown()

    asyncio.run(run())
