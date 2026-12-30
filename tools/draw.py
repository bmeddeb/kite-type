"""Kite signature characters, drawn as rules over Geist's masters.

Every function edits one character in one weight master. All masters get the
same point structure, so the fonts keep interpolating across weights.
Design rule: an angled "kite cut" opens towards the counter.

Italics go through the same functions. make_sources.py straightens the italic
outlines first and slants them back afterwards, so each rule is written once.
Where Geist's italic has its own structure, `it=True` selects its point numbers.
"""
import copy

from fontTools.pens.boundsPen import BoundsPen
from ufoLib2.objects import Contour, Point

CUT = 0.28  # slope of the kite cut, about 16 degrees
MAX_RISE = 36  # stops the cut turning into a beak in heavy weights


def rise_of(w, heavy=MAX_RISE):
    """Height of a cut across a stroke w wide; `heavy` caps it in Black."""
    return min(CUT * w, heavy if w > 150 else MAX_RISE)


def pts(g):
    return [p for c in g for p in c]


def box(*contours):
    """Exact bounds as x0, x1, y0, y1."""
    pen = BoundsPen(None)
    for c in contours:
        c.draw(pen)
    x0, y0, x1, y1 = pen.bounds
    return x0, x1, y0, y1


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def split(p0, p1, p2, p3, t):
    a, b, c = lerp(p0, p1, t), lerp(p1, p2, t), lerp(p2, p3, t)
    d, e = lerp(a, b, t), lerp(b, c, t)
    f = lerp(d, e, t)
    return (p0, a, d, f), (f, e, c, p3)


def trim(P, idx, y, keep):
    """Trim the curve P[idx[0]]..P[idx[3]] at height y, keeping its 'head' or 'tail'."""
    q = [(P[i].x, P[i].y) for i in idx]
    best = min((k / 2000 for k in range(1, 2000)),
               key=lambda t: abs(split(*q, t)[0][3][1] - y))
    new = split(*q, best)[0 if keep == "head" else 1]
    for i, (x, yy) in zip(idx, new):
        P[i].x, P[i].y = round(x), round(yy)


def poly(*xy):
    return Contour([Point(round(x), round(y), "line") for x, y in xy])


def path(*segs):
    """Closed contour. (x, y) is a line to; six numbers are a curve to."""
    out = []
    for s in segs:
        if len(s) == 2:
            out.append(Point(round(s[0]), round(s[1]), "line"))
        else:
            out += [Point(round(s[0]), round(s[1])), Point(round(s[2]), round(s[3])),
                    Point(round(s[4]), round(s[5]), "curve")]
    return Contour(out)


def meet(a, b, c, d):
    """Intersection of line ab with line cd."""
    r, s = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
    t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / (r[0] * s[1] - r[1] * s[0])
    return (a[0] + t * r[0], a[1] + t * r[1])


def reset(g, *contours):
    g.clearContours()
    for c in contours:
        g.contours.append(c)


def tail_cut(P, low, high, floor):
    h = P[high].y - P[low].y
    P[low].x += round(CUT * h * 0.4)
    P[high].x = max(floor, P[high].x - round(CUT * h * 0.6))


# ---- lowercase ---------------------------------------------------------
def a(g, f, it=False):
    P = pts(g)
    if it and f == "Mono":          # single-storey a: only the tail has a free end
        tail_cut(P, 11, 12, P[13].x + 8)
        return
    n = 13 if it else 0             # the sans italic a starts at another point
    w = P[23 + n].x - P[22 + n].x
    y = P[22 + n].y + 12 + 0.12 * w
    trim(P, (19 + n, 20 + n, 21 + n, 22 + n), y, "head")
    trim(P, (23 + n, 24 + n, 25 + n, 26 + n), y + rise_of(w), "tail")
    if it:
        tail_cut(P, 21, 22, P[23].x + 1)
    else:
        tail_cut(P, 10, 11, P[12].x + 1)


def move_edge(g, p, dy):
    """Move the flat edge that point p sits on, handles included."""
    for c in g:
        if any(q is p for q in c):
            y0 = p.y
            for q in c:
                if abs(q.y - y0) < 1.5:
                    q.y += dy


