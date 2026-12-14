"""Overlay check: letters that share a feature share it exactly.

Two letters of a group are laid on each other (stems on stems, bowls on
bowls) and the outlines are compared inside the region the two letters share.
The result for a pair is the largest distance, in font units, from a point on
one outline to the other outline, taken both ways. 0 means the two outlines
are the same curve there. Whole-unit rounding of the font coordinates can
leave up to 1 unit.

Groups:
  arch    the arch of h, m (both arches), n and r, and the cup of u turned
          upside down: one curve, one stem, one junction, one shoulder
  round   o, c and e: one outer and one inner curve; the bowls of a b d g
          p q: the outer curve of o (the counter of a bowl is wider toward
          its stem, so the six pairs "a on o" to "q on o" leave the counters
          out); the bowls of a d g q: one counter, and the bowls of b p: one
          counter; the lower terminal of c and of e: one place, one cut; the
          e in ae: the e itself, from the shared stem to its right end
  turn    the exit strokes of a d h i m n u (Primary, Primary Book) and the
          foot of t: one shape. The two-story a has the same exit stroke.
          Infant and Reader have no exit strokes, so they have no pair in
          this group.
          The tail of q is not in the group: q keeps its own, longer tail.
  stem    the x-height serif of i j m n p r u, the ascender serif of b d h k,
          the foot serif of h i k m n p r, the dot of i and j; in Infant and
          Reader the stem and foot serif of the two-story a on those of the
          single-story a
  figure  the bowl of 6 and the bowl of 9 turned upside down
  cap     O, Q, C and G: one round

Every family is checked in the same way. "a" and "g" in the pairs above are
the single-story forms: the default glyphs in Infant and Primary, the glyph
a.ss03 in Primary Book, and the glyphs a.ss03 and g.ss03 in Reader (the
forms table of build.SETS says which glyph holds which form). The two-story
a is the glyph a.ss01 in Infant and Primary and the default a in Primary
Book and Reader. The two-story g shares no part with another letter. Its
own rules (closed loop, open counters, full-weight link and ear) are in
tools/check_rules.py.
Pairs marked "by design" are not shared and do not count: l keeps larger
serifs than the other ascenders, the foot serif of r is longer on the right
than the foot serif of n, and 0 is narrower than O.

The shared region of c and of e on o runs to the end of each arm: it stops
1 unit before the cut that ends the arm (the cut itself is not part of o).

Limits. In the static fonts and in the variable fonts at wght 400 and 700
(the two masters) every pair must agree within TOL (1 unit). Between the
masters four pairs get a wider limit, because the match there is not exact:
the ends of c and e stop at a different angle in Regular and in Bold, and a
variable font moves each end point on a straight line between its two
places, not along the oval. The arm ends then leave the o by up to 4 units
(limit MID_ROUND for "c on o" and "e on o"), and the ends of C and G leave
the O by up to 1.5 units (limit MID_CAP for "C on O" and "G on O"). Every
other pair keeps TOL at every weight.

Usage:
  python tools/overlay_check.py [FONT.ttf | FONT_DIR ...]
Default: the static fonts in fonts/ttf and the variable fonts in
fonts/variable at wght 400, 500, 600 and 700. A variable font given as an
argument is checked at the same four weights. Exits with status 1 if any
shared region differs by more than its limit.
"""
import glob
import math
import os
import sys

import pathops
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "sources"))
import build as B  # noqa: E402

TOL = 1.0     # largest allowed difference in a shared region, font units
MID_ROUND = 4.5   # c on o, e on o between the masters (0 < t < 1): see the limits above
MID_CAP = 2.0     # C on O, G on O between the masters
VF_WEIGHTS = (400, 500, 600, 700)   # where a variable font is checked
EPS = 1e-6    # two edges one whole unit apart measure 1.0 give or take the arithmetic
STEP = 1.0    # distance between the points compared along an outline


# --------------------------------------------------------------------------
# Outlines
# --------------------------------------------------------------------------

