#!/usr/bin/env bash
# Installera den lokala uv-miljöns startare utan att skriva i systemkataloger.
set -euo pipefail
cd "$(dirname "$0")/.."
data="${XDG_DATA_HOME:-$HOME/.local/share}"
bin="${BLIPFALK_BIN_HOME:-$HOME/.local/bin}"
brand="src/blipfalk/assets/brand"
theme="$data/icons/hicolor"
executable="$PWD/.venv/bin/blipfalk"
if [[ ! -x "$executable" ]]; then
    echo "Kör uv sync först." >&2
    exit 1
fi
if [[ -e "$bin/blipfalk" || -L "$bin/blipfalk" ]]; then
    if [[ "$(readlink "$bin/blipfalk" || true)" != "$executable" ]]; then
        echo "En annan startare finns redan i $bin/blipfalk." >&2
        exit 1
    fi
else
    install -d "$bin"
    ln -s "$executable" "$bin/blipfalk"
fi
install -Dm644 packaging/blipfalk.desktop "$data/applications/blipfalk.desktop"
for size in 16 24 32 48 64 128 256 512; do
    install -Dm644 "$brand/blipfalk-$size.png" "$theme/${size}x${size}/apps/blipfalk.png"
done
for icon in blipfalk blipfalk-symbolic; do
    install -Dm644 "$brand/$icon.svg" "$theme/scalable/apps/$icon.svg"
done
echo "BlipFalk installerad i $bin och $data."
