#!/usr/bin/env bash
# Recreate sources/ from Geist plus the rules in tools/draw.py.
# This replaces sources/, so any edits made there by hand or in Fontra are lost.
set -euo pipefail
cd "$(dirname "$0")"
[ "${1:-}" = "--replace-sources" ] || {
  echo "This overwrites every drawing in sources/, including edits made in Fontra."
  echo "To go ahead: ./redraw.sh --replace-sources"
  exit 1
}
[ -d .venv ] && export PATH="$PWD/.venv/bin:$PATH"
COMMIT=d07fbc10040381664adb11ca590ba9402ee1914c
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
curl -fsSL "https://codeload.github.com/vercel/geist-font/tar.gz/$COMMIT" | tar -xz -C "$tmp" --strip-components=1 \
  --wildcards "*/sources/Geist.glyphspackage" "*/sources/GeistMono.glyphspackage" \
  "*/sources/Geist-Italic.glyphspackage" "*/sources/GeistMono-Italic.glyphspackage"
pids=()
for f in Geist GeistMono Geist-Italic GeistMono-Italic; do
  mkdir -p "$tmp/ufo/$f"
  glyphs2ufo "$tmp/sources/$f.glyphspackage" -m "$tmp/ufo/$f" \
    --designspace-path "$tmp/ufo/$f/$f.designspace" > "$tmp/$f.log" 2>&1 & pids+=($!)
done
for p in "${pids[@]}"; do wait "$p" || { cat "$tmp"/*.log; exit 1; }; done
python tools/make_sources.py "$tmp/ufo" sources