def _flatten(path, step=STEP):
    """Closed polylines of a pathops.Path, a point about every step units."""
    out, cur, last = [], None, None

    def quad(p0, p1, p2):
        n = max(2, int(math.ceil((math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                                  + math.hypot(p2[0] - p1[0], p2[1] - p1[1])) / step)))
        for k in range(1, n + 1):
            t = k / n
            cur.append(((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0],
                        (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]))

    for verb, pts in path.segments:
        if verb == "moveTo":
            cur = [pts[0]]
            out.append(cur)
            last = pts[0]
        elif verb == "lineTo":
            n = max(1, int(math.ceil(math.hypot(pts[0][0] - last[0], pts[0][1] - last[1]) / step)))
            for k in range(1, n + 1):
                cur.append((last[0] + (pts[0][0] - last[0]) * k / n, last[1] + (pts[0][1] - last[1]) * k / n))
            last = pts[0]
        elif verb == "qCurveTo":
            offs, end = list(pts[:-1]), pts[-1]
            if end is None:      # a closed contour with no on-curve point
                end = ((offs[-1][0] + offs[0][0]) / 2, (offs[-1][1] + offs[0][1]) / 2)
                cur = [end]
                out.append(cur)
                last = end
            for i, o in enumerate(offs):
                nxt = end if i == len(offs) - 1 else ((o[0] + offs[i + 1][0]) / 2, (o[1] + offs[i + 1][1]) / 2)
                quad(last, o, nxt)
                last = nxt
        elif verb == "curveTo":
            a, b, c = pts
            n = max(2, int(math.ceil((math.hypot(a[0] - last[0], a[1] - last[1]) + math.hypot(b[0] - a[0], b[1] - a[1])
                                      + math.hypot(c[0] - b[0], c[1] - b[1])) / step)))
            for k in range(1, n + 1):
                t = k / n
                u = 1 - t
                cur.append((u ** 3 * last[0] + 3 * u * u * t * a[0] + 3 * u * t * t * b[0] + t ** 3 * c[0],
                            u ** 3 * last[1] + 3 * u * u * t * a[1] + 3 * u * t * t * b[1] + t ** 3 * c[1]))
            last = c
    return [c for c in out if len(c) > 2]


class Font:
    """One static font or one instance of a variable font."""

    def __init__(self, path, wght=None, label=None):
        f = TTFont(path)
        if "fvar" in f:
            f = instancer.instantiateVariableFont(f, {"wght": wght or 400})
        self.f = f
        self.gs = f.getGlyphSet()
        self.cmap = f.getBestCmap()
        base = os.path.basename(path)
        self.set_name = B.set_of(base)
        if wght is None:
            wght = f["OS/2"].usWeightClass
        self.t = (wght - 400) / 300.0
        self.P = B.params(self.set_name, self.t)
        self.label = label or (base if "[" not in base else "%s at wght %d" % (base, wght))
        self._cache = {}

    def polys(self, ch):
        """The outline of a character as closed polylines, overlaps merged."""
        if ch not in self._cache:
            name = self.cmap[ord(ch)] if len(ch) == 1 else ch
            p = pathops.Path()
            self.gs[name].draw(p.getPen(glyphSet=self.gs))
            p.simplify(fix_winding=True, keep_starting_points=False)
            self._cache[ch] = _flatten(p)
        return self._cache[ch]


def crossings(polys, y):
    """x of every place the outline crosses the height y, sorted."""
    y += 0.25          # font coordinates are whole units: never on a point
    xs = []
    for c in polys:
        for (x0, y0), (x1, y1) in zip(c, c[1:] + c[:1]):
            if (y0 > y) != (y1 > y):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return sorted(xs)


def move(polys, dx=0.0, dy=0.0):
    return [[(x + dx, y + dy) for x, y in c] for c in polys]


def _area(c):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1])) / 2


def outer(polys):
    """The outline without its counters: the contours that run the same way
    as the largest one."""
    way = _area(max(polys, key=lambda c: abs(_area(c)))) > 0
    return [c for c in polys if (_area(c) > 0) == way]


def turned(polys, sx, sy):
    """Turned upside down (180 degrees): (x, y) -> (sx - x, sy - y)."""
    return [[(sx - x, sy - y) for x, y in c] for c in polys]


# --------------------------------------------------------------------------
# Distance
# --------------------------------------------------------------------------

CELL = 8.0


