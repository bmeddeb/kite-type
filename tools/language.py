"""Kite's design language, applied to every character that has a stroke end.

draw.py holds the 15 characters that set the style. This module finds stroke
ends by geometry and treats them the same way in all the others:

  curved end   trimmed back, with an angled cut that opens into the letter
  hook end     a curve that finishes straight (f, j, r): the inner side is cut
  bar end      a one-sided horizontal bar (E, L, z, 5): cut like the 7

Ends of stems and diagonals stay flat, and so do two-sided bars (T, serifs) and
middle bars. Decisions are made once, on the Regular, and applied to the same
points in every weight so the fonts keep interpolating.
"""
import copy
import math

import draw

CUT = 0.28


def turn(a, b):
    """Signed angle from direction a to direction b, in degrees."""
    return math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1]))


def sub(p, q):
    return (p[0] - q[0], p[1] - q[1])


def length(v):
    return math.hypot(*v)


class Outline:
    """Segments of one closed contour, with fill always on the left."""

    def __init__(self, contour, flip=False):
        self.pts = list(contour)
        on = [i for i, p in enumerate(self.pts) if p.type]
        self.on = on
        self.n = len(on)
        self.segs = []
        N = len(self.pts)
        for k, i in enumerate(on):
            j = on[(k + 1) % self.n]
            off = []
            x = (i + 1) % N
            while x != j:
                off.append(x)
                x = (x + 1) % N
            self.segs.append((i, off, j))
        self.sign = -1 if flip else 1

    def xy(self, i):
        return (self.pts[i].x, self.pts[i].y)

    def curve(self, k):
        return bool(self.segs[k % self.n][1])

    def coords(self, k):
        i, off, j = self.segs[k % self.n]
        return [self.xy(i), *(self.xy(o) for o in off), self.xy(j)]

    def start_dir(self, k):
        c = self.coords(k)
        for q in c[1:]:
            if length(sub(q, c[0])) > 0.5:
                return sub(q, c[0])
        return (0, 0)

    def end_dir(self, k):
        c = self.coords(k)
        for q in reversed(c[:-1]):
            if length(sub(c[-1], q)) > 0.5:
                return sub(c[-1], q)
        return (0, 0)

    def chord(self, k):
        c = self.coords(k)
        return length(sub(c[-1], c[0]))

    def corner(self, k):
        """Turn at the end of segment k, positive when convex."""
        return self.sign * turn(self.end_dir(k), self.start_dir(k + 1))

    def bend(self, k):
        """Turn inside segment k, positive when convex."""
        if not self.curve(k):
            return 0.0
        c = self.coords(k)
        dirs = [sub(b, a) for a, b in zip(c, c[1:]) if length(sub(b, a)) > 0.5]
        return self.sign * sum(turn(a, b) for a, b in zip(dirs, dirs[1:]))

    def is_cap(self, k, lo, hi):
        if self.curve(k) or not lo <= self.chord(k) <= hi:
            return False
        a, b = self.corner(k - 1), self.corner(k)
        return 50 < a < 130 and 50 < b < 130 and 150 < a + b < 210

    def far(self, k, step, lo, hi):
        """What the side of a stroke does away from its end: (sign, how, segment)."""
        s = k + step
        for _ in range(self.n - 2):
            b = self.bend(s)
            if abs(b) > 8:
                return (1 if b > 0 else -1, "curve", s)
            c = self.corner(s) if step > 0 else self.corner(s - 1)
            if abs(c) > 120:                            # Geist's overlap knots at inner corners
                return (-1, "corner", s + step)
            if abs(c) > 12:
                return (1 if c > 0 else -1, "corner", s + step)
            s += step
        return (0, "none", s)


def find_ends(contour, stem, flip=False):
    """List of (cap segment, inner side, kind) for one contour."""
    o = Outline(contour, flip)
    if o.n < 4:
        return []
    lo, hi = 0.42 * stem, 1.75 * stem
    out = []
    for k in range(o.n):
        if not o.is_cap(k, lo, hi):
            continue
        before, after = o.far(k, -1, lo, hi), o.far(k, 1, lo, hi)
        if before[0] * after[0] != -1:
            continue                                    # middle bar, dash or taper
        inner, outer = (-1, after) if before[0] < 0 else (1, before)
        inn = before if inner < 0 else after
        c = o.coords(k)
        dx, dy = sub(c[-1], c[0])
        flat = abs(dy) < 0.12 * abs(dx)                 # a horizontal end
        near = [o.curve(k - 1), o.curve(k + 1)]
        if any(near) or "curve" in (inn[1], outer[1]):
            if flat and not any(near):
                continue                                # stem of h, n, u and so on
            if flat and not all(near) and min(o.chord(k - 1), o.chord(k + 1)) > 1.5 * stem:
                continue
            kind = "curved" if all(near) else "hook"
        else:
            if abs(dx) > 0.45 * abs(dy):
                continue                                # stems and diagonals stay flat
            if o.is_cap(outer[2], lo, hi):
                continue                                # two-sided bar
            kind = "bar"
        out.append((k, inner, kind))
    return out


