import csv
import json

import pytest

from blipfalk.bluetooth.base import Observation
from blipfalk.signal.lab import POSITIONS, Experiment, plan
from blipfalk.signal.processing import Config
from blipfalk.storage.reports import export, mask


def new(index=1, verified=True):
    return Experiment(
        index,
        5,
        Config(method="Rå"),
        {
            "simulation": True,
            "mode": "SIMULATION MODE",
            "verified": verified,
            "paired": False,
            "note": "<script>test</script>",
            "phone": "=formula",
            "time": "2026-12-29",
            "environment": {"OS": "Omarchy"},
            "adapter": "sim0",
            "method": "Passiv BLE",
            "screen": "Låst",
        },
    )


def sample(t, rssi=-68):
    return Observation("AA:BB:CC:DD:EE:FF", rssi, t)


@pytest.mark.parametrize(
    ("observations", "verified", "expected"),
    [(0, True, "FAIL"), (50, True, "PARTIAL"), (300, True, "PASS"), (300, False, "INCONCLUSIVE")],
)
def test_locked_screen(observations, verified, expected):
    lab = new(verified=verified)
    lab.start(10)
    for i in range(observations):
        lab.add(sample(10 + i))
    lab.tick(309)
    assert lab.state == "running"
    lab.tick(310)
    assert lab.report()["result"] == expected


def test_pause_abort():
    lab = new()
    lab.start(10)
    lab.pause(20)
    lab.add(sample(25))
    assert not lab.processor.samples
    lab.start(40)
    assert lab.seconds(41) == 11
    lab.finish(41, error="Adapter saknas")
    assert lab.report()["result"] == "INCONCLUSIVE" and lab.report()["errors"]


def test_lab_steps():
    lab = new(2)
    lab.start(0)
    lab.add(sample(1))
    lab.tick(60)
    assert lab.state == "ready"
    lab.start(100)
    lab.tick(160)
    assert "tillfällig" in lab.report()["conclusion"]
    lab = new(3)
    for i, _ in enumerate(POSITIONS):
        lab.start(i * 30)
        if i < 3:
            for j in range(4):
                lab.add(sample(30 * i + j, -50 - 6 * i))
            lab.tick(30 * i + 30)
        else:
            lab.finish(30 * i, skip=True)
    assert lab.report()["result"] == "PASS"


def test_movement():
    lab = new(4)
    lab.start(0)
    for i in range(60):
        if i % 20 == 0:
            lab.mark(i, "Från" if i == 20 else "Mot")
        lab.add(sample(i, -45 - i % 20 * 2 if i // 20 == 1 else -85 + i % 20 * 2))
    lab.tick(60)
    assert lab.report()["result"] == "PASS" and "3 rätt" in lab.report()["conclusion"]
    lab.uncertain = True
    assert lab.report()["result"] == "INCONCLUSIVE"
    assert "3 rätt" in lab.report()["conclusion"]


def test_stability_recheck():
    assert [plan(5, i)[1] for i in [5, 15, 30, 60]] == [300, 900, 1800, 3600]
    lab = new(5)
    lab.start(0)
    for i in range(300):
        lab.add(sample(i))
    lab.tick(300)
    assert lab.report()["result"] == "INCONCLUSIVE"
    lab.rechecked = True
    assert lab.report()["result"] == "PASS"
    lab.uncertain = True
    assert lab.report()["result"] == "INCONCLUSIVE"


def test_exports_are_local_and_separated(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    lab = new(0)
    lab.start(0)
    lab.add(sample(1))
    lab.mark(2, "<b>mark</b>")
    lab.tick(60)
    report = lab.report()
    assert report["result"] == "PARTIAL"
    html = export(report)
    assert html.is_relative_to(tmp_path / "blipfalk/simulation/standard")
    assert "<svg" in html.read_text() and "<script>" not in html.read_text()
    for path in html.parent.iterdir():
        text = path.read_text()
        assert "SIMULATION MODE" in text and "AA:BB:CC" not in text
    assert (
        json.loads(html.with_suffix(".json").read_text())["results"][0]["series"][0]["raw"] == -68
    )
    with html.with_suffix(".csv").open() as f:
        row = next(csv.DictReader(f))
        assert row["raw"] == "-68" and row["phone"] == "'=formula"
    from blipfalk.storage.reports import directory

    assert len({directory(s, p) for s in [True, False] for p in [True, False]}) == 4
    assert "AA" not in mask("AA:BB:CC:DD:EE:FF")
