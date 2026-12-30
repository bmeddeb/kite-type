"""Flag overlaps for renderers and write the WOFF2."""
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import OverlapMode, setMacOverlapFlags
for p in sys.argv[1:]:
    f = TTFont(p)
    setMacOverlapFlags(f["glyf"])
    f.save(p)
    f.flavor = "woff2"
    f.save(p.replace("[wght].ttf", ".woff2"))
