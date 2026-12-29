import asyncio
import json
import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QUICK_BACKEND"] = "software"

from PySide6.QtCore import QObject, Qt, qInstallMessageHandler
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest

from blipfalk.__main__ import window
from blipfalk.bluetooth.base import Observation, clock
from blipfalk.bluetooth.simulation import SimulationBackend
from blipfalk.storage.preferences import load
from scripts.screenshots import click


def test_qt_workflow(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    warnings = []
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication.instance() or QGuiApplication([])
    opened = []

    def open_local(url):
        path = Path(url.toLocalFile())
        opened.append(path if path.is_dir() else path.read_text())
        return True

    monkeypatch.setattr(QDesktopServices, "openUrl", open_local)
    old = qInstallMessageHandler(lambda category, context, message: warnings.append(message))
    try:
        with asyncio.Runner() as runner:
            engine, ctl = window(app, SimulationBackend(), runner.get_loop())
            win = engine.rootObjects()[0]

            def key(k, mod=Qt.NoModifier):
                QTest.keyClick(win, k, mod)
                QTest.qWait(120)

            try:
                QTest.qWait(480)
                assert not app.windowIcon().isNull()
                folder = tmp_path / "blipfalk/simulation/standard"
                assert ctl.state["reportFolder"] == str(folder) and not folder.exists()
                ctl.action("openFolder", {})
                assert not folder.exists() and not opened
                assert "SIMULATION MODE" in win.title()
                key(Qt.Key_D, Qt.ControlModifier)
                assert win.property("page") == 3
                key(Qt.Key_Comma, Qt.ControlModifier)
                assert win.property("page") == 6
                click(win, "filter")
                key(Qt.Key_Down)
                key(Qt.Key_Return)
                QTest.qWait(480)
                click(win, "Fönster (s)")
                key(Qt.Key_Up)
                QTest.qWait(420)
                click(win, "apply")
                assert ctl.config.method == "Median"
                assert ctl.config.window == 5
                assert not ctl.settings_error and load(True).config == ctl.config
                click(win, "nav0")
                key(Qt.Key_Space)
                key(Qt.Key_L, Qt.ControlModifier)
                QTest.qWait(400)
                assert ctl.scanning and win.property("page") == 1
                click(win, "candidate0")
                click(win, "follow")
                QTest.qWait(600)
                assert ctl.state["fresh"] and ctl.state["metrics"]["Observationer"] != "0"
                meter = win.findChild(QObject, "dashboardMeter")
                count = meter.property("flashes")
                now = clock()
                for i in range(6):
                    ctl.observe(Observation(ctl.selected, -68, now + i / 1000))
                ctl.observe(Observation(ctl.selected, -55, now))
                ctl.observe(Observation("unselected", -42, now))
                assert meter.property("flashes") == count + 6
                initial = win.visibility()
                key(Qt.Key_F11)
                assert win.property("searching") and win.visibility() == win.Visibility.FullScreen
                assert "SIMULATION MODE" in win.title()
                key(Qt.Key_Escape)
                assert not win.property("searching") and win.visibility() == initial
                win.resize(1024, 700)
                QTest.qWait(150)
                click(win, "compare")
                assert win.property("page") == 1
                click(win, "closeComparison")
                click(win, "compare")
                addr = ctl.selected
                for raw in (-44, -80, -45):
                    click(win, "measure")
                    comparison = ctl.comparison
                    assert comparison.started is not None
                    comparison.started = clock() - comparison.duration
                    comparison.pending.clear()
                    for offset in range(10):
                        comparison.observe(Observation(addr, raw, comparison.started + offset))
                    ctl.refresh()
                    QTest.qWait(100)
                assert ctl.state["comparison"]["matches"] == 1
                click(win, "match0")
                assert win.property("page") == 0 and ctl.follow and ctl.selected == addr
                assert ctl.comparison is None
                click(win, "nav4")
                click(win, "tests")
                key(Qt.Key_Down)
                key(Qt.Key_Return)
                QTest.qWait(350)
                assert ctl.test == 1
                click(win, "own")
                click(win, "labStart")
                assert ctl.testing and ctl.experiment.duration == 300
                click(win, "labStart")
                assert ctl.experiment.state == "paused"
                click(win, "labStart")
                assert ctl.experiment.state == "running"
                ctl.experiment.started -= 300
                QTest.qWait(350)
                assert not ctl.testing
                with monkeypatch.context() as broken:

                    def fail_export(report):
                        raise PermissionError("Skrivning nekad")

                    broken.setattr("blipfalk.ui.controller.export", fail_export)
                    click(win, "export")
                    QTest.qWait(300)
                    assert not ctl.report and "Skrivning nekad" in ctl.state["exportError"]
                key(Qt.Key_E, Qt.ControlModifier)
                QTest.qWait(500)
                assert not ctl.state["exportError"]
                assert (
                    ctl.report
                    and json.loads(Path(ctl.report).with_suffix(".json").read_text())["result"]
                    == "INCONCLUSIVE"
                )
                click(win, "open")
                assert "SIMULATION MODE" in opened[0]
                ctl.action("experiment", {"value": 4})
                QTest.qWait(100)
                assert not ctl.state["report"]
                click(win, "openFolder")
                assert opened[-1] == folder and len(list(folder.glob("*/blipfalk.json"))) == 1
                ctl.action("test", {"own": True, "note": "", "verified": False, "phone": "demo"})
                QTest.qWait(200)
                key(Qt.Key_M)
                assert ctl.state["lab"]["lastDirection"] == "Mot"
                click(win, "markText")
                key(Qt.Key_F)
                assert ctl.state["lab"]["marks"] == 1
                key(Qt.Key_F11)
                key(Qt.Key_F)
                assert ctl.state["lab"]["lastDirection"] == "Från"
                assert ctl.state["lab"]["marks"] == 2
                ctl.action("pause", {})
                key(Qt.Key_M)
                assert ctl.state["lab"]["lastDirection"] == "Från"
                key(Qt.Key_F11)
                assert not win.property("searching") and win.property("page") == 4
                ctl.action("abort", {})
                for w, h in [(1024, 700), (1440, 900), (1280, 800)]:
                    win.resize(w, h)
                    QTest.qWait(150)
                    assert not win.grabWindow().isNull()
                click(win, "searchMode")
                assert win.property("searching")
                key(Qt.Key_Space)
                assert not win.property("searching")
                assert not ctl.scanning and not ctl.follow
                key(Qt.Key_Q, Qt.ControlModifier)
                assert not win.isVisible()
            finally:
                runner.run(ctl.shutdown())
                win.close()
    finally:
        qInstallMessageHandler(old)
    assert not warnings