def g_(g, f, it=False):
    P = pts(g)
    if it and f == "Mono":          # two-part g: cut the ear and the lower stroke
        if P[30].y - P[29].y > 110:         # heavy: open the gap under the bowl
            move_edge(g, P[31], -24)
            move_edge(g, P[0], 10)
        P[25].x -= round(CUT * (P[26].y - P[25].y))
        tail_cut(P, 29, 30, P[31].x + 8)
        return
    if P[4].x - P[5].x > 150:       # heavy: open the gap between bowl and hook
        move_edge(g, P[22], -24)
        move_edge(g, P[15], 10)
    w = P[25].x - P[26].x
    y = P[26].y - 12
    inner = max(y - rise_of(w), P[22].y + 0.25 * (P[25].y - P[22].y))
    trim(P, (26, 27, 28, 0), y, "tail")
    trim(P, (22, 23, 24, 25), inner, "head")


def l(g, f, it=False):
    P = pts(g)
    if it and f == "Mono":          # already has a tail
        tail_cut(P, 1, 2, P[3].x + 8)
        P[12].x += round(CUT * (P[11].y - P[12].y))
        return
    if f == "Mono":                 # stem with a tail, plus a flag at the top
        tail_cut(P, 1, 2, P[3].x + 8)
        flag = sorted((p for p in g.contours[1] if p.type), key=lambda p: (p.x, p.y))
        flag[0].x += round(CUT * (flag[1].y - flag[0].y))
        return
    grow = 22
    P[1].x += grow
    P[2].x += grow
    tail_cut(P, 1, 2, P[3].x + 8)
    g.width += grow - 6


def t(g, f, it=False):
    P = pts(g)
    R, L = (10, 11) if it else (7, 8)
    rise = rise_of(P[R].x - P[L].x, heavy=16)
    P[R].y = round(P[R].y + rise * 0.6)
    P[L].y = round(P[R].y - rise)
    tail_cut(P, 1, 2, P[3].x + 6)


def y(g, f, it=False):
    P = pts(g)
    q = lambda i: (P[i].x, P[i].y)
    A, B, C = 8, 9, 10              # left arm: inner top, outer top, outer foot
    crotch = q(7)
    if it and f == "Mono":
        A, B, C = 9, 10, 11
        crotch = meet(q(6), q(7), q(9), q(8))
    foot = -150
    k = (P[5].x - P[4].x) / (P[5].y - P[4].y)
    right = P[5].x - k * (P[5].y - foot)
    left = P[6].x - k * (P[6].y - foot)
    joint = meet(q(B), q(C), q(6), (left, foot))
    reset(g, poly((left, foot), (right, foot), q(5), q(6), crotch, q(A), q(B), joint))


# ---- capitals ----------------------------------------------------------
def G(g, f):
    P = pts(g)
    w = P[23].x - P[22].x
    yy = P[23].y + 14
    trim(P, (23, 24, 25, 26), yy, "tail")
    trim(P, (19, 20, 21, 22), yy + rise_of(w, heavy=16), "head")
    q = lambda i: (P[i].x, P[i].y)
    R, r = P[7].x, P[10].x
    cx, by = q(0)
    ix, iy = q(13)
    ob, ib = 232, 236
    reach = 36                      # a longer bar keeps G away from C
    P[8].x -= reach
    P[9].x -= reach
    k = 0.58
    first = path(
        (R - 0, ob), q(7), q(8), q(9), (r, P[10].y), (r, min(ib, P[10].y - 8)),
        (r, ib - k * (ib - iy) if ib < P[10].y else P[10].y - 40,
         ix + k * (r - ix), iy, ix, iy),
        (P[14].x, P[14].y, P[15].x, P[15].y, *q(16)),
        (P[17].x, P[17].y, P[18].x, P[18].y, *q(19)),
        (P[20].x, P[20].y, P[21].x, P[21].y, *q(22)), q(23),
        (P[24].x, P[24].y, P[25].x, P[25].y, *q(26)),
        (P[27].x, P[27].y, P[28].x, P[28].y, *q(29)),
        (P[30].x, P[30].y, P[31].x, P[31].y, cx, by),
    )
    # close with the outer bowl curve back to the start point
    first.points[0].type = "curve"
    first.points += [Point(round(cx + k * (R - cx)), by), Point(R, round(ob - k * (ob - by)))]
    reset(g, first)


