"""Kite Sans Hebrew and Kite Sans Arabic: first drafts.

Hebrew starts from Heebo and Arabic from Vazirmatn, both under the SIL Open Font
License. They are scaled to Kite's units, given Kite's own Latin, figures and
punctuation, and finished with the same stroke-end rules as the rest of Kite.

  python make_rtl.py HEEBO_UFO_DIR VAZIRMATN_UFO_DIR VAZIRMATN_SFD_DIR KITE_SANS_DIR OUT
"""
import copy
import re
import shutil
import sys
from pathlib import Path

import ufoLib2
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor

import draw
import language

HEEBO, VAZIR, SFD, KITE, OUT = map(Path, sys.argv[1:6])
MASTERS = [("Thin", 100), ("Regular", 400), ("Black", 900)]
UPM = 1000
# Kite characters every font needs so that mixed text works on its own
SHARED = ([*range(0x20, 0x7F), 0xA0, 0xAB, 0xB0, 0xB1, 0xB7, 0xBB, 0xD7, 0xF7]
          + [0x2013, 0x2014, 0x2018, 0x2019, 0x201A, 0x201C, 0x201D, 0x201E, 0x2022, 0x2026,
             0x2030, 0x2039, 0x203A, 0x20AA, 0x20AC, 0x2116, 0x2122, 0x2212])


def scale(font, k):
    for g in font:
        g.width = round(g.width * k)
        for c in g:
            for p in c:
                p.x, p.y = round(p.x * k), round(p.y * k)
        for a in g.anchors:
            a.x, a.y = round(a.x * k), round(a.y * k)
        for c in g.components:
            t = list(c.transformation)
            t[4], t[5] = round(t[4] * k), round(t[5] * k)
            c.transformation = type(c.transformation)(*t)


def scale_fea(text, k):
    r = lambda s: str(round(int(s) * k))
    text = re.sub(r"<anchor (-?\d+) (-?\d+)", lambda m: f"<anchor {r(m[1])} {r(m[2])}", text)
    return re.sub(r"<(-?\d+) (-?\d+) (-?\d+) (-?\d+)>",
                  lambda m: "<" + " ".join(r(v) for v in m.groups()) + ">", text)


def closure(font, names):
    names, todo = set(names), list(names)
    while todo:
        for c in font[todo.pop()].components:
            if c.baseGlyph not in names:
                names.add(c.baseGlyph)
                todo.append(c.baseGlyph)
    return names


def contextual_kerning(sfd, names):
    """Vazirmatn's kerning between letters and brackets, written out as feature code."""
    text, rules = sfd.read_text(), []
    blocks = re.findall(r"^ChainPos2: coverage.*?^EndFPST", text, re.M | re.S)
    order = lambda b: int(re.search(r'subtable (\d+)"', b)[1])     # the first match wins
    for block in sorted(blocks, key=order):
        line = lambda key: [[n for n in m.split() if n in names] for m in
                            re.findall(rf"^\s+{key}: \d+ (.+)$", block, re.M)]
        cov, back, fwd = line("Coverage"), line("BCoverage"), line("FCoverage")
        look = re.findall(r'SeqLookup: (\d+) "([^"]+)"', block)
        if not cov or not all(cov + back + fwd) or not look:
            continue
        cls = lambda c: "[" + " ".join(c) + "]"
        use = {int(i): re.sub(r"[^A-Za-z0-9]", "", n) for i, n in look}
        rules.append("  pos " + " ".join(
            [cls(b) for b in reversed(back)]
            + [cls(c) + "'" + (f" lookup {use[i]}" if i in use else "") for i, c in enumerate(cov)]
            + [cls(c) for c in fwd]) + ";")
    return rules


def is_mark(g):
    u = g.unicodes[0] if g.unicodes else 0
    return (0x591 <= u <= 0x5C7 and u not in (0x5BE, 0x5C0, 0x5C3, 0x5C6)) or 0x610 <= u <= 0x61A \
        or 0x64B <= u <= 0x65F or u == 0x670 or 0x6D6 <= u <= 0x6ED or g.name in PARTS