def arc_split(q, dist, from_end):
    """Shorten a cubic by an arc length at one end."""
    def at(p, t):
        s = 1 - t
        return tuple(s**3 * p[0][i] + 3 * s * s * t * p[1][i] + 3 * s * t * t * p[2][i]
                     + t**3 * p[3][i] for i in (0, 1))
    N = 200
    P = [at(q, i / N) for i in range(N + 1)]
    seg = [length(sub(b, a)) for a, b in zip(P, P[1:])]
    dist = min(dist, 0.6 * sum(seg))
    run, t = 0.0, 0.0
    order = range(N - 1, -1, -1) if from_end else range(N)
    for i in order:
        if run + seg[i] >= dist:
            f = (dist - run) / seg[i] if seg[i] else 0
            t = (i + 1 - f) / N if from_end else (i + f) / N
            break
        run += seg[i]
    lerp = lambda a, b: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    a, b, c = lerp(q[0], q[1]), lerp(q[1], q[2]), lerp(q[2], q[3])
    d, e = lerp(a, b), lerp(b, c)
    f = lerp(d, e)
    return [q[0], a, d, f] if from_end else [f, e, c, q[3]]


def retreat(o, k, side, dist):
    """Pull one corner of the end at segment k back along its side of the stroke."""
    if dist <= 0:
        return
    s = (k + side) % o.n
    i, off, j = o.segs[s]
    if len(off) == 2:
        ids = [i, *off, j]
        for n, (x, y) in zip(ids, arc_split([o.xy(n) for n in ids], dist, from_end=side < 0)):
            o.pts[n].x, o.pts[n].y = x, y
        return
    end, other = (j, i) if side < 0 else (i, j)
    v = sub(o.xy(other), o.xy(end))
    L = length(v)
    if L < 1e-6:
        return
    f = min(dist, max(L - 1.5, 0)) / L
    o.pts[end].x += v[0] * f
    o.pts[end].y += v[1] * f


def rise(w):
    return min(CUT * w, 20 if w > 150 else 36)


def cut_end(contour, k, inner, kind, open_up=1.0):
    o = Outline(contour)
    w = o.chord(k)
    if kind == "curved":
        back = 0.14 * w * open_up
        retreat(o, k, -inner, back)
        retreat(o, k, inner, back + rise(w))
    elif kind == "hook":
        retreat(o, k, inner, rise(w))
    else:
        retreat(o, k, inner, 0.7 * rise(w))


# ---- which characters --------------------------------------------------
DRAWN = set("a g l t y G K Q R I zero one four seven ampersand".split())

# Tiling, pointing and pictorial characters must keep exact geometry; accents
# and brackets stay quiet; the CJK and kana follow their own stroke logic.
SKIP_PARTS = ("box", "Block", "shade", "Arrow", "Triangle", "Circle", "circle", "Face", "hira",
              ".liga", "comb", "bracket", "brace", "comma", "quote", "wave", "asciitilde",
              "descender", "Control", "paren", "return", "apostrophe", "delete", "clear")
SKIP = set("Tse-cy Shcha-cy tse-cy shcha-cy Thorn thorn logicalnot copyright registered published "
           "upTipLeftArrow blank apple Omega".split())


def eligible(name):
    if name in DRAWN or name in SKIP or name.startswith("uni"):
        return False
    if name in ("two.blackCircled", "three.blackCircled", "five.blackCircled",
                "six.blackCircled", "nine.blackCircled"):
        return True
    return not any(p in name for p in SKIP_PARTS)