def K(g, f):
    P = pts(g)
    if f == "Mono":
        x0, x1 = P[4].x, P[5].x
        a0, a1, b0, b1 = P[2].x, P[1].x, P[8].x, P[9].x
    else:
        x0, x1 = P[0].x, P[1].x
        a0, a1, b0, b1 = P[8].x, P[7].x, P[4].x, P[5].x
    top, mid = 710, 362
    tip = (x1 - 0.32 * (x1 - x0), mid)
    ka = (a0 - tip[0]) / (top - mid)
    kb = (b0 - tip[0]) / mid
    crotch = meet((a1, top), (a1 - ka * top, 0), (b1, 0), (b1 - kb * top, top))
    reset(g, poly((x0, 0), (x1, 0), (x1, top), (x0, top)),
          poly((b0, 0), (b1, 0), crotch, (a1, top), (a0, top), tip))


def Q(g, f, O, it=False):
    P = pts(g)
    if f == "Mono":
        ring = [g.contours[1], g.contours[2]]
        w = P[1].x - P[0].x
        right, run = box(*ring)[1] + 6, 0.62
        top, foot = 226, -120
    else:
        ring = [copy.deepcopy(c) for c in O.contours]
        w = P[1].x - P[0].x
        g.width = O.width
        g.components.clear()
        right, run = box(*ring)[1] - 4, 0.78
        top, foot = 214, -120
    # flat foot; the end inside the ring is cut square to the stroke
    d = run * (top - foot)
    n = (1 + run * run) ** 0.5
    half = w / n / 2
    cx = right - w / 2 - d
    ex, ey = half / n, half * run / n
    reset(g, poly((right - w, foot), (right, foot), (cx + ex, top + ey), (cx - ex, top - ey)),
          *ring)


def R(g, f, it=False, slant=0.0):
    P = pts(g)
    q = lambda i: (P[i].x, P[i].y)
    n, foot = (6, 3) if it else (0, 0)
    base = P[2].y
    ex, ey = q(16 + n)
    sx, sy = q(19 + n)
    h1, h2 = P[17 + n], P[18 + n]  # handles of the upper right curve
    fl = (ey - base) / (sy - ey)
    counter = g.contours[1]
    body = path(
        q(0), q(1), q(2), (sx, base),
        (h2.x, base, ex + slant * (h1.y - ey) * fl, ey - (h1.y - ey) * fl, ex, ey),
        (h1.x, h1.y, h2.x, h2.y, sx, sy), q(20 + n))
    bar = P[21 + n].y - base
    top = base + 0.5 * bar
    stem = P[1].x - P[0].x
    b1 = P[8 + foot].x + 6
    b0 = b1 - (1.16 if stem < 120 else 1.08) * stem
    run = 0.60 if f == "Sans" else 0.50
    d = run * top
    reset(g, body, counter, poly((b0, 0), (b1, 0), (b1 - d, top), (b0 - d, top)))


def serif_I(x0, wide, stem, bar, top=710):
    x1 = x0 + wide
    s0, s1 = x0 + (wide - stem) / 2, x0 + (wide + stem) / 2
    return poly((x0, 0), (x1, 0), (x1, bar), (s1, bar), (s1, top - bar), (x1, top - bar),
                (x1, top), (x0, top), (x0, top - bar), (s0, top - bar), (s0, bar), (x0, bar))


def I(g, f):
    P = pts(g)
    if f == "Mono":
        stem, bar = P[4].x - P[9].x, P[2].y
        wide = (P[1].x - P[0].x) - 12
        reset(g, serif_I(300 - wide / 2, wide, stem, bar))
        return
    stem = P[1].x - P[0].x
    # thin / regular / black
    stem_key = min((32, 86, 196), key=lambda s: abs(s - stem))
    wide = {32: 190, 86: 238, 196: 336}[stem_key]
    bar = {32: 28, 86: 76, 196: 140}[stem_key]
    side = {32: 52, 86: 46, 196: 30}[stem_key]
    g.width = wide + 2 * side
    reset(g, serif_I(side, wide, stem, bar))