PARTS = {"arabic_dot", "arabic_2dots", "arabic_3dots", "arabic_dot_r", "arabic_2dots_r",
         "arabic_3dots_r", "arabic_3dots_a", "arabic_3dots_a_r", "extender"}


def plan(font, names, joins):
    """Same stroke-end rules, leaving joining edges and marks alone."""
    jobs = {}
    for n in sorted(names):
        g = font[n]
        if not len(g.contours) or is_mark(g) or n == "uni25CC":
            continue
        flip = sum(language.signed_area(c) for c in g) < 0
        ends = []
        for ci, c in enumerate(g):
            for k, inner, kind in language.find_ends(c, 86, flip):
                if joins:
                    q = language.Outline(c).coords(k)
                    x = (q[0][0] + q[-1][0]) / 2
                    upright = abs(q[0][0] - q[-1][0]) < 0.35 * abs(q[0][1] - q[-1][1])
                    if upright and (x < 40 or x > g.width - 40):
                        continue                        # joins the next letter
                ends.append((ci, k, inner, kind))
        if ends:
            jobs[n] = (ends, [])
    return jobs


def make(script, load, keep, fea, joins):
    family = f"Kite Sans {script}"
    file = family.replace(" ", "")
    out = OUT / file
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    fonts = {}
    for m, _ in MASTERS:
        donor = load(m)
        k = UPM / donor.info.unitsPerEm
        scale(donor, k)
        own = closure(donor, [g.name for g in donor if keep(g)])
        kite = ufoLib2.Font.open(KITE / f"KiteSans-{m}.ufo", lazy=False)
        shared = closure(kite, [g.name for g in kite if any(u in SHARED for u in g.unicodes)]
                         + [".notdef"])
        u = ufoLib2.Font()
        for a in ("unitsPerEm", "ascender", "descender", "xHeight", "capHeight", "styleName",
                  "openTypeHheaAscender", "openTypeHheaDescender", "openTypeHheaLineGap",
                  "openTypeOS2TypoAscender", "openTypeOS2TypoDescender",
                  "openTypeOS2TypoLineGap", "openTypeOS2WinAscent", "openTypeOS2WinDescent",
                  "openTypeOS2VendorID", "openTypeNameLicense", "openTypeNameLicenseURL",
                  "postscriptUnderlinePosition", "postscriptUnderlineThickness"):
            setattr(u.info, a, getattr(kite.info, a))
        u.info.openTypeOS2Selection = [7]
        u.info.familyName, u.info.styleName = family, m
        base = {"Hebrew": "Heebo", "Arabic": "Vazirmatn"}[script]
        u.info.copyright = (f"{donor.info.copyright or base} | {kite.info.copyright}")
        u.info.openTypeNameDescription = (
            f"{family} is a modified version of {base}, with Latin from Kite Sans, itself a "
            "modified version of Geist.")
        u.info.versionMajor, u.info.versionMinor = 0, 10
        lat = {n: n for n in shared}
        for n in sorted(shared):
            g = copy.deepcopy(kite[n])
            g.anchors = []
            u.addGlyph(g)
        have = {c for g in u for c in g.unicodes}
        for n in sorted(own - set(lat)):
            g = copy.deepcopy(donor[n])
            g.unicodes = [c for c in g.unicodes if c not in have]
            u.addGlyph(g)
        fonts[m] = (u, donor, own - set(lat), kite)
    jobs = plan(fonts["Regular"][0], fonts["Regular"][2], joins)
    for u, *_ in fonts.values():        # same parts in the same order in every weight
        for g in u:
            want = [c.baseGlyph for c in fonts["Regular"][0][g.name].components]
            if [c.baseGlyph for c in g.components] != want:
                pool = list(g.components)
                g.components[:] = [pool.pop(next(i for i, c in enumerate(pool) if c.baseGlyph == w))
                                   for w in want]
    ds = DesignSpaceDocument()
    ds.addAxis(AxisDescriptor(tag="wght", name="Weight", minimum=100, default=400, maximum=900))
    for m, w in MASTERS:
        u, donor, own, kite = fonts[m]
        for n, job in jobs.items():
            language.apply(u[n], job)
        for g in u:
            for c in g:
                for p in c:
                    p.x, p.y = round(p.x), round(p.y)
        names = set(u.keys())
        for key, members in kite.groups.items():
            hit = [n for n in members if n in names]
            if hit and key.startswith("public.kern"):
                u.groups[key] = hit
        for (a, b), v in kite.kerning.items():
            if all(x in names or x in u.groups for x in (a, b)):
                u.kerning[(a, b)] = v
        u.features.text = fea(donor, names, UPM / 2048, m)
        path = out / f"{file}-{m}.ufo"
        u.save(path, overwrite=True)
        ds.addSource(SourceDescriptor(path=str(path), name=path.stem, familyName=family, styleName=m,
                                      location={"Weight": w}, copyInfo=m == "Regular"))
    from fontTools.designspaceLib import InstanceDescriptor
    for style, w in (("Thin", 100), ("ExtraLight", 200), ("Light", 300), ("Regular", 400),
                     ("Medium", 500), ("SemiBold", 600), ("Bold", 700), ("ExtraBold", 800),
                     ("Black", 900)):
        ds.addInstance(InstanceDescriptor(familyName=family, styleName=style, location={"Weight": w}))
    ds.write(out / f"{file}.designspace")
    print(family, len(fonts["Regular"][0]), "characters,", len(jobs), "with Kite stroke ends")


