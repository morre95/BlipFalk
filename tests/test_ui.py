import asyncio
import json
import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QUICK_BACKEND"] = "software"

from PySide6.QtCore import Qt, qInstallMessageHandler
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest

from blipfalk.__main__ import window
from blipfalk.bluetooth.simulation import SimulationBackend
from scripts.screenshots import click


def test_qt_workflow(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    warnings = []
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication.instance() or QGuiApplication([])
    opened = []

    def open_local(url):
        opened.append(Path(url.toLocalFile()).read_text())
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
                assert "SIMULATION MODE" in win.title()
                key(Qt.Key_D, Qt.ControlModifier)
                assert win.property("page") == 3
                key(Qt.Key_Comma, Qt.ControlModifier)
                assert win.property("page") == 6
                click(win, "filter")
                key(Qt.Key_Down)
                key(Qt.Key_Return)
                QTest.qWait(480)
                click(win, "apply")
                assert ctl.config.method == "Median"
                click(win, "nav0")
                key(Qt.Key_Space)
                key(Qt.Key_L, Qt.ControlModifier)
                QTest.qWait(400)
                assert ctl.scanning and win.property("page") == 1
                click(win, "candidate0")
                click(win, "follow")
                QTest.qWait(600)
                assert ctl.state["fresh"] and ctl.state["metrics"]["Observationer"] != "0"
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
                key(Qt.Key_E, Qt.ControlModifier)
                QTest.qWait(500)
                assert (
                    ctl.report
                    and json.loads(Path(ctl.report).with_suffix(".json").read_text())["result"]
                    == "INCONCLUSIVE"
                )
                click(win, "open")
                assert "SIMULATION MODE" in opened[0]
                for w, h in [(1024, 700), (1440, 900), (1280, 800)]:
                    win.resize(w, h)
                    QTest.qWait(150)
                    assert not win.grabWindow().isNull()
                click(win, "scan")
                assert not ctl.scanning and not ctl.follow
                key(Qt.Key_Q, Qt.ControlModifier)
                assert not win.isVisible()
            finally:
                runner.run(ctl.shutdown())
                win.close()
    finally:
        qInstallMessageHandler(old)
    assert not warnings
