"""Explicit, local exports only. No device index or background history."""

import csv
import html
import json
import os
import re
from datetime import datetime
from pathlib import Path

ADDRESS = re.compile(r"(?i)(?:[\da-f]{2}[:_-]){5}[\da-f]{2}")


def mask(text):
    return ADDRESS.sub("••:••:••:••:••:••", str(text))


def report_folder(simulation, paired=False):
    """Resolve the destination for display without creating an empty folder."""
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    return (
        data.absolute()
        / "blipfalk"
        / ("simulation" if simulation else "physical")
        / ("paired" if paired else "standard")
    )


def directory(simulation, paired=False):
    folder = report_folder(simulation, paired)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return folder


def chart(result):
    series = result["series"]
    if not series:
        return "<p>Inga observationer.</p>"
    svg = ['<svg viewBox="0 0 840 200" role="img" aria-label="Rå och filtrerad RSSI i dBm">']

    def y(v):
        return 12 + (20 - v) * 1.12

    for level in (-120, -90, -60, -30, 0):
        svg.append(
            f'<path d="M45 {y(level)}H832" stroke="#30394F"/><text x="0" y="{y(level) + 4}">{level}</text>'
        )
    for key, color in (("raw", "#BB9AF7"), ("filtered", "#7DCFFF")):
        path = []
        for i, p in enumerate(series):
            x = 45 + 787 * p["t"] / max(0.01, result["duration"])
            split = (
                i == 0
                or p["gap"]
                or any(
                    series[i - 1]["t"] <= m["t"] <= p["t"]
                    for m in result["marks"]
                    if m["label"] == "Paus"
                )
            )
            path.append(f"{'M' if split else 'L'}{x:.2f} {y(p[key]):.2f}")
            if split:
                svg.append(f'<circle cx="{x}" cy="{y(p[key])}" r="2" fill="{color}"/>')
        svg.append(f'<path d="{" ".join(path)}" fill="none" stroke="{color}" stroke-width="1.5"/>')
    svg.append(
        f'<text x="45" y="196">0 s</text><text x="764" y="196">{result["duration"]:.1f} s</text></svg>'
    )
    return "".join(svg)


def render(report):
    def esc(v):
        return html.escape(str(v))

    def pairs(fields):
        return (
            "<dl>"
            + "".join(
                f"<div><dt>{esc(k)}</dt><dd>{esc(v if v != '' else 'N/A')}</dd></div>"
                for k, v in fields.items()
            )
            + "</dl>"
        )

    title = f"BlipFalk · {esc(report['test'])} · {esc(report['mode'])}"
    out = [
        f"""<!doctype html><html lang="sv"><meta charset="utf-8"><title>{title}</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
    body{{background:#10131C;color:#C0CAF5;font:15px/1.5 system-ui,sans-serif;margin:32px auto;max-width:980px;padding:0 24px;overflow-wrap:anywhere}}
    h1{{font-size:24px}}h2{{font-size:20px;margin-top:8px}}h2,strong{{color:#7dcfff}}svg{{width:100%}}
    section{{padding:16px 24px;background:#181D2B;border-radius:12px;margin:16px 0}}
    text{{font:13px monospace;fill:#c0caf5}}dl{{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:16px}}
    dt{{color:#a9b1d6;font-size:13px}}dd{{margin:0;font:16px/1.6 monospace}}details{{padding:16px}}summary{{cursor:pointer}}
    </style><h1>{title}</h1>
    <h2>{esc(report["result"])} · {esc(report["conclusion"])}</h2>
    <p>{esc(report["criteria"])}</p>"""
    ]
    out.append(
        pairs(
            {
                "Start": report["time"],
                "Mobilmodell": report["phone"],
                "Skärmläge": report["screen"],
                "Identitet": report["identity"],
                "Metod": report["method"],
                "Adapter": report["adapter"],
                "Jämförelse": "Parkopplad" if report["paired"] else "Utan parkoppling",
            }
        )
    )
    if report.get("note"):
        out.append(f"<p>{esc(report['note'])}</p>")
    labels = {
        "count": ("Prov", ""),
        "rate": ("Frekvens", " /s"),
        "minimum": ("Min", " dBm"),
        "maximum": ("Max", " dBm"),
        "mean": ("Medel", " dBm"),
        "median": ("Median", " dBm"),
        "deviation": ("Standardavvikelse", " dB"),
        "interval": ("Medelintervall", " s"),
        "longest": ("Längsta uppehåll", " s"),
        "age": ("Slutålder", " s"),
    }
    for r in report["results"]:
        out.append(f"<section><h2>{esc(r['step'])} {'· överhoppat' if r['skipped'] else ''}</h2>")
        values = {}
        for k, v in r["stats"].items():
            label, unit = labels[k]
            values[label] = str(round(v, 2)).replace(".", ",") + unit if v is not None else "N/A"
        out.append(pairs(values))
        out.append(
            f"<p>Färsk slutsignal {'ja' if r['fresh'] else 'nej'} · råvärde i lila och filter i cyan (dBm)</p>{chart(r)}"
        )
        for m in r["marks"]:
            out.append(f"<p>{m['t']:.1f} s · {esc(m['label'])}</p>")
        for m in r["movement"]:
            delay = "N/A" if m["delay"] is None else str(m["delay"]) + " s"
            out.append(f"<p>{m['t']:.1f} s · {esc(m['score'])} · fördröjning {delay}</p>")
        out.append("</section>")
    out.extend(f"<p>{esc(note)}</p>" for note in report["errors"] + report["limitations"])
    out.append(
        "<details><summary>Miljö och filter</summary>"
        + pairs(report["environment"])
        + pairs(report["config"])
        + "</details>"
    )
    if report["simulation"]:
        out.append(
            pairs(
                {"Scenario": report.get("scenario", "N/A"), "Slumpfrö": report.get("seed", "N/A")}
            )
        )
    return "".join(out) + "</html>"


def csv_cell(v):
    if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + v
    return v


def export(report):
    root = directory(report["simulation"], report["paired"])
    folder = root / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(mode=0o700)
    path = folder / "blipfalk"

    def dump(v):
        return json.dumps(v, ensure_ascii=False, allow_nan=False)

    path.with_suffix(".json").write_text(dump(report), encoding="utf-8")
    fields = ["t", "raw", "filtered", "slope", "trend", "level", "peak", "gap"]
    meta = {
        k: v if not isinstance(v, (dict, list, tuple)) else dump(v)
        for k, v in report.items()
        if k != "results"
    }
    with path.with_suffix(".csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [*meta, "step", "duration", "skipped", "fresh", "stats", "marks", "movement", *fields]
        )
        for r in report["results"]:
            header = [
                *meta.values(),
                r["step"],
                r["duration"],
                r["skipped"],
                r["fresh"],
                dump(r["stats"]),
                dump(r["marks"]),
                dump(r["movement"]),
            ]
            for p in r["series"] or [{}]:
                writer.writerow(csv_cell(v) for v in [*header, *(p.get(k) for k in fields)])
    output = path.with_suffix(".html")
    output.write_text(render(report), encoding="utf-8")
    return output
