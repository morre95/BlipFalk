"""Skärmbilder via ett riktigt Qt-fönster och simulerad radio."""

import asyncio
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
os.environ["QT_FORCE_STDERR_LOGGING"] = "1"
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest

from blipfalk.__main__ import window
from blipfalk.bluetooth.simulation import SimulationBackend


def click(win, name):
    def search(item):
        if item.objectName() == name:
            return item
        for child in item.childItems():
            found = search(child)
            if found:
                return found
        return None

    item = search(win.contentItem())
    assert item and item.isVisible() and item.isEnabled(), name
    center = item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()
    QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, center)
    QTest.qWait(150)


def take(folder, full=False, preview=False):
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication.instance() or QGuiApplication([])
    folder.mkdir(exist_ok=True, parents=True)
    with asyncio.Runner() as runner:
        backend = SimulationBackend()
        engine, ctl = window(app, backend, runner.get_loop())
        win = engine.rootObjects()[0]

        def snap(name):
            QTest.qWait(280)
            assert win.grabWindow().save(str(folder / (name + ".png")))

        try:
            QTest.qWait(400)
            click(win, "scan")
            QTest.qWait(680)
            assert ctl.scanning and ctl.devices
            snap("scanner")
            click(win, "candidate0")
            click(win, "follow")
            assert ctl.follow
            click(win, "nav4")
            ctl.action("experiment", {"value": 1})
            click(win, "own")
            click(win, "labStart")
            assert ctl.testing, ctl.notice
            snap("lab")
            click(win, "nav0")
            QTest.qWait(26800 if full or preview else 1450)
            for w, h in [(1280, 800), (1440, 900), (1024, 700)]:
                win.resize(w, h)
                snap(f"dashboard-{w}")
            click(win, "searchMode")
            snap("search")
            QTest.keyClick(win, Qt.Key_Escape)
            QTest.qWait(240)
            for page in [1, 2, 3, 4, 5, 6, 7]:
                click(win, "nav" + str(page))
                snap("page" + str(page))
            if full:
                while ctl.experiment.state != "done":
                    QTest.qWait(500)
                win.resize(1280, 800)
                click(win, "nav4")
                click(win, "export")
                QTest.qWait(1200)
                snap("report")
                assert ctl.report
                print(ctl.report, ctl.experiment.results[0]["stats"], flush=True)
            click(win, "scan")
            assert not ctl.scanning
        finally:
            runner.run(ctl.shutdown())
            win.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["XDG_DATA_HOME"] = tmp
        os.environ["XDG_CONFIG_HOME"] = tmp
        take(Path(sys.argv[1]), "--full" in sys.argv, "--preview" in sys.argv)