def inside(pt, poly):
    x, y = pt
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def loose_bars(glyph):
    """One-sided bars drawn as separate rectangles that overlap a stem."""
    cs = [[(p.x, p.y) for p in c] for c in glyph]
    top = max((y for c in cs for _, y in c), default=0)
    out = []
    for ci, c in enumerate(glyph):
        p = cs[ci]
        if len(p) != 4 or not all(q.type for q in c):
            continue
        ys, xs = sorted(y for _, y in p), sorted(x for x, _ in p)
        h, w = ys[3] - ys[0], xs[3] - xs[0]
        if ys[1] - ys[0] > 2 or ys[3] - ys[2] > 2 or w < 1.6 * h:
            continue
        cy = (ys[0] + ys[3]) / 2
        covered = [any(inside((x, cy), q) for j, q in enumerate(cs) if j != ci)
                   for x in (xs[0] + 2, xs[3] - 2)]
        if covered[0] == covered[1]:
            continue
        side = 1 if covered[0] else -1                 # which way the free end points
        if abs(ys[3] - top) < 2:
            low = True                                  # top bar: shorten its underside
        elif abs(ys[0]) < 2:
            low = False                                 # baseline bar: shorten its top
        else:
            continue                                    # middle bar
        end = sorted(range(4), key=lambda i: side * p[i][0])[2:]
        out.append((ci, min(end, key=lambda i: p[i][1] if low else -p[i][1]), -side, h))
    return out


def plan(font, stem):
    """Decide every cut once, on the Regular."""
    jobs = {}
    for g in font:
        if not len(g.contours) or not eligible(g.name):
            continue
        disc = g.name.endswith(".blackCircled")     # white figures run the other way round
        size = 0.62 * stem if disc else stem
        ends = [(ci, *e) for ci, c in enumerate(g)
                for e in find_ends(c, size, flip=disc and signed_area(c) < 0)]
        bars = [b[:3] for b in loose_bars(g)]
        if ends or bars:
            jobs[g.name] = (ends, bars)
    return jobs


def apply(glyph, job):
    ends, bars = job
    for ci, k, inner, kind in ends:
        cut_end(glyph.contours[ci], k, inner, kind)
    for ci, i, way in bars:
        pts = list(glyph.contours[ci])
        ys = [p.y for p in pts]
        pts[i].x += way * 0.7 * rise(max(ys) - min(ys))


# ---- characters that follow one of the 15 directly ---------------------
def signed_area(c):
    p = [(q.x, q.y) for q in c]
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2


def like_figure(glyph, contours, fn, f, height=710):
    """Run a full-size drawing rule on a small figure, by scaling it up and back."""
    cs = [glyph.contours[i] for i in contours]
    x0, x1, y0, y1 = draw.box(*cs)
    k = height / (y1 - y0)
    tmp = copy.deepcopy(glyph)
    tmp.components.clear()
    tmp.contours[:] = copy.deepcopy(cs)
    white = signed_area(max(tmp.contours, key=lambda c: abs(signed_area(c)))) < 0
    if white:                       # figures cut out of a disc run the other way round
        for c in tmp.contours:
            c.points[:] = reverse(list(c))
    for c in tmp.contours:
        for p in c:
            p.x, p.y = (p.x - x0) * k, (p.y - y0) * k
    fn(tmp, f)
    for c in tmp.contours:
        for p in c:
            p.x, p.y = p.x / k + x0, p.y / k + y0
        if white:
            c.points[:] = reverse(list(c))
    for i, c in zip(contours, tmp.contours):
        glyph.contours[i] = c


def reverse(points):
    """Reverse a closed contour, keeping its first point first."""
    n = len(points)
    out = [copy.copy(points[(-i) % n]) for i in range(n)]
    types = [p.type for p in points]
    for i, p in enumerate(out):
        j = (-i) % n                # index in the original order
        if types[j]:
            p.type = "curve" if types[(j + 1) % n] is None else "line"
    return out


def small_zero(glyph):
    """Free the slash of a small zero from its ring."""
    ring, inner = glyph.contours[0], glyph.contours[1]
    ox0, *_ = draw.box(ring)
    x0, x1, y0, y1 = draw.box(inner)
    glyph.contours[2] = draw.slash(x0, x1, y0, y1, 0.78 * (x0 - ox0), most=0.34)
    if signed_area(glyph.contours[2]) * signed_area(ring) < 0:
        glyph.contours[2].points[:] = reverse(list(glyph.contours[2]))