def hebrew_fea(donor, names, k, m):
    return ("languagesystem DFLT dflt;\nlanguagesystem latn dflt;\nlanguagesystem hebr dflt;\n"
            "feature hlig {\n  script hebr;\n  sub alef-hb lamed-hb by aleflamed-hb;\n} hlig;\n")


def arabic_fea(donor, names, k, m):
    text = scale_fea(donor.features.text, k)
    kite = ufoLib2.Font.open(KITE / "KiteSans-Regular.ufo")
    by_code = {u: g.name for g in kite for u in g.unicodes}
    for g in donor:                     # punctuation goes by Kite's names
        new = next((by_code[u] for u in g.unicodes if u in SHARED and u in by_code), None)
        if new and new != g.name:
            text = re.sub(rf"(?<![\w.]){re.escape(g.name)}(?![\w.])", new, text)
    rules = contextual_kerning(SFD / f"Vazirmatn-{m}.sfd", names)
    text += "\nlookup ArabicContextKern {\n  lookupflag RightToLeft IgnoreMarks;\n" + "\n  subtable;\n".join(rules)
    text += "\n} ArabicContextKern;\nfeature kern {\n  script arab;\n  lookup ArabicContextKern;\n"
    for lang in ("FAR ", "KUR ", "URD "):
        text += f"  language {lang.strip()} exclude_dflt;\n  lookup ArabicContextKern;\n"
    text += "} kern;\nfeature kern {\n  # Automatic Code\n} kern;\n"        # Latin kerning goes here
    return text


def hebrew(g):
    return g.name.endswith("-hb") or "-hb." in g.name


def arabic(g):
    if any(u in SHARED for u in g.unicodes):
        return False
    return g.name not in (".notdef", ".null", "nonmarkingreturn")


if __name__ == "__main__":
    make("Hebrew", lambda m: ufoLib2.Font.open(HEEBO / f"Heebo-{m}.ufo", lazy=False), hebrew,
         hebrew_fea, joins=False)
    make("Arabic", lambda m: ufoLib2.Font.open(VAZIR / f"Vazirmatn-{m}.ufo", lazy=False), arabic,
         arabic_fea, joins=True)
