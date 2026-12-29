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

from blipfalk import __version__
from blipfalk.audio.pulse import Pulse
from blipfalk.bluetooth.base import MODES, NA, BluetoothBackend, clock
from blipfalk.bluetooth.simulation import SCENARIOS
from blipfalk.diagnostics.system import environment, status
from blipfalk.signal.comparison import MIN_DELTA, MIN_SAMPLES, MIN_SPAN, Comparison
from blipfalk.signal.lab import COMMON, CRITERIA, INSTRUCTIONS, TESTS, Experiment, plan
from blipfalk.signal.processing import FILTERS, LEVELS, LOST, Config, Processor
from blipfalk.storage import preferences
from blipfalk.storage.reports import directory, export, mask, report_folder

WAITING_RSSI = "Väntar på RSSI"


def fmt(v, unit="", digits=1):
    return NA if v is None else f"{v:.{digits}f}{unit}".replace(".", ",")


def stamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def issue(exc):
    return mask(str(exc) or type(exc).__name__)


class Controller(QObject):
    changed = Signal()
    sampleArrived = Signal()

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
        self.settings_error = ""
        try:
            prefs = preferences.load(self.sim)
        except (ValueError, OSError, RecursionError):
            prefs = preferences.Preferences()
            self.settings_error = "Kunde inte läsa inställningarna. Standardvärden används."
        self.preferred_adapter = prefs.adapter
        self.scan_mode = prefs.mode
        self.scanning = self.busy = self.follow = self.paired = False
        self.problem = ""
        self.info = {}
        self.devices = {}
        self.comparison = None
        self.selection_id = 0
        self.selected = ""
        self.reveal = False
        self.config = prefs.config
        self.processor = Processor(self.config)
        self.started = clock()
        self.sound = False
        self.audio = Pulse()
        self.settings = prefs.audio
        self.preview_until = 0
        self.logs = deque(maxlen=400)
        self.frozen = None
        self.report = ""
        self.exporting = False
        self.export_task = None
        self.export_error = ""
        self.notice = "Starta skanning och välj en egen testenhet."
        self.test = 0
        self.minutes = 5
        self.experiment = None
        self.probing = False
        self.last = clock()
        self.state = {}
        self.log("INFO", self.mode)
        if self.settings_error:
            self.log("WARNING", self.settings_error)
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
        return task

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
                    available = [a.name for a in self.adapters if a.powered]
                    self.adapter = (
                        self.preferred_adapter
                        if self.preferred_adapter in available
                        else available[0]
                        if available
                        else self.adapters[0].name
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
        self.preview_until = 0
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
            self.busy = False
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
        self.preview_until = 0
        self.audio.stop()
        if self.testing:
            self.experiment.finish(clock(), error=reason)
        self.log("INFO", reason)

    async def stop(self, reason="Skanning stoppad"):
        self.busy = True
        self.scanning = False
        self.comparison = None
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
            # A requested export may not yet have reached the writer thread.
            if task is not self.export_task:
                task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        await self.stop("Avslutar")
        self.writer.shutdown(wait=True)

    def observe(self, o):
        self.check_resume(clock())
        if not self.scanning or self.busy or o.paired != self.paired:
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
        if self.comparison:
            self.comparison.observe(o)
        if self.selected != o.address or not self.follow:
            return
        p = self.processor.add(o.t, o.rssi)
        if p:
            self.sampleArrived.emit()
            if p.gap or (
                len(self.processor.samples) == 1 and self.state.get("trend") in (LOST, WAITING_RSSI)
            ):
                self.log("INFO", "Nytt RSSI för samma adress. Följningen fortsätter.")
                if self.testing and self.test == 5:
                    self.experiment.uncertain = True
            self.log("DEBUG", "Ny RSSI-observation · " + self.config.method)
            if self.testing:
                self.experiment.add(o)

    def device_rows(self, now):
        rows = []
        for i, (address, (o, count, first, last)) in enumerate(self.devices.items()):
            name, phone_hint = self.backend.label(o)
            age = now - o.t
            payload = self.backend.last_payload(address)
            payload_age = now - payload if payload is not None else None
            recent_data = payload_age is not None and payload_age < self.config.stale
            stale = age >= self.config.stale
            device_status = "Parkopplad" if o.paired else "Obekräftad"
            if stale:
                device_status = "RSSI saknas" if recent_data else "Förlorad"
            rows.append(
                {
                    "key": i,
                    "name": mask(name),
                    "addr": address if self.reveal else f"••:••:••:••:{address[-5:]}",
                    "kind": o.kind,
                    "phoneHint": phone_hint,
                    "maker": o.maker,
                    "company": NA if o.company is None else f"0x{o.company:04X}",
                    "uuid": ", ".join(o.services) or NA,
                    "tx": fmt(o.tx, " dBm", 0),
                    "count": count,
                    "rssi": o.rssi,
                    "age": age,
                    "payloadAge": payload_age,
                    "recentData": recent_data,
                    "bars": sum(o.rssi >= v for v in self.config.limits) + 1,
                    "first": first,
                    "last": last,
                    "selected": address == self.selected,
                    "stale": stale,
                    "status": device_status,
                }
            )
        return rows

    def comparison_state(self, now, rows):
        test = self.comparison
        if not test:
            return {"open": False, "results": []}
        test.tick(now)
        results = []
        if test.done:
            for address, row in zip(self.devices, rows, strict=True):
                readings, delta, clear = test.result(address)
                if not row["selected"] and not any(r.count for r in readings):
                    continue
                results.append(
                    {
                        "key": row["key"],
                        "medians": [fmt(r.median) for r in readings],
                        "counts": [r.count for r in readings],
                        "delta": delta,
                        "clear": clear,
                    }
                )
            results.sort(key=lambda r: (not r["clear"], r["delta"] is None, -(r["delta"] or 0)))
        return {
            "open": True,
            "step": len(test.steps),
            "running": test.started is not None,
            "done": test.done,
            "duration": test.duration,
            "left": math.ceil(test.duration - (now - test.started))
            if test.started is not None
            else 0,
            "seen": len(test.pending),
            "minimum": MIN_SAMPLES,
            "span": MIN_SPAN,
            "threshold": MIN_DELTA,
            "results": results,
            "matches": sum(r["clear"] for r in results),
        }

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
            "lastDirection": next(
                (m["label"] for m in reversed(lab.marks) if m["label"] in ("Mot", "Från")), ""
            )
            if lab and self.test == 4
            else "",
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
        self.check_resume(now)
        if self.preview_until > now and not self.follow:
            return
        if self.preview_until:
            self.audio.stop()
            self.preview_until = 0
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

    def check_resume(self, now):
        if now - self.last > 5 and self.scanning and not self.busy:
            self.busy = True
            self.stop_follow("Möjlig vila eller fördröjning.")
            self.spawn(self.stop("Möjlig vila eller fördröjning. Starta skanningen igen."))

    def refresh(self):
        now = clock()
        self.check_resume(now)
        self.last = now
        proc = self.processor
        p = proc.samples[-1] if proc.samples else None
        trend = proc.trend(now)
        fresh = bool(p and self.follow and trend != LOST)
        rows = self.device_rows(now)
        current = next((r for r in rows if r["selected"]), {})
        latest_other = min((row["age"] for row in rows if not row["selected"]), default=None)
        elapsed = now - (p.t if p else self.started)
        if self.follow and elapsed >= self.config.stale:
            # Advertising evidence can explain a missing RSSI value, but it
            # must never refresh samples, audio, trends or experiment results.
            trend = WAITING_RSSI if current.get("recentData") else LOST
            if self.testing and self.test == 5:
                self.experiment.uncertain = True
            if self.state.get("trend") != trend:
                if trend == WAITING_RSSI:
                    self.log("INFO", f"Annonsdata finns, men inget nytt RSSI på {elapsed:.1f} s.")
                else:
                    scope = (
                        "Andra adresser ger fortfarande RSSI."
                        if latest_other is not None and latest_other < self.config.stale
                        else "Inga färska RSSI-värden i den valda enhetslistan."
                    )
                    self.log(
                        "WARNING",
                        f"Vald adress saknar nytt RSSI sedan {elapsed:.1f} s. "
                        f"{scope} Skanningen fortsätter.",
                    )
        if self.testing and not self.busy:
            self.experiment.tick(now)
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
            "Annonsdataålder": fmt(current.get("payloadAge"), " s"),
            "Övriga, RSSI-ålder": fmt(latest_other if current else None, " s"),
            "Trend": fmt(p.slope if fresh else None, " dB/s", 2),
        }
        cfg = asdict(self.config)
        cfg["limits"] = list(cfg["limits"])
        self.state = {
            "version": __version__,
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
            "comparison": self.comparison_state(now, rows),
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
            "settingsError": self.settings_error,
            "previewing": bool(self.preview_until),
            "lab": self.lab_state(now),
            "logs": [list(x) for x in (self.frozen if self.frozen is not None else self.logs)],
            "frozen": self.frozen is not None,
            "report": self.report,
            "reportFolder": str(report_folder(self.sim, self.paired)),
            "exportError": self.export_error,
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

    def clear_report(self):
        self.report = ""
        self.export_error = ""

    def begin_test(self, args):
        if self.comparison:
            raise ValueError("Avsluta först jämförelsen i Enheter.")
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
        self.clear_report()
        self.experiment.start(clock())
        self.log("INFO", "Test pågår · " + TESTS[self.test])

    async def write_report(self, lab):
        try:
            future = asyncio.wrap_future(self.writer.submit(lambda: export(lab.report())))
            # The Qt timer stops on exit. A timed wait also works on systems
            # where the asyncio loop cannot be woken from another thread.
            while not future.done():
                await asyncio.wait({future}, timeout=0.1)
            output = future.result()
            if self.experiment is lab:
                self.report = str(output)
            self.log("INFO", "JSON, CSV och HTML sparade. Öppna rapporten i S24 Discovery Lab.")
        except (OSError, ValueError, TypeError, RuntimeError) as exc:
            error = "Exporten misslyckades. " + issue(exc)
            if self.experiment is lab:
                self.export_error = error
            self.log("ERROR", error)
        finally:
            self.exporting = False
            self.export_task = None
            self.refresh()

    @Slot(str, "QVariantMap")
    def action(self, name, args):
        try:
            self.handle(name, args)
        except (ValueError, RuntimeError, KeyError, IndexError, OSError) as exc:
            self.log("WARNING", issue(exc))
        self.refresh()

    def save_preferences(self):
        try:
            prefs = preferences.Preferences(
                self.config, self.scan_mode, self.preferred_adapter, self.settings
            )
            preferences.save(self.sim, prefs)
            self.settings_error = ""
        except (ValueError, OSError):
            self.settings_error = (
                "Kunde inte spara inställningarna. Ändringen gäller bara den här körningen."
            )
            self.log("WARNING", self.settings_error)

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
        elif name == "compare" and self.scanning and not self.busy and not self.testing:
            if self.comparison is None or self.comparison.done:
                # BR/EDR inquiries can be much less frequent than BLE updates.
                self.comparison = Comparison(45 if self.scan_mode == MODES[2] else 12)
        elif name == "measure" and self.comparison and not self.busy:
            self.comparison.start(now)
        elif name == "closeComparison":
            self.comparison = None
        elif name == "select" and self.state["selectable"] and self.scanning:
            self.comparison = None
            self.clear_selection()
            self.selected = list(self.devices)[value]
            if self.testing:
                self.follow = True
                self.started = now
                lab.mark(now, "Kandidat vald manuellt")
                self.log("INFO", "Följer kandidaten under återstoden av grundtestet.")
                return
            self.experiment = None
            self.clear_report()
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
        elif name == "openFolder":
            folder = report_folder(self.sim, self.paired)
            if not folder.is_dir():
                raise ValueError(
                    "Ingen rapportmapp hittades i detta läge. Kontrollera sökvägen i labbet."
                )
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))):
                raise RuntimeError(f"Öppna mappen manuellt · {folder}")
        elif name == "open" and self.report:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(self.report)):
                raise RuntimeError("Öppna filen manuellt · " + self.report)
        elif name == "export" and not self.exporting:
            if not lab or lab.state != "done":
                raise ValueError("Avsluta först ett eget test i S24 Discovery Lab.")
            self.export_error = ""
            self.exporting = True
            self.export_task = self.spawn(self.write_report(lab))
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
            self.clear_report()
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
            self.clear_report()
        elif name == "uncertain" and lab:
            lab.uncertain = True
            self.clear_report()
        elif name in ("minutes", "experiment") and not self.testing:
            self.experiment = None
            self.clear_report()
            if name == "minutes":
                self.minutes = value
            else:
                self.test = value
        elif name == "preview" and not self.follow and not self.testing:
            self.audio.stop()
            self.audio.preview(self.settings["volume"], self.settings["hz"])
            self.preview_until = clock() + 0.4
        elif name == "audio":
            if preferences.valid_audio(a):
                self.settings = a
                self.log("INFO", "Ljudinställningar uppdaterade.")
                self.save_preferences()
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
            self.save_preferences()
        elif (
            name in ("adapter", "mode", "paired", "scenario", "seed")
            and not self.scanning
            and not self.busy
        ):
            if name == "adapter":
                if value not in (adapter.name for adapter in self.adapters):
                    raise ValueError("Välj en tillgänglig adapter.")
                self.adapter = value
                self.preferred_adapter = value
            elif name == "mode":
                if value not in MODES:
                    raise ValueError("Välj en skanningsmetod.")
                self.scan_mode = value
            elif name == "paired":
                self.paired = not self.paired
            elif name == "scenario" and self.sim:
                self.backend.scenario = value
            elif name == "seed" and self.sim:
                self.backend.seed = int(value)
            if name in ("adapter", "mode"):
                self.save_preferences()
            self.clear_selection()
            self.devices.clear()
            self.experiment = None
            self.clear_report()
            self.spawn(self.probe())
