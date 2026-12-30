"""Rebuild a font when its sources change."""
import subprocess
from pathlib import Path

from watchfiles import watch

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"

for changes in watch(SOURCES, debounce=1500):
    names = sorted({Path(p).relative_to(SOURCES).parts[0] for _, p in changes})
    names = [n for n in names if (SOURCES / n / f"{n}.designspace").exists()]
    if not names:
        continue
    print("Rebuilding", ", ".join(names), flush=True)
    r = subprocess.run([ROOT / "build.sh", *names], capture_output=True, text=True)
    print("Done" if r.returncode == 0 else "Build failed:\n" + r.stderr[-1500:], flush=True)
