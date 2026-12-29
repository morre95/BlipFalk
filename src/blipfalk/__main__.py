import argparse
import asyncio
import json
import logging
import os
import signal
import sys
from pathlib import Path

from blipfalk import __version__
from blipfalk.bluetooth.simulation import SCENARIOS, SimulationBackend
from blipfalk.diagnostics.system import diagnostics

ROOT = Path(__file__).parent


def window(app, backend, loop):
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QFont, QFontDatabase, QIcon
    from PySide6.QtQml import QQmlApplicationEngine

    from blipfalk.ui.controller import Controller

    app.setApplicationName("BlipFalk")
    app.setDesktopFileName("blipfalk")
    app.setWindowIcon(QIcon(str(ROOT / "assets/brand/blipfalk.svg")))
    for path in (ROOT / "assets/fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(path))
    app.setFont(QFont("Inter"))
    engine = QQmlApplicationEngine()
    ctl = Controller(backend, loop)
    engine.setInitialProperties({"bridge": ctl})
    engine.load(ROOT / "ui/Main.qml")
    if not engine.rootObjects():
        raise RuntimeError("BlipFalk kunde inte läsa Main.qml.")

    # Run one non-blocking asyncio turn per tick on the Qt thread. No cross-thread QObjects.
    def pump():
        if not loop.is_running():
            loop.call_soon(loop.stop)
            loop.run_forever()

    for interval, fn in [
        (12, pump),
        (16, ctl.sound_tick),
        (200, ctl.refresh),
        (3000, lambda: ctl.spawn(ctl.probe())),
    ]:
        timer = QTimer(ctl)
        timer.timeout.connect(fn)
        timer.start(interval)
    return engine, ctl


def main():
    parser = argparse.ArgumentParser(description="BlipFalk · lokal Bluetooth-mätning")
    parser.add_argument("--version", action="version", version=f"BlipFalk {__version__}")
    parser.add_argument("--simulate", action="store_true")
    parser.add_argument("--scenario", choices=SCENARIOS, default=SCENARIOS[0])
    parser.add_argument("--seed", type=int, default=24)
    parser.add_argument("--diagnostics", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    logging.getLogger("blipfalk").setLevel(logging.DEBUG if args.verbose else logging.WARNING)
    if args.simulate:
        backend = SimulationBackend(args.scenario, args.seed)
    elif sys.platform == "linux":
        from blipfalk.bluetooth.linux import LinuxBlueZBackend

        backend = LinuxBlueZBackend()
    else:
        parser.error("Linux krävs för radio. Välj --simulate för en simulering.")
    if args.diagnostics:
        print(json.dumps(asyncio.run(diagnostics(backend)), ensure_ascii=False, indent=2))
        return 0
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQuickControls2 import QQuickStyle

    QQuickStyle.setStyle("Basic")
    app = QGuiApplication([sys.argv[0]])
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    with asyncio.Runner() as runner:
        engine, ctl = window(app, backend, runner.get_loop())
        if path := os.getenv("OMARCHY_LOOK_SCREENSHOT"):

            def capture():
                engine.rootObjects()[0].grabWindow().save(path)
                app.quit()

            QTimer.singleShot(1000, capture)
        try:
            return app.exec()
        finally:
            runner.run(ctl.shutdown())


if __name__ == "__main__":
    sys.exit(main())
