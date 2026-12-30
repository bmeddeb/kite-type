#!/usr/bin/env bash
# Edit the fonts in the browser. Saves go straight to sources/, and the fonts
# rebuild a few seconds after each save.
set -euo pipefail
cd "$(dirname "$0")"
[ -x .studio/bin/fontra ] || { echo "Run ./setup.sh first."; exit 1; }
trap 'kill $(jobs -p) 2>/dev/null' EXIT
.studio/bin/python -m http.server 8001 --bind 127.0.0.1 >/dev/null 2>&1 &
.studio/bin/python tools/watch.py &
echo "Editor:   http://localhost:8000"
echo "Specimen: http://localhost:8001/specimen/  (refresh after a rebuild)"
.studio/bin/fontra --host localhost --http-port 8000 filesystem sources
