import re
import struct
import subprocess
from pathlib import Path
from xml.etree import ElementTree

from PySide6.QtGui import QImage

BRAND = Path("src/blipfalk/assets/brand")


def test_actual_vectors_and_sizes():
    for suffix in ["", "-wordmark", "-symbolic"]:
        root = ElementTree.parse(BRAND / f"blipfalk{suffix}.svg")
        assert root.findall(".//{*}path")
        assert not root.findall(".//{*}image") and not root.findall(".//{*}text")
    for size in (16, 24, 32, 48, 64, 128, 256, 512):
        img = QImage(str(BRAND / f"blipfalk-{size}.png"))
        assert img.width() == img.height() == size and img.pixelColor(0, 0).alpha() == 0
    data = (BRAND / "blipfalk.ico").read_bytes()
    assert struct.unpack_from("<HHH", data) == (0, 1, 7)
    assert [data[6 + 16 * i] or 256 for i in range(7)] == [16, 24, 32, 48, 64, 128, 256]


def test_contrast():
    theme = Path("src/blipfalk/ui/Theme.qml").read_text()
    colors = dict(re.findall('color (\\w+): "#([A-F0-9]{6})"', theme))
    assert len(colors) == 13

    def lum(name):
        def linear(x):
            return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

        r, g, b = [linear(x / 255) for x in bytes.fromhex(colors[name])]
        return r * 0.2126 + g * 0.7152 + b * 0.0722 + 0.05

    for ink in ["ink", "sub", "cyan", "primary", "purple", "good", "warn", "bad"]:
        for surface in ["bg", "panel", "raised"]:
            assert lum(ink) / lum(surface) >= 4.5


def test_local_install(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("BLIPFALK_BIN_HOME", str(tmp_path / "bin"))
    subprocess.run(["bash", "scripts/install.sh"], check=True)
    assert (tmp_path / "bin/blipfalk").is_symlink()
    assert "Icon=blipfalk" in (tmp_path / "applications/blipfalk.desktop").read_text()
    assert (tmp_path / "icons/hicolor/16x16/apps/blipfalk.png").read_bytes() == (
        BRAND / "blipfalk-16.png"
    ).read_bytes()
