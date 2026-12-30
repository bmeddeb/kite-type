"""Convert Vazirmatn's FontForge sources to UFO.

sfdLib cannot read contextual kerning, so it is taken out here. make_rtl.py reads
it from the original files and writes it back as feature code.
"""
import re
import subprocess
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
jobs = []
for m in ("Thin", "Regular", "Black"):
    text = (src / f"Vazirmatn-{m}.sfd").read_text()
    clean = out / f"Vazirmatn-{m}.sfd"
    clean.write_text(re.sub(r"^ChainPos2:.*?^EndFPST\n", "", text, flags=re.M | re.S))
    jobs.append(subprocess.Popen(["sfd2ufo", clean, out / f"Vazirmatn-{m}.ufo"]))
sys.exit(max(j.wait() for j in jobs))
