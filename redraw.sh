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
GEIST=d07fbc10040381664adb11ca590ba9402ee1914c
HEEBO=76c7d53856
VAZIRMATN=082fd58575
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
curl -fsSL "https://codeload.github.com/vercel/geist-font/tar.gz/$GEIST" | tar -xz -C "$tmp" --strip-components=1 \
  --wildcards "*/sources/Geist.glyphspackage" "*/sources/GeistMono.glyphspackage" \
  "*/sources/Geist-Italic.glyphspackage" "*/sources/GeistMono-Italic.glyphspackage"
mkdir -p "$tmp/heebo" "$tmp/vazirmatn" "$tmp/ufo/heebo"
curl -fsSL "https://codeload.github.com/OdedEzer/heebo/tar.gz/$HEEBO" | tar -xz -C "$tmp/heebo" --strip-components=1
curl -fsSL "https://codeload.github.com/rastikerdar/vazirmatn/tar.gz/$VAZIRMATN" | tar -xz -C "$tmp/vazirmatn" --strip-components=1
pids=()
glyphs2ufo "$tmp/heebo/sources/Heebo.glyphs" -m "$tmp/ufo/heebo" \
  --designspace-path "$tmp/ufo/heebo/Heebo.designspace" > "$tmp/heebo.log" 2>&1 & pids+=($!)
python tools/arabic_ufo.py "$tmp/vazirmatn/sources" "$tmp/ufo/vazirmatn" > "$tmp/vazirmatn.log" 2>&1 & pids+=($!)
for f in Geist GeistMono Geist-Italic GeistMono-Italic; do
  mkdir -p "$tmp/ufo/$f"
  glyphs2ufo "$tmp/sources/$f.glyphspackage" -m "$tmp/ufo/$f" \
    --designspace-path "$tmp/ufo/$f/$f.designspace" > "$tmp/$f.log" 2>&1 & pids+=($!)
done
for p in "${pids[@]}"; do wait "$p" || { cat "$tmp"/*.log; exit 1; }; done
python tools/make_sources.py "$tmp/ufo" sources
python tools/make_rtl.py "$tmp/ufo/heebo" "$tmp/ufo/vazirmatn" "$tmp/vazirmatn/sources" sources/KiteSans sources