def disc_zero(glyph, donor):
    """Cut the slashed zero of the small figures into a disc."""
    a, b = draw.box(*glyph.contours), draw.box(*donor.contours)
    k = (a[3] - a[2]) / (b[3] - b[2])
    cx, dx = (a[0] + a[1]) / 2, (b[0] + b[1]) / 2
    new = copy.deepcopy(list(donor.contours))
    for c in new:
        for p in c:
            p.x, p.y = (p.x - dx) * k + cx, (p.y - b[2]) * k + a[2]
        c.points[:] = reverse(list(c))
    glyph.contours[:] = new


def k_small(glyph):
    """k follows K: both diagonals meet at the stem and leave clean notches."""
    on = [p for c in glyph for p in c]
    if len(on) == 12 and len(glyph.contours) == 1:
        P = on
        x0, x1, top = P[0].x, P[1].x, P[10].y
        a0, a1, b0, b1, arm = P[8].x, P[7].x, P[4].x, P[5].x, P[7].y
        rest = []
    elif sorted(len(c) for c in glyph) == [4, 4, 4]:    # italic: stem, arm and leg apart
        cs = [sorted(((p.x, p.y) for p in c), key=lambda q: (q[1], q[0])) for c in glyph]
        stem = max(cs, key=lambda c: c[3][1] - c[0][1])
        leg, arm_ = sorted((c for c in cs if c is not stem), key=lambda c: c[0][1])
        x0, x1, top = stem[0][0], stem[1][0], stem[3][1]
        b0, b1 = leg[0][0], leg[1][0]
        a0, a1, arm = arm_[2][0], arm_[3][0], arm_[3][1]
        rest = []
    else:
        return False
    mid = 0.5 * arm
    tip = (x1 - 0.32 * (x1 - x0), mid)
    ka, kb = (a0 - tip[0]) / (arm - mid), (b0 - tip[0]) / mid
    crotch = draw.meet((a1, arm), (a1 - ka * arm, 0), (b1, 0), (b1 - kb * arm, arm))
    draw.reset(glyph, draw.poly((x0, 0), (x1, 0), (x1, top), (x0, top)),
               draw.poly((b0, 0), (b1, 0), crotch, (a1, arm), (a0, arm), tip), *rest)
    return True


def follow(font, f, it):
    """Bring copies and close relatives of the 15 into line. Returns what changed."""
    done = []
    n_of = lambda n: [len(c) for c in font[n]] if n in font else None
    if "k" in font and k_small(font["k"]):
        done.append("k")
    for name, fn in (("one", draw.one), ("four", draw.four), ("seven", draw.seven)):
        for suffix in ("superior", ".blackCircled"):
            n = name + suffix
            want = {"one": [10], "four": [11, 3], "seven": [11]}[name]
            if n_of(n) == want:
                like_figure(font[n], range(len(want)), fn, "Sans" if name == "one" else f)
                done.append(n)
    if n_of("zerosuperior") == [12, 12, 4]:
        small_zero(font["zerosuperior"])
        done.append("zerosuperior")
        if n_of("zero.blackCircled"):
            disc_zero(font["zero.blackCircled"], font["zerosuperior"])
            done.append("zero.blackCircled")
    n = "U-cy"
    if n_of(n) == [12, 5]:          # straight, like y
        P = draw.pts(font[n])
        q = lambda i: (P[i].x, P[i].y)
        arm = [(p.x, p.y) for p in font[n].contours[1]]
        on = [(p.x, p.y) for p in font[n].contours[0] if p.type]
        tr, tl = on[3], on[4]                       # top of the long stroke
        k = (tr[0] - on[2][0]) / (tr[1] - on[2][1])
        right, left = tr[0] - k * tr[1], tl[0] - k * tl[1]
        (jx, jy), (ax, ay), (bx, by) = arm[2], arm[3], arm[4]
        crotch = draw.meet((ax, ay), (jx, jy), tl, (left, 0))
        joint = draw.meet((bx, by), arm[0], tl, (left, 0))
        draw.reset(font[n], draw.poly((left, 0), (right, 0), tr, tl, crotch, (ax, ay), (bx, by),
                                      joint))
        done.append(n)
    # Geist Mono has these two fractions the wrong way round
    a, b = "threeeighths", "fiveeighths"
    if f == "Mono" and a in font and b in font:
        A, B = font[a], font[b]
        A.contours[:], B.contours[:] = list(B.contours), list(A.contours)
        A.components[:], B.components[:] = list(B.components), list(A.components)
        A.width, B.width = B.width, A.width
    return done
