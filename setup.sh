#!/usr/bin/env bash
# Install the build tools (.venv) and the Fontra editor (.studio).
# Needs Python 3.11+, git, and Node.js 24+ for Fontra.
set -euo pipefail
cd "$(dirname "$0")"
FONTRA=2026.12.1
for e in .venv .studio; do
  [ -x "$e/bin/pip" ] || python3 -m venv "$e" || {
    echo "Could not create $e. On Debian or Ubuntu, install python3-venv first."; exit 1; }
done
.venv/bin/pip install -q -r requirements.txt & a=$!
.studio/bin/pip install -q "git+https://github.com/fontra/fontra@$FONTRA" & b=$!
wait $a; wait $b
echo "Ready. Run ./studio.sh to start editing."
