"""Geist masters in, Kite masters out."""
import copy, math, shutil, sys
from pathlib import Path
import ufoLib2
from fontTools.designspaceLib import DesignSpaceDocument
sys.path.insert(0, str(Path(__file__).parent))
import draw
import language

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
CHANGED = "a g l t y G K Q R I zero one four seven ampersand".split()
JOBS = {"Geist": ("Sans", "Kite Sans", ["Thin", "Regular", "Black"]),
        "GeistMono": ("Mono", "Kite Mono", ["Thin", "Regular", "UltraBlack"]),
        "Geist-Italic": ("Sans", "Kite Sans", ["ThinItalic", "Italic", "BlackItalic"]),
        "GeistMono-Italic": ("Mono", "Kite Mono", ["ThinItalic", "Italic", "BlackItalic"])}
# characters that are straightened while an italic is being edited
SLANTED = CHANGED + ["O", "I.ss05", "zero.ss09", "zero.tf", "one.tf"]


def shear(u, names, k, pivot):
    for n in names:
        for c in (u[n] if n in u else ()):
            for p in c:
                p.x += k * (p.y - pivot)


def edit_italic(u, f, m):
    k = math.tan(math.radians(-u.info.italicAngle))
    bar = [p for c in u["I"] for p in c]
    mid = sum(p.x for p in bar) / len(bar)
    height = sum(p.y for p in bar) / len(bar)
    pivot = height - (mid - u["I"].width / 2) / k      # the straight I sits centred
    keep = {n: [(p.x, p.y) for c in u[n] for p in c] for n in ("O",)}
    shear(u, SLANTED, -k, pivot)
    edit(u, f, m, it=True, slant=k)
    shear(u, SLANTED, k, pivot)
    for n in SLANTED:
        for c in (u[n] if n in u else ()):
            for p in c:
                p.x, p.y = round(p.x), round(p.y)
    for p, (x, y) in zip((p for c in u["O"] for p in c), keep["O"]):
        p.x, p.y = x, y


def shift_composites(u, base, dw, dx, skip=()):
    """Keep accented versions aligned after a base character changes width."""
    for g in u:
        if g.name in skip or g.name == base:
            continue
        hit = [i for i, c in enumerate(g.components) if c.baseGlyph == base]
        if not hit:
            continue
        for i, c in enumerate(g.components):
            if c.baseGlyph != base:
                after = i > hit[0] and g.width > u[base].width * 1.3
                t = list(c.transformation)
                t[4] += dw if after else dx
                c.transformation = type(c.transformation)(*t)
        g.width += dw


def edit(u, f, m, it=False, slant=0.0):
    before = {n: u[n].width for n in CHANGED}
    if f == "Mono" and not it:
        # the tailed l becomes the default; Geist's flat-based l moves to set 3
        tail, flat = u["l.ss03"], u["l"]
        top = lambda g: next(a.x for a in g.anchors if a.name == "top")
        dx = top(tail) - top(flat)
        tail.contours[:], flat.contours[:] = list(flat.contours), list(tail.contours)
        tail.anchors[:], flat.anchors[:] = list(flat.anchors), list(tail.anchors)
        shift_composites(u, "l", 0, dx)
        shift_composites(u, "l.ss03", 0, -dx)
    plain_I = copy.deepcopy(u["I"])
    for n, fn in {"a": draw.a, "g": draw.g_, "l": draw.l, "t": draw.t, "y": draw.y,
                  "G": draw.G, "K": draw.K, "I": draw.I, "four": draw.four,
                  "seven": draw.seven, "ampersand": draw.ampersand}.items():
        fn(u[n], f, it=it) if n in "aglty" else fn(u[n], f)
    draw.R(u["R"], f, it=it, slant=slant)
    draw.one(u["one"], f, it=it)
    draw.Q(u["Q"], f, u["O"], it=it)
    if f == "Mono":
        ring = u["zero.ss09"]
        heavy = "Black" in m
        draw.narrow(ring, 24 if heavy else 20, fixed=True)
        if heavy:                   # room for a sturdier slash
            draw.widen(ring.contours[1], 30)
        x0, x1, y0, y1 = draw.ring_box(ring.contours[1])
        ox0, *_ = draw.ring_box(ring.contours[0])
        z = u["zero"]
        z.contours[0] = draw.slash(x0, x1, y0, y1, 0.82 * (x0 - ox0),
                                    most=0.40, long=0.38 if heavy else 0.33)
    else:
        z = u["zero"]
        stem = draw.ring_box(z.contours[1])[0] - draw.ring_box(z.contours[0])[0]
        draw.narrow(z, 26)
        box = draw.ring_box(z.contours[1])
        u["zero.ss09"].contours[0] = draw.slash(*box, 0.82 * stem)
        u["zero.ss09"].width = z.width
        tf = u["zero.tf"]
        tf.contours[:] = [copy.deepcopy(c) for c in z.contours]
        off = round((tf.width - z.width) / 2)
        for c in tf:
            for p in c:
                p.x += off
        draw.one(u["one.tf"], f, contour=max(range(2), key=lambda i: len(u["one.tf"].contours[i])))
        # the plain bar I moves to stylistic set 5
        alt, I = u["I.ss05"], u["I"]
        old_alt = alt.width
        alt_left = min(q.x for q in alt.contours[0])
        alt.contours[:] = plain_I.contours
        alt.width = plain_I.width
        # the AI and UI ligatures want the serifed I, which is now the default
        for n in ("A_I.dlig", "U_I.dlig"):
            for c in u[n].components:
                if c.baseGlyph == "I.ss05":
                    c.baseGlyph = "I"
                    m = list(c.transformation)
                    m[4] += alt_left - min(q.x for q in I.contours[0])
                    c.transformation = type(c.transformation)(*m)
                    u[n].width += I.width - old_alt
        shift_composites(u, "I.ss05", alt.width - old_alt, (alt.width - old_alt) / 2)
        dI = I.width - before["I"]
        # these borrow the I as a plain stroke, so they keep the bar
        borrowed = ["Yeru-cy"]
        shift_composites(u, "I", dI, dI / 2, skip=borrowed + ["A_I.dlig", "U_I.dlig"])
        for n in borrowed:
            for c in (u[n].components if n in u else []):
                if c.baseGlyph == "I":
                    c.baseGlyph = "I.ss05"
        shift_composites(u, "l", u["l"].width - before["l"], 0)
        for n, dx in (("I", dI / 2), ("I.ss05", (alt.width - old_alt) / 2)):
            for an in u[n].anchors:
                an.x += dx



