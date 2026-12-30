#!/usr/bin/env bash
# Build the fonts from sources/. Usage: ./build.sh [KiteSans KiteMono-Italic ...]
set -euo pipefail
cd "$(dirname "$0")"
[ -d .venv ] && export PATH="$PWD/.venv/bin:$PATH"
[ $# -gt 0 ] || set -- KiteSans KiteMono KiteSans-Italic KiteMono-Italic KiteSansHebrew KiteSansArabic
mkdir -p fonts
pids=()
for f in "$@"; do
  ( fontmake -m "sources/$f/$f.designspace" -o variable --output-path "fonts/$f[wght].ttf" --flatten-components
    python tools/finish.py "fonts/$f[wght].ttf" ) & pids+=($!)
done
for p in "${pids[@]}"; do wait "$p"; done
