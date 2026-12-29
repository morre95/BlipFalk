"""Lokala original, förhandsvisning och reservexport utan nätverksåtkomst."""

import re
import subprocess
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

design = Path("design")
assets = Path("design/local-preview")
assets.mkdir(exist_ok=True)


def shape(name):
    svg = (design / (name + ".svg")).read_text()
    return svg[svg.index(">") + 1 : svg.index("</svg>")]


def mono(source, color):
    return re.sub("#[a-fA-F0-9]{6}", color, source)


def svg(w, h, inner):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{inner}</svg>'


def place(body, x, y, size):
    return f'<g transform="translate({x} {y}) scale({size / 64})">{body}</g>'


def app(body):
    return svg(
        64, 64, '<rect width="64" height="64" rx="14" fill="#181D2B"/>' + place(body, 5, 5, 54)
    )


board = []
for i, name in enumerate(["falkprofil", "vingsignal", "bf-monogram"]):
    for j, bg in enumerate(["#10131C", "#F6F7FF"]):
        x, y = j * 416, i * 164
        body = shape(name)
        board.append(f'<rect width="416" height="164" x="{x}" y="{y}" fill="{bg}"/>')
        for k, item in enumerate([body, mono(body, "#10131C" if j else "#C0CAF5")]):
            board.append(place(item, x + 12 + 130 * k, y + 20, 120))
            for z, n in enumerate([16, 24, 32]):
                board.append(place(item, x + 280 + z * 42, y + 38 + 56 * k, n))
(design / "concepts.svg").write_text(svg(832, 492, "".join(board)))
bird = shape("falkprofil")
(assets / "blipfalk.svg").write_text(app(bird))
(assets / "blipfalk-symbolic.svg").write_text(svg(64, 64, mono(shape("falk-small"), "#232629")))
font = instantiateVariableFont(
    TTFont(Path("src/blipfalk/assets/fonts/Inter.ttf")), {"wght": 700, "opsz": 24}
)
glyphs = font.getGlyphSet()
scale = 30 / font["head"].unitsPerEm
x = 56
paths = place(bird, 0, 0, 48)
for char in "BlipFalk":
    glyph = glyphs[font.getBestCmap()[ord(char)]]
    pen = SVGPathPen(glyphs)
    glyph.draw(pen)
    paths += f'<path fill="#C0CAF5" transform="translate({x} 34) scale({scale} {-scale})" d="{pen.getCommands()}"/>'
    x += glyph.width * scale - 0.5
(assets / "blipfalk-wordmark.svg").write_text(svg(round(x + 2), 48, paths))
(design / "wordmark.svg").write_text(
    svg(
        round(x + 2),
        48,
        place(bird, 0, 0, 48)
        + '<text x="56" y="34" fill="#C0CAF5" font-family="Inter" font-size="30" font-weight="700">BlipFalk</text>',
    )
)
icons = []
for size in [16, 24, 32, 48, 64, 128, 256, 512]:
    target = assets / f"blipfalk-{size}.png"
    subprocess.run(
        ["rsvg-convert", "-w", str(size), "-o", target],
        input=app(shape("falk-small") if size <= 24 else bird).encode(),
        check=True,
    )
    if size <= 256:
        icons.append(target)
subprocess.run(["magick", *icons, assets / "blipfalk.ico"], check=True)