def spread(fonts, mid, f, it):
    """Carry the design language to every other character."""
    names = [g.name for g in fonts[mid] if len(g.contours)]
    lean = {}
    for m, u in fonts.items():
        k = math.tan(math.radians(-u.info.italicAngle)) if it else 0.0
        lean[m] = k
        if k:
            shear(u, names, -k, 0)
    stem = 86
    jobs = language.plan(fonts[mid], stem)
    for m, u in fonts.items():
        done = set(language.follow(u, f, it))
        for n, job in jobs.items():
            if n not in done:
                language.apply(u[n], job)
        for layer in u.layers:                      # in-between drawings follow along
            if layer.name.startswith("{"):
                for n in [n for n in (*jobs, *done, *CHANGED) if n in layer]:
                    if n in jobs and n not in done:
                        if lean[m]:
                            shear(layer, [n], -lean[m], 0)
                        language.apply(layer[n], jobs[n])
                        if lean[m]:
                            shear(layer, [n], lean[m], 0)
                    else:
                        print("intermediate drawing dropped for", n)
                        del layer[n]
        if lean[m]:
            shear(u, names, lean[m], 0)
        for n in names:
            for c in u[n]:
                for p in c:
                    p.x, p.y = round(p.x), round(p.y)
    print(f, "italic" if it else "upright", len(jobs), "characters cut,", sorted(done), "followed")


for src, (f, family, ms) in JOBS.items():
    it = src.endswith("-Italic")
    base, new = src.removesuffix("-Italic"), family.replace(" ", "")
    out = OUT / src.replace(base, new)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    ds = DesignSpaceDocument.fromfile(SRC / src / f"{src}.designspace")
    fonts = {}
    for m in ms:
        u = ufoLib2.Font.open(SRC / src / f"{base}-{m}.ufo", lazy=False)
        (edit_italic if it else edit)(u, f, m)
        fonts[m] = u
    spread(fonts, ms[1], f, it)
    for m in ms:
        u = fonts[m]
        for name in [l.name for l in u.layers]:     # Geist's old backup layers
            if u.layers[name] is not u.layers.defaultLayer and not name.startswith("{"):
                del u.layers[name]
        u.info.familyName = family
        u.info.styleMapFamilyName = None
        u.info.postscriptFontName = None
        u.info.trademark = None
        u.info.openTypeNameDescription = (
            f"{family} is a modified version of {'Geist' if f == 'Sans' else 'Geist Mono'}, "
            "with redrawn signature characters.")
        u.features.text = u.features.text.replace("Alt I", "Plain I")
        u.info.openTypeOS2VendorID = "NONE"
        u.info.versionMajor, u.info.versionMinor = 0, 200
        u.save(out / f"{new}-{m}.ufo", overwrite=True)
    for s in ds.sources:
        s.filename = s.filename.replace(base, new)
        s.path = str(out / s.filename)
        s.familyName = family
        s.styleName = Path(s.filename).stem.split("-")[1] + (" 801" if s.layerName else "")
    for i in ds.instances:
        i.familyName = family
        i.filename = i.path = i.postScriptFontName = i.styleMapFamilyName = None
    ds.write(out / f"{src.replace(base, new)}.designspace")
    print("wrote", out)
