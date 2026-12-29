import asyncio
import logging
import math
from bisect import bisect_left
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices, QGuiApplication

from blipfalk.audio.pulse import Pulse
from blipfalk.bluetooth.base import MODES, NA, BluetoothBackend, clock
from blipfalk.bluetooth.simulation import SCENARIOS
from blipfalk.diagnostics.system import environment, status
from blipfalk.signal.lab import COMMON, CRITERIA, INSTRUCTIONS, TESTS, Experiment, plan
from blipfalk.signal.processing import FILTERS, LEVELS, LOST, Config, Processor
from blipfalk.storage.reports import directory, export, mask


def fmt(v, unit="", digits=1):
    return NA if v is None else f"{v:.{digits}f}{unit}".replace(".", ",")


def stamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def issue(exc):
    return mask(str(exc) or type(exc).__name__)


class Controller(QObject):
    changed = Signal()

    def __init__(self, backend: BluetoothBackend, loop):
        super().__init__()
        self.backend = backend
        self.loop = loop
        self.sim = backend.simulated
        self.mode = "SIMULATION MODE" if self.sim else "Linux · BlueZ"
        self.tasks = set()
        self.writer = ThreadPoolExecutor(max_workers=1, thread_name_prefix="blipfalk-export")
        self.adapters = []
        self.adapter = ""
        self.scan_mode = MODES[0]
        self.scanning = self.busy = self.follow = self.paired = False
        self.problem = ""
        self.info = {}
        self.devices = {}
        self.selection_id = 0
        self.selected = ""
        self.reveal = False
        self.config = Config()
        self.processor = Processor()
        self.started = clock()
        self.sound = False
        self.audio = Pulse()
        self.settings = {"volume": 20, "hz": 720, "fast": 125, "slow": 2000}
        self.logs = deque(maxlen=400)
        self.frozen = None
        self.report = ""
        self.exporting = False
        self.notice = "Starta skanning och välj en egen testenhet."
        self.test = 0
        self.minutes = 5
        self.experiment = None
        self.probing = False
        self.last = clock()
        self.state = {}
        self.log("INFO", self.mode)
        self.spawn(self.probe())
        self.refresh()

    def spawn(self, coro):
        task = self.loop.create_task(coro)
        self.tasks.add(task)

        def done(task):
            self.tasks.discard(task)
            if not task.cancelled() and task.exception():
                self.log("ERROR", issue(task.exception()))

        task.add_done_callback(done)

    def log(self, level, msg):
        msg = mask(msg)
        self.logs.append((level, f"{stamp()[11:19]}   {level:7}  {msg}"))
        logging.getLogger("blipfalk").log(getattr(logging, level), msg)
        if level != "DEBUG":
            self.notice = msg

    @property
    def target(self):
        return next((a for a in self.adapters if a.name == self.adapter), None)

    @property
    def testing(self):
        return self.experiment is not None and self.experiment.state != "done"

    async def probe(self):
        if self.probing:
            return
        self.probing = True
        try:
            if not self.info:
                self.info = await environment()
            try:
                self.adapters = await self.backend.probe()
                if not self.adapter and self.adapters:
                    self.adapter = next(
                        (a.name for a in self.adapters if a.powered), self.adapters[0].name
                    )
                error = (
                    ""
                    if self.target
                    else "Ingen tillgänglig adapter. Kontrollera anslutning och adapterval."
                )
                if self.target and not self.target.powered:
                    error = "Bluetooth är avstängd. Slå på adaptern manuellt."
            except Exception as exc:  # noqa: BLE001 - visa även okända fel från plattformens drivrutiner
                self.adapters = []
                error = "D-Bus / BlueZ · " + issue(exc)
            if error != self.problem:
                self.log("WARNING" if error else "INFO", error or "Adaptern är tillgänglig.")
            self.problem = error
            if error and self.scanning and not self.busy:
                await self.stop(error)
        finally:
            self.probing = False
            self.refresh()

    def clear_selection(self):
        self.selection_id += 1
        self.selected = ""
        self.follow = False
        self.processor = Processor(self.config)
        self.audio.stop()

    async def start(self):
        self.busy = True
        try:
            self.devices.clear()
            self.clear_selection()
            pending = []

            def receive(observation):
                if self.scanning:
                    self.observe(observation)
                elif self.busy:
                    pending.append(observation)

            await asyncio.wait_for(self.backend.start(self.adapter, self.scan_mode, receive), 10)
            self.scanning = True
            for observation in pending:
                self.observe(observation)
            pending.clear()
            self.log("INFO", "Skanning startad · " + self.scan_mode)
        except Exception as exc:  # noqa: BLE001 - visa även okända fel från plattformens drivrutiner
            self.log(
                "ERROR",
                "Start misslyckades · "
                + issue(exc)
                + (" · Prova Aktiv BLE i Inställningar." if self.scan_mode == MODES[0] else ""),
            )
        finally:
            self.busy = False
            self.refresh()

    def stop_follow(self, reason):
        self.follow = False
        self.audio.stop()
        if self.testing:
            self.experiment.finish(clock(), error=reason)
        self.log("INFO", reason)

    async def stop(self, reason="Skanning stoppad"):
        self.busy = True
        self.scanning = False
        self.stop_follow(reason)
        try:
            await self.backend.stop()
        except Exception as exc:  # noqa: BLE001 - visa även okända fel från plattformens drivrutiner
            self.log("ERROR", issue(exc))
        finally:
            self.busy = False
            self.refresh()

    async def shutdown(self):
        self.audio.stop()
        for task in list(self.tasks):
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        await self.stop("Avslutar")
        self.writer.shutdown(wait=True)

    def observe(self, o):
        if not self.scanning or o.paired != self.paired:
            return
        old = self.devices.get(o.address)
        if old and o.t <= old[0].t:
            return
        self.devices[o.address] = (
            o,
            (old[1] if old else 0) + 1,
            old[2] if old else stamp(),
            stamp(),
        )
        if self.selected != o.address or not self.follow:
            return
        p = self.processor.add(o.t, o.rssi)
        if p:
            if p.gap:
                self.log("INFO", "Signalen återkom efter en lucka.")
                if self.testing and self.test == 5:
                    self.experiment.uncertain = True
            self.log("DEBUG", "Ny RSSI-observation · " + self.config.method)
            if self.testing:
                self.experiment.add(o)

    def device_rows(self, now):
        rows = []
        for i, (address, (o, count, first, last)) in enumerate(self.devices.items()):
            age = now - o.t
            rows.append(
                {
                    "key": i,
                    "name": mask(o.name),
                    "addr": address if self.reveal else f"••:••:••:••:{address[-5:]}",
                    "kind": o.kind,
                    "maker": o.maker,
                    "company": NA if o.company is None else f"0x{o.company:04X}",
                    "uuid": ", ".join(o.services) or NA,
                    "tx": fmt(o.tx, " dBm", 0),
                    "count": count,
                    "rssi": o.rssi,
                    "age": age,
                    "bars": sum(o.rssi >= v for v in self.config.limits) + 1,
                    "first": first,
                    "last": last,
                    "selected": address == self.selected,
                    "stale": age >= self.config.stale,
                    "status": "Förlorad"
                    if age >= self.config.stale
                    else "Parkopplad"
                    if o.paired
                    else "Obekräftad",
                }
            )
        return rows

    def lab_state(self, now):
        lab = self.experiment
        steps, duration = plan(self.test, self.minutes)
        elapsed = lab.seconds(now) if lab else 0
        result = ""
        rows = []
        if lab:
            if lab.state == "done":
                result = " · ".join(lab.outcome())
            for r in lab.results:
                s = r["stats"]
                detail = f"{s['count']} prov   ·   {fmt(s['rate'], ' /s', 2)}   ·   lucka {fmt(s['longest'], ' s')}   ·   median {fmt(s['median'], ' dBm')}   ·   σ {fmt(s['deviation'], ' dB')}   ·   slut {'ja' if r['fresh'] else 'nej'}"
                rows.append(r["step"] + "      " + ("Överhoppat" if r["skipped"] else detail))
        left = math.ceil(duration - elapsed)
        return {
            "tests": list(TESTS),
            "index": self.test,
            "minutes": self.minutes,
            "instruction": INSTRUCTIONS[self.test],
            "criteria": COMMON + CRITERIA[self.test],
            "step": lab.step if lab else steps[0],
            "time": f"{left // 60:02}:{left % 60:02}",
            "progress": elapsed / duration,
            "state": lab.state if lab else "idle",
            "result": result,
            "results": rows,
            "marks": len(lab.marks) if lab else 0,
            "verified": bool(lab and lab.verified),
            "canIdentify": bool(
                lab
                and lab.meta.get("discovery")
                and self.selected
                and not lab.verified
                and not lab.uncertain
            ),
            "recheck": bool(
                lab
                and lab.index == 5
                and lab.state == "done"
                and not lab.uncertain
                and lab.meta["verified"]
                and not lab.rechecked
            ),
        }

    def sound_tick(self):
        now = clock()
        proc = self.processor
        fresh = self.sound and self.follow and proc.samples and proc.trend(now) != LOST
        if not fresh:
            self.audio.stop()
            return
        s = self.settings
        try:
            self.audio.play(
                now, proc.filtered, s["volume"], s["hz"], s["fast"] / 1000, s["slow"] / 1000
            )
        except (RuntimeError, OSError) as exc:
            self.log("WARNING", issue(exc))
            self.sound = False
            self.audio.stop()

    def refresh(self):
        now = clock()
        if now - self.last > 5 and self.scanning and not self.busy:
            self.busy = True
            self.stop_follow("Möjlig vila eller fördröjning.")
            self.spawn(self.stop("Möjlig vila eller fördröjning. Starta skanningen igen."))
        self.last = now
        proc = self.processor
        p = proc.samples[-1] if proc.samples else None
        trend = proc.trend(now)
        fresh = bool(p and self.follow and trend != LOST)
        if self.testing and not self.busy:
            self.experiment.tick(now)
        if trend == LOST and self.follow and self.state.get("trend") != LOST:
            if self.testing and self.test == 5:
                self.experiment.uncertain = True
            self.log("WARNING", "Vald signal förlorad. Inget automatiskt byte.")
        rows = self.device_rows(now)
        current = next((r for r in rows if r["selected"]), {})
        # Only selected measurements are retained in a series.
        s = proc.live_stats(self.started, now if self.follow or not p else p.t)
        env = {
            **self.info,
            **status(self.backend),
            "Adapter": self.adapter or NA,
            "Ström": ("På" if self.target.powered else "Av") if self.target else NA,
            "Funktioner": self.target.features if self.target else NA,
            "Passiv monitor": "Ja" if self.target and self.target.passive else "Ej påvisad",
            "Startad metod": self.scan_mode if self.scanning else "Stoppad",
            "Radioläge": self.mode if self.sim else "Ej verifierat",
        }
        details = {
            "Lokalnamn": current.get("name", NA),
            "Adress": current.get("addr", NA),
            "Adresstyp": current.get("kind", NA),
            "Tillverkare": current.get("maker", NA),
            "Tillverkar-ID": current.get("company", NA),
            "Annonserad TX": current.get("tx", NA),
            "Tjänster": current.get("uuid", NA),
            "Första observation": current.get("first", NA),
            "Senaste observation": current.get("last", NA),
        }
        metrics = {
            "Rå RSSI": fmt(p.raw if fresh else None, " dBm", 0),
            "Filtrerad": fmt(p.filtered if fresh else None, " dBm"),
            "Min": fmt(s["minimum"], " dBm", 0),
            "Max": fmt(s["maximum"], " dBm", 0),
            "Medel": fmt(s["mean"], " dBm"),
            "Median": fmt(s["median"], " dBm"),
            "Standardavvikelse": fmt(s["deviation"], " dB"),
            "Observationer": str(s["count"]),
            "Frekvens": fmt(s["rate"], " /s", 2),
            "Medelintervall": fmt(s["interval"], " s", 2),
            "Längsta uppehåll": fmt(s["longest"] if self.follow or p else None, " s"),
            "Signalålder": fmt(now - p.t if p else None, " s"),
            "Trend": fmt(p.slope if fresh else None, " dB/s", 2),
        }
        cfg = asdict(self.config)
        cfg["limits"] = list(cfg["limits"])
        self.state = {
            "sim": self.sim,
            "selection": self.selection_id,
            "mode": self.mode,
            "scanning": self.scanning,
            "busy": self.busy,
            "problem": self.problem,
            "adapter": self.adapter or NA,
            "adapters": [a.name for a in self.adapters],
            "powered": bool(self.target and self.target.powered),
            "passive": bool(self.target and self.target.passive),
            "scanMode": self.scan_mode,
            "modes": list(MODES),
            "paired": self.paired,
            "reveal": self.reveal,
            "following": self.follow,
            "testing": self.testing,
            "selectable": not self.testing or (self.test == 0 and not self.selected),
            "sound": self.sound,
            "scenarios": list(SCENARIOS),
            "scenario": getattr(self.backend, "scenario", ""),
            "seed": str(getattr(self.backend, "seed", 24)),
            "devices": rows,
            "chosen": current,
            "has": bool(current),
            "fresh": fresh,
            "level": LEVELS[p.level] if fresh else NA,
            "intensity": p.level + 1 if fresh else 0,
            "trend": trend if self.follow else "Följning av",
            "value": str(round(p.filtered)) if fresh else "—",
            "peak": fmt(proc.peak, " dBm", 0),
            "metrics": metrics,
            "environment": env,
            "details": details,
            "notice": self.notice,
            "config": cfg,
            "filters": list(FILTERS),
            "audio": self.settings,
            "lab": self.lab_state(now),
            "logs": [list(x) for x in (self.frozen if self.frozen is not None else self.logs)],
            "frozen": self.frozen is not None,
            "report": self.report,
            "exporting": self.exporting,
        }
        self.changed.emit()

    @Property("QVariantMap", notify=changed)
    def data(self):
        return self.state

    @Slot(float, result="QVariantMap")
    def series(self, seconds):
        samples = self.processor.samples
        now = clock() if self.follow or not samples else samples[-1].t
        begin = now - seconds if seconds else min(self.started, now - 1)
        start = bisect_left(samples, begin, key=lambda p: p.t)
        stride = max(1, (len(samples) - start) // 900)
        points = []
        for i in range(start, len(samples)):
            p = samples[i]
            if (i - start) % stride == 0 or p.gap or i == len(samples) - 1 or samples[i + 1].gap:
                points.append([(p.t - begin) / (now - begin), p.raw, p.filtered, p.peak, p.gap])
        return {"points": points, "span": now - begin}

    def begin_test(self, args):
        discovery = self.test == 0 and self.scanning and not self.selected
        if not discovery and (not self.follow or not self.selected):
            raise ValueError("Välj och följ först din egen enhet.")
        if self.testing:
            self.experiment.start(clock())
            return
        note = mask(args["note"].strip())
        if not args["own"]:
            raise ValueError("Bekräfta att det är din egen testutrustning.")
        if args["verified"] and not note:
            raise ValueError("Beskriv hur identiteten styrktes.")
        meta = {
            "simulation": self.sim,
            "mode": self.mode,
            "paired": self.paired,
            "time": stamp(),
            "environment": self.state["environment"],
            "adapter": self.adapter,
            "method": self.scan_mode,
            "phone": mask(args["phone"].strip()) or NA,
            "screen": ["Nära / manuellt", "Låst", "Öppet och låst", "Låst", "Låst", "Låst"][
                self.test
            ],
            "note": note,
            "verified": args["verified"] and not discovery,
            "discovery": discovery,
            "scenario": getattr(self.backend, "scenario", None),
            "seed": getattr(self.backend, "seed", None),
        }
        self.experiment = Experiment(self.test, self.minutes, self.config, meta)
        self.report = ""
        self.experiment.start(clock())
        self.log("INFO", "Test pågår · " + TESTS[self.test])

    async def write_report(self, lab):
        try:
            # Qt pumps the asyncio loop even where a socketpair wakeup is blocked.
            future = self.writer.submit(lambda: export(lab.report()))
            output = await asyncio.wrap_future(future)
            if self.experiment is lab:
                self.report = str(output)
            self.log("INFO", "JSON, CSV och HTML sparade. Öppna rapporten i S24 Discovery Lab.")
        finally:
            self.exporting = False

    @Slot(str, "QVariantMap")
    def action(self, name, args):
        try:
            self.handle(name, args)
        except (ValueError, RuntimeError, KeyError, IndexError, OSError) as exc:
            self.log("WARNING", issue(exc))
        self.refresh()

    def handle(self, name, a):
        now = clock()
        value = a.get("value")
        lab = self.experiment
        if name == "scan" and not self.busy:
            if not self.scanning and self.problem:
                raise ValueError(self.problem)
            if not self.scanning and self.scan_mode == MODES[0] and not self.state["passive"]:
                raise ValueError("Passivt stöd saknas. Välj Aktiv BLE under Inställningar.")
            self.busy = True
            self.spawn(self.stop() if self.scanning else self.start())
        elif name == "select" and self.state["selectable"] and self.scanning:
            self.clear_selection()
            self.selected = list(self.devices)[value]
            if self.testing:
                self.follow = True
                self.started = now
                lab.mark(now, "Kandidat vald manuellt")
                self.log("INFO", "Följer kandidaten under återstoden av grundtestet.")
                return
            self.experiment = None
            self.report = ""
            self.log("INFO", "Kandidat vald för sessionen. Starta följning för mätning.")
        elif name == "follow" and self.selected and self.scanning:
            if self.follow:
                self.stop_follow("Följning stoppad")
            else:
                self.follow = True
                self.selection_id += 1
                self.started = now
                self.processor = Processor(self.config)
                self.log("INFO", "Följer vald adress.")
        elif name == "sound":
            self.sound = not self.sound
        elif name == "reset":
            self.processor.reset_peak()
            self.log("INFO", "Toppvärde nollställt.")
        elif name == "reveal":
            self.reveal = not self.reveal
        elif name == "freeze":
            self.frozen = list(self.logs) if self.frozen is None else None
        elif name == "clear":
            self.logs.clear()
            self.frozen = None
        elif name in ("copy", "logExport"):
            content = self.mode + "\n" + value
            if name == "copy":
                QGuiApplication.clipboard().setText(content)
            else:
                path = directory(self.sim, self.paired) / f"blipfalk-{int(now * 1000)}.log"
                path.write_text(content, encoding="utf-8")
                self.log("INFO", f"Logg sparad · {path}")
        elif name == "open" and self.report:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(self.report)):
                raise RuntimeError("Öppna filen manuellt · " + self.report)
        elif name == "export" and not self.exporting:
            if not lab or lab.state != "done":
                raise ValueError("Avsluta först ett eget test i S24 Discovery Lab.")
            self.exporting = True
            self.spawn(self.write_report(lab))
        elif name == "test":
            self.begin_test(a)
        elif (
            name == "identify"
            and lab
            and lab.index == 0
            and lab.meta.get("discovery")
            and self.selected
        ):
            note = mask(value.strip())
            if not note:
                raise ValueError("Ange hur du har kontrollerat kandidaten.")
            lab.meta.update(note=note, verified=True)
            self.report = ""
            self.log("INFO", "Manuell identitetskontroll antecknad.")
        elif name == "pause" and self.testing:
            lab.pause(now)
        elif name == "abort" and self.testing:
            lab.finish(now, error="Avbrutet av användaren.")
        elif name == "skip" and self.testing and self.test == 3:
            lab.finish(now, skip=True)
        elif name == "mark" and self.testing:
            lab.mark(now, mask(value))
        elif name == "recheck" and lab and lab.index == 5 and lab.state == "done":
            lab.rechecked = True
            self.report = ""
        elif name == "uncertain" and lab:
            lab.uncertain = True
            self.report = ""
        elif name in ("minutes", "experiment") and not self.testing:
            self.experiment = None
            self.report = ""
            if name == "minutes":
                self.minutes = value
            else:
                self.test = value
        elif name == "audio":
            if (
                0 <= a["volume"] <= 100
                and 100 <= a["hz"] <= 2400
                and 80 <= a["fast"] <= a["slow"] <= 5000
            ):
                self.settings = a
                self.log("INFO", "Ljudinställningar uppdaterade.")
            else:
                raise ValueError("Kontrollera pulsintervallen.")
        elif name in ("limits", "config") and not self.testing:
            data = asdict(self.config)
            if name == "limits":
                data["limits"] = tuple(int(v) for v in value.split())
            else:
                data.update(a)
            self.config = Config(**data)
            self.selection_id += 1
            self.processor = Processor(self.config)
            self.started = now
            self.log("INFO", "Ny signalserie med uppdaterade inställningar.")
        elif (
            name in ("adapter", "mode", "paired", "scenario", "seed")
            and not self.scanning
            and not self.busy
        ):
            if name == "adapter":
                self.adapter = value
            elif name == "mode":
                self.scan_mode = value
            elif name == "paired":
                self.paired = not self.paired
            elif name == "scenario" and self.sim:
                self.backend.scenario = value
            elif name == "seed" and self.sim:
                self.backend.seed = int(value)
            self.clear_selection()
            self.devices.clear()
            self.experiment = None
            self.report = ""
            self.spawn(self.probe())