class Grid:
    """The segments of an outline, in a grid, for nearest-distance queries."""

    def __init__(self, polys):
        self.cells = {}
        self.segs = []
        for c in polys:
            for a, b in zip(c, c[1:] + c[:1]):
                self.segs.append((a, b))
                k0, k1 = sorted((int(a[0] // CELL), int(b[0] // CELL)))
                l0, l1 = sorted((int(a[1] // CELL), int(b[1] // CELL)))
                for i in range(k0, k1 + 1):
                    for j in range(l0, l1 + 1):
                        self.cells.setdefault((i, j), []).append((a, b))

    @staticmethod
    def _d(p, a, b):
        vx, vy = b[0] - a[0], b[1] - a[1]
        L2 = vx * vx + vy * vy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L2))
        return math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy)

    def dist(self, p):
        i, j = int(p[0] // CELL), int(p[1] // CELL)
        best = None
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for a, b in self.cells.get((i + di, j + dj), ()):
                    d = self._d(p, a, b)
                    if best is None or d < best:
                        best = d
        if best is not None and best <= CELL:
            return best
        return min(self._d(p, a, b) for a, b in self.segs)


_GRIDS = {}     # id(outline) -> (outline, Grid): one outline serves many pairs


def _grid(polys):
    hit = _GRIDS.get(id(polys))
    if hit is None or hit[0] is not polys:
        hit = _GRIDS[id(polys)] = (polys, Grid(polys))
    return hit[1]


def difference(A, B_, region):
    """Largest distance from an outline point inside region to the other
    outline, both ways. Returns (distance, the point, points compared)."""
    worst, where, n = 0.0, None, 0
    for X, Y in ((A, B_), (B_, A)):
        g = _grid(Y)
        for c in X:
            for p in c:
                if region(p[0], p[1]):
                    n += 1
                    d = g.dist(p)
                    if d > worst:
                        worst, where = d, p
    return worst, where, n


# --------------------------------------------------------------------------
# The groups
# --------------------------------------------------------------------------

def pairs_for(F):
    """Every pair of the font F: dicts with group, label, the two outlines on
    one origin (A, B), the shared region (a function of x, y), and design
    (True when the pair differs by design and does not count)."""
    P = F.P
    sv, sh, sl, xh, o = P.sv, P.sh, P.sl, P.xh, P.o
    cn, rw = P.cn, P.rw
    out = []

    mid = 0 < F.t < 1      # an instance between the two masters
    # The glyphs that hold the single-story a and g and the two-story a in
    # this family (build.SETS): the default glyph or an alternate.
    a1, g1, a2 = B.form_glyph(P, "a"), B.form_glyph(P, "g"), B.form_glyph(P, "a.book")
    one = {"a": a1, "g": g1}       # letter -> glyph of its single-story form

    def add(group, label, A, B_, region, design=False, limit=TOL):
        out.append(dict(group=group, label=label, A=A, B=B_, region=region, design=design, limit=limit))

    def at(ch, y, k=0, dy=0.0):
        """The character moved so its k-th crossing at height y is x = 0."""
        ps = F.polys(ch)
        return move(ps, -crossings(ps, y)[k], dy)

    # ---- arch: origin at the left edge of the stem the arch leaves
    n = at("n", 240)
    rx = (sv + cn) / 2
    ry = rx * P.arch_k
    acy = xh + o / 2 - sh / 2 - ry
    _, ti = B.term_cut(sv / 2 + rx, acy, rx, ry, sv, sh, math.radians(B.CLEAN_R_ARM_END))
    x_r = sv / 2 + rx + (rx - sv / 2) * math.cos(ti)      # inner corner of the cut that ends the arm of r
    add("arch", "h on n", at("h", 240), n, lambda x, y: y <= xh - 90 or x >= sv + 1)
    add("arch", "m (left arch) on n", at("m", 240), n,
        lambda x, y: x <= sv + cn - 1 and (y >= 100 or x <= sv + cn - sl - 6))
    add("arch", "m (right arch) on n", at("m", 240, 2), n,
        lambda x, y: x >= sv + 1 or (y <= 250 and x >= -sl - 5))
    # Below the arm, r stops at its own foot serif: the right stem of n and
    # its serif are not shared, and the right side of the foot serif of r is
    # its own (see the stem group).
    add("arch", "r on n", at("r", 240), n,
        lambda x, y: x <= x_r - 1 and (y >= 100 or x <= sv / 2))
    u = F.polys("u")
    ut = turned(u, crossings(u, 240)[-1], xh)
    if P.exit:      # the right stem of u ends in an exit stroke, not in the serif of n
        add("arch", "u turned on n", ut, n, lambda x, y: y >= 180 and x >= sv + 1)
    else:
        add("arch", "u turned on n", ut, n, lambda x, y: y >= 180)

    # ---- round: origin at the left extreme of the bowl
    cy = xh / 2
    brx, bry = (rw - sv) / 2, (xh + 2 * o - sh) / 2
    up = math.radians(B.C_UPPER + P.aperture)
    x_up = rw / 2 + (brx - sv / 2) * math.cos(B.term_cut(rw / 2, cy, brx, bry, sv, sh, up)[1])
    sb = P.sb * B.wt(P, 1.0, B.E_BOLD_SB)
    bar0, bar1 = cy - sb / 2, cy + sb / 2
    ob = at("o", 240)
    o_w = crossings(F.polys("o"), 240)
    o_w = o_w[-1] - o_w[0]
    cb, eb = at("c", 240), at("e", 240)
    band = lambda x, y: -20 <= y <= xh + 20

    def cut(end):
        """The cut that ends an arm of c or e, as the font has it: a point on
        the cut line and the unit normal that points into the opening. The
        two corners of the cut come from B.term_cut() at each master, and
        the font moves each corner on a straight line between its two
        places. end(P) is the angle where the arm ends."""
        corners = []
        for t in (0.0, 1.0):
            M = B.params(F.set_name, t)
            mx, my = (M.rw - M.sv) / 2, (xh + 2 * o - M.sh) / 2
            to, ti = B.term_cut(M.rw / 2, cy, mx, my, M.sv, M.sh, end(M))
            corners.append((B._pt(M.rw / 2, cy, mx + M.sv / 2, my + M.sh / 2, to),
                            B._pt(M.rw / 2, cy, mx - M.sv / 2, my - M.sh / 2, ti)))
        (o0, i0), (o1, i1) = corners
        po = (o0[0] + (o1[0] - o0[0]) * F.t, o0[1] + (o1[1] - o0[1]) * F.t)
        pi = (i0[0] + (i1[0] - i0[0]) * F.t, i0[1] + (i1[1] - i0[1]) * F.t)
        ln = math.hypot(pi[0] - po[0], pi[1] - po[1])
        nx, ny = (pi[1] - po[1]) / ln, -(pi[0] - po[0]) / ln
        # The right extreme of the centerline (rw - sv / 2, cy) lies in the
        # opening of c and under the crossbar of e: the normal points there.
        if (rw - sv / 2 - po[0]) * nx + (cy - po[1]) * ny < 0:
            nx, ny = -nx, -ny
        return po, (nx, ny)

    def before(c):
        """True for a point that is not past the cut c, less a margin of 1
        unit. A cut ends an arm on the right half of the round: every point
        of the left half is before it."""
        (px, py), (nx, ny) = c
        return lambda x, y: x <= rw / 2 or (x - px) * nx + (y - py) * ny <= -1

    lo_cut = before(cut(lambda M: math.radians(360 - B.round_close(M))))
    up_cut = before(cut(lambda M: math.radians(B.C_UPPER + M.aperture)))
    add("round", "c on o", cb, ob, lambda x, y: up_cut(x, y) if y >= cy else lo_cut(x, y),
        limit=MID_ROUND if mid else TOL)
    add("round", "e on o", eb, ob,
        lambda x, y: y >= bar1 + 1 or x <= 0.45 * sv or (y <= bar0 - 1 and lo_cut(x, y)),
        limit=MID_ROUND if mid else TOL)
    add("round", "e on c (lower terminal)", eb, cb,
        lambda x, y: y <= bar0 - 1 or x <= 0.45 * sv or (y >= bar1 + 1 and x <= x_up - 1))
    # A bowl on o: the outer curve only. The counter of a bowl is wider than
    # the counter of o toward the stem (B.BOWL_JOIN), so the counters are
    # left out of both outlines. The four pairs after these compare the
    # counters of the bowls with each other.
    ob_out = outer(ob)
    for ch in "bp":
        ps = F.polys(ch)
        add("round", "%s on o" % ch, outer(move(ps, -(crossings(ps, 240)[-1] - o_w))), ob_out,
            lambda x, y: x >= sv + 1 and band(x, y))
    for ch in "dqag":
        add("round", "%s on o" % ch, outer(at(one.get(ch, ch), 240)), ob_out,
            lambda x, y: x <= rw - sv - 1 and band(x, y))
    add("round", "q on a (bowl, stem top, junction)", at("q", 240), at(a1, 240), lambda x, y: y >= 150)
    add("round", "g on q (bowl, stem top, junction)", at(g1, 240), at("q", 240), lambda x, y: -40 <= y)
    add("round", "d on a (bowl, stem, foot)", at("d", 240), at(a1, 240), lambda x, y: y <= 420)
    add("round", "p on b (bowl, stem)", at("p", 240), at("b", 240),
        lambda x, y: (x >= sv + 1 and band(x, y)) or 60 <= y <= 380)

    # The e in ae: the e itself, right of the stem it shares with the a.
    # Origin at the right edge of the e, above its bar.
    e_r = at("e", 300, -1)
    e_left = min(p[0] for c in e_r for p in c)
    for gn in [g_ for g_, form in P.forms.items() if form in ("ae", "ae.book")]:
        add("round", "e in %s on e" % ("ae" if gn == "ae" else gn), at(gn, 300, -1), e_r,
            lambda x, y: x >= e_left + sv + B.AE_INSET + 1)

    # ---- turn: origin at the right edge of the stem that turns
    t_ = at("t", 240, 1)
    if P.exit:
        i_ = at("i", 240, -1)
        for ch in "nhm":
            add("turn", "%s exit on i" % ch, at(ch, 240, -1), i_, lambda x, y: y <= 150 and x >= -sv - 1)
        for ch in "adu":       # the bowl or the cup lies on the left of the turn
            add("turn", "%s exit on i" % ch, at(one.get(ch, ch), 240, -1), i_, lambda x, y: y <= 150 and x >= -sv / 2)
        # The two-story a: its stem is clear of the bowl at 320, above the bowl.
        add("turn", "a (two-story) exit on i", at(a2, 320, -1), i_, lambda x, y: y <= 150 and x >= -sv / 2)
        add("turn", "t foot on i exit", t_, i_, lambda x, y: y <= 150)

    # ---- stems and serifs: origin at the left edge of the stem
    i0 = at("i", 300)
    top = lambda x, y: 400 <= y <= xh + 20 and -sl - 5 <= x <= sv - 1
    for ch, k, name in (("j", 0, "j"), ("n", 0, "n"), ("m", 0, "m"), ("r", 0, "r"), ("p", 0, "p"),
                        ("u", 0, "u (left stem)"), ("u", 2, "u (right stem)")):
        add("stem", "x-height serif: %s on i" % name, at(ch, 300, k), i0, top)
    b0 = at("b", 600)
    for ch in "dhk":
        add("stem", "ascender serif: %s on b" % ch, at(ch, 600), b0, lambda x, y: y >= 560)
    add("stem", "ascender serif: l on b", at("l", 600), b0, lambda x, y: y >= 560, design=True)
    n0 = at("n", 150)
    foot = lambda x, y: y <= 90 and -sl - 5 <= x <= sv + sl + 5
    feet = [("h", 0, 0, "h"), ("m", 0, 0, "m (left stem)"), ("m", 2, 0, "m (middle stem)"), ("r", 0, 0, "r"),
            ("k", 0, 0, "k"), ("p", 0, -P.desc, "p")]
    if not P.exit:
        feet += [("i", 0, 0, "i"), ("n", 2, 0, "n (right stem)"), ("h", 2, 0, "h (right stem)"),
                 ("m", 4, 0, "m (right stem)")]
    for ch, k, dy, name in feet:
        ps = F.polys(ch)
        moved = move(ps, -crossings(ps, 150 - dy)[k], dy)
        if ch == "r":
            # The foot serif of r is the serif of n on the left and up to the
            # middle of the stem. Its right side is longer (B.R_FOOT_RIGHT).
            add("stem", "foot serif: r on n (left side)", moved, n0, lambda x, y: foot(x, y) and x <= sv / 2)
            add("stem", "foot serif: r on n (right side)", moved, n0, lambda x, y: foot(x, y) and x >= sv / 2,
                design=True)
            continue
        add("stem", "foot serif: %s on n" % name, moved, n0, foot)
    add("stem", "dot: j on i", at("j", 300), i0, lambda x, y: y >= xh + 20)
    if not P.exit:
        # The two-story a stands on the stem and the foot serif of the
        # single-story a. Origin at the right edge of the stem.
        add("stem", "foot serif: a (two-story) on a", at(a2, 320, -1), at(a1, 240, -1),
            lambda x, y: y <= 90 and x >= -sv / 2)

    # ---- figures: the bowl of 9, turned upside down, on the bowl of 6
    C = P.cap
    six, nine = F.polys("6"), F.polys("9")
    fy = -o + sh / 2 + C * 0.30                                   # bowl center of 6
    sy = C + o - sh / 2 - C * 0.30 * B.FIG6_SHOULDER[1]           # where the spine of 6 starts to bend
    x6 = min(p[0] for c in six for p in c)
    x9 = max(p[0] for c in nine for p in c)
    add("figure", "9 turned on 6", turned(nine, x9, C), move(six, -x6), lambda x, y: y <= sy - 2)
    zero = F.polys("0")
    zc = crossings(zero, C / 2)
    Oc = crossings(F.polys("O"), C / 2)
    add("figure", "0 on O", move(zero, -(zc[0] + zc[-1]) / 2), move(F.polys("O"), -(Oc[0] + Oc[-1]) / 2),
        lambda x, y: True, design=True)

    # ---- capitals: origin at the left extreme of the round
    ccy = C / 2
    crw = B.cap_round_w(P)
    crx, cry = (crw - sv) / 2, (C + 2 * o - sh) / 2
    ca = math.radians(44 + P.aperture)
    xc = crw / 2 + (crx - sv / 2) * math.cos(B.term_cut(crw / 2, ccy, crx, cry, sv, sh, ca)[1])
    O_ = at("O", ccy)
    add("cap", "Q on O", at("Q", ccy), O_, lambda x, y: y >= C * 0.35)
    add("cap", "C on O", at("C", ccy), O_, lambda x, y: x <= xc - 1, limit=MID_CAP if mid else TOL)
    add("cap", "G on O", at("G", ccy), O_,
        lambda x, y: (y >= ccy + 1 and x <= xc - 1) or y <= ccy - P.sb - 1, limit=MID_CAP if mid else TOL)
    add("cap", "G on C (upper terminal)", at("G", ccy), at("C", ccy), lambda x, y: y >= ccy + 1)
    return out


def check_font(F, verbose=True):
    """Returns [(group, label, difference, point, design, points compared,
    limit)] and prints them. A pair fails when its difference is more than
    its limit: TOL, or the wider limit of that pair between the masters."""
    rows = []
    _GRIDS.clear()
    for pr in pairs_for(F):
        d, where, n = difference(pr["A"], pr["B"], pr["region"])
        rows.append((pr["group"], pr["label"], d, where, pr["design"], n, pr["limit"]))
    _GRIDS.clear()
    if verbose:
        print("==", F.label)
        for group, label, d, where, design, n, limit in rows:
            flag = "by design" if design else ("PASS" if d <= limit + EPS else "FAIL")
            at_ = "" if where is None or d <= TOL + EPS else "  at (%.0f, %.0f)" % where
            lim = "" if design or limit == TOL else "  (limit %.1f between the masters)" % limit
            print("  %-9s %-7s %-40s %6.2f%s%s" % (flag, group, label, d, at_, lim))
    return rows


def default_fonts():
    fonts = [Font(p) for p in sorted(glob.glob(os.path.join(ROOT, "fonts", "ttf", "*.ttf")))]
    for p in sorted(glob.glob(os.path.join(ROOT, "fonts", "variable", "*.ttf"))):
        fonts += [Font(p, w) for w in VF_WEIGHTS]
    return fonts


def main(args):
    if args:
        fonts = []
        for a in args:
            for p in (sorted(glob.glob(os.path.join(a, "*.ttf"))) if os.path.isdir(a) else [a]):
                fonts += [Font(p, w) for w in VF_WEIGHTS] if "[" in os.path.basename(p) else [Font(p)]
    else:
        fonts = default_fonts()
    if not fonts:
        raise SystemExit("no fonts")
    fails, summary, between = 0, {}, {}
    for F in fonts:
        for group, label, d, where, design, n, limit in check_font(F):
            if design:
                continue
            # The pairs with a wider limit between the masters are listed by
            # themselves, so the summary of a group stays the exact match.
            if limit == TOL:
                summary[group] = max(summary.get(group, 0.0), d)
            else:
                between[label] = max(between.get(label, (0.0, limit))[0], d), limit
            fails += d > limit + EPS
    print("== largest difference in each group, all fonts (font units, limit %.1f)" % TOL)
    for group, d in summary.items():
        print("  %-7s %5.2f" % (group, d))
    if between:
        print("== between the masters (variable fonts at wght %s), pairs with a wider limit"
              % ", ".join(str(w) for w in VF_WEIGHTS[1:-1]))
        for label, (d, limit) in between.items():
            print("  %-12s %5.2f  (limit %.1f)" % (label, d, limit))
    print("TOTAL FAILS", fails)
    return fails


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1:]) else 0)
