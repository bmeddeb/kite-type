#!/usr/bin/env bash
# Edit the fonts in the browser. Saves go straight to sources/, and the fonts
# rebuild a few seconds after each save.
#
#   ./studio.sh              this computer only
#   ./studio.sh 192.0.2.10   also reachable by others on that network address.
#                            There is no password: anyone who can reach it can
#                            edit the fonts, so use it on trusted networks only.
set -euo pipefail
cd "$(dirname "$0")"
HOST=${1:-localhost}
[ -x .studio/bin/fontra ] || { echo "Run ./setup.sh first."; exit 1; }
trap 'kill $(jobs -p) 2>/dev/null' EXIT
.studio/bin/python -m http.server 8001 --directory "$PWD" --bind "$HOST" >/dev/null 2>&1 &
.studio/bin/python tools/watch.py &
echo "Editor:   http://$HOST:8000"
echo "Specimen: http://$HOST:8001/specimen/  (refresh after a rebuild)"
.studio/bin/fontra --host "$HOST" --http-port 8000 filesystem sources