# ---- figures -----------------------------------------------------------
def slash(x_in0, x_in1, y_in0, y_in1, stroke, most=0.32, long=0.33):
    """A slash that floats clear of the ring, its ends cut to follow the ring."""
    iw, ih = x_in1 - x_in0, y_in1 - y_in0
    cx, cy = (x_in0 + x_in1) / 2, (y_in0 + y_in1) / 2
    w = min(stroke, most * iw)
    dx, dy = (0.20 if stroke < 0.4 * iw else 0.13) * iw, long * ih
    r = 0.35 * w * 0.5
    return poly((cx - dx - w / 2, cy - dy + r), (cx - dx + w / 2, cy - dy - r),
                (cx + dx + w / 2, cy + dy - r), (cx + dx - w / 2, cy + dy + r))


def ring_box(c):
    return box(c)


def narrow(g, d, fixed=False):
    """Narrow both contours of the zero by d per side without touching its stroke."""
    for c in g.contours:
        x0, x1, _, _ = ring_box(c)
        cx = (x0 + x1) / 2
        k = (x1 - x0 - 2 * d) / (x1 - x0)
        for p in c:
            p.x = round(cx + (p.x - cx) * k - (0 if fixed else d))
    if not fixed:
        g.width -= 2 * d


def widen(c, d):
    """Widen one contour by d per side, about its centre."""
    x0, x1, _, _ = box(c)
    cx, k = (x0 + x1) / 2, (x1 - x0 + 2 * d) / (x1 - x0)
    for p in c:
        p.x = round(cx + (p.x - cx) * k)


def flag_one(x0, x1, tipx, k, v, top=710):
    """k is the slope of the flag, v its vertical thickness."""
    sx = x0 + 0.20 * (x1 - x0)
    lo = top - k * (sx - tipx)
    return poly((x0, 0), (x1, 0), (x1, top), (sx, top), (tipx, lo), (tipx, lo - v),
                (x0, lo - v + k * (x0 - tipx)))


def one(g, f, contour=0, it=False):
    if it and f == "Mono":          # one merged outline: split it into stem and base
        P = pts(g)
        q = lambda i: (P[i].x, P[i].y)
        stem = poly((P[12].x, 0), (P[5].x, 0), q(5), q(6), q(10), q(11), q(12))
        reset(g, stem, poly(q(0), q(1), q(2), q(15)))
    c = g.contours[contour]
    on = [p for p in c if p.type]
    x0, x1, tip = on[0].x, on[1].x, min(p.x for p in on)
    stem = x1 - x0
    heavy = stem >= 120
    # a 45 degree flag keeps 1 away from both 7 and the serifed I
    new = flag_one(x0, x1, tip - (8 if f == "Mono" else 0), 1.0,
                   (1.0 if heavy else 1.28) * stem)
    g.contours[contour] = new


def four(g, f):
    P = pts(g)
    d = -18
    for i in (2, 3, 4, 5, 8, 9, 10, 11, 13):
        P[i].y += d
    P[11].x -= 7


def seven(g, f):
    P = pts(g)
    q = lambda i: (P[i].x, P[i].y)
    h = P[6].y - P[7].y
    reset(g, poly(q(0), q(1), q(4), q(5), q(6), (P[7].x + CUT * h * 0.7, P[7].y), q(8)))


def ampersand(g, f):
    P = pts(g)
    P[10].y = P[9].y                # flat top on the arm
    for a, b, c, d in ((6, 7, 8, 9), (10, 11, 12, 13)):     # and a straight stroke
        A, D = (P[a].x, P[a].y), (P[d].x, P[d].y)
        for i, t in ((b, 1 / 3), (c, 2 / 3)):
            P[i].x, P[i].y = (round(v) for v in lerp(A, D, t))
