#!/usr/bin/env python3
"""Build the Letterwell early-literacy font families.

Every letter is drawn from the strokes children learn in traditional vertical
manuscript: circles, arcs, and straight lines. Each stroke has a center line
and a pen width. Short slab serifs go on stem ends. One set of stroke
definitions produces every family. The SETS table holds what differs:

  Letterwell Infant          PreK-K. Open spacing, soft rounded serifs.
  Letterwell Primary         Grades 1-2. Exit strokes that lead toward cursive,
                             at every weight.
  Letterwell Primary Book    Primary with the two-story a of printed books as
                             the default a. A preview.
  Letterwell Reader          Grades 3-5. The Primary strokes and serifs, the
                             two-story a and g, foot serifs in place of exit
                             strokes, tighter spacing. A preview.
  ... Spaced                 Each family has a Spaced family: the same
                             outlines with wider spacing, SPACED_TRACK units
                             more advance on every spacing glyph, split
                             evenly between the two sidebearings, and spaces
                             SPACED_WORD times as wide (apply_track()). Kerning
                             is measured again at the wider spacing.

In the families with exit strokes (Primary, Primary Book, and their Spaced
families), the ogonek letters (a i u, in either form of a) have no exit
stroke: the ogonek hangs from a plain stem foot (ogonek_base()).

Rules that hold in every family and weight:
  * I has full crossbars. l has a top serif and a full foot serif. 1 has a
    flag and a full base. No alternate removes them.
  * Every glyph maps to its standard Unicode code point. U+0061 is the glyph
    a and U+0067 is the glyph g, whichever form the family draws there.
    Alternate shapes come only through OpenType stylistic sets, so screen
    readers and text-to-speech read the same text. No Private Use Area.
  * q has a tail. b, d, p, q are drawn separately, never as mirror copies.

Stylistic sets (the features entry of SETS):
  ss01  Book-style a          Infant, Primary: the two-story a.
  ss02  Book-style g          Primary Book: the two-story g.
  ss03  Single-story a        Primary Book: the a that children write.
  ss03  Single-story a and g  Reader: the a and g that children write.

Character set: the Google Fonts "GF Latin Core" set (which covers printable
ASCII, the classroom punctuation, Spanish, French, and most European Latin
languages), plus Hanyu Pinyin and the phonics long and short vowels (which
also cover Japanese romaji). Han, kana, and Arabic are not drawn;
tools/companions.py joins OFL companion fonts to each family. Figures and the
currency signs share one tabular advance and are never kerned.

Curves: every stroke is built from ellipse arcs or from cubic curves fitted to
the stroke's offset sides (stroke()), so no outline is a sampled polygon.
Round terminals on c e s C G S are plain cuts across the stroke, as on r f t.

Variable build: every stroke stays its own contour, clips are cut from the
geometry, and no boolean union merges the strokes, so the two masters have
the same contours.

Spacing is measured, not set by hand: each letter's sidebearings are fitted so
the white area between outline and advance edge (in the x-height band for
lowercase, the cap band for capitals) matches n and H for straight sides and
the round-side target for everything else (Tracy method by area). Kerning is
measured from the outlines too. Accented letters are base plus mark; the mark
and mkmk features place the combining marks, and ccmp swaps i and j for their
dotless forms before a mark above.

Weights: every family is a variable font, wght 400 to 700
(sources/variable.py). Every Bold factor in params() scales in with the
weight parameter P.t, so the 400 and 700 masters run the same code.

Usage:  python sources/build.py   (writes fonts/ttf, fonts/webfonts,
                                   fonts/variable, and sources/masters)
"""
import math
import os
import sys
import unicodedata
from types import SimpleNamespace

import pathops
from fontTools import agl
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen, ControlBoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Every stroke primitive stays its own contour: nothing is merged with a
# boolean union, clips are computed from the geometry (clip_var), and a glyph's
# outline is the list of its parts. Overlapping contours are allowed in a
# variable font. The 400 and 700 masters then run the same code and give the
# same contours.
VERSION = "1.200"
FAMILY = "Letterwell"
REPO_URL = "https://github.com/markpaik/letterwell-fonts"
COPYRIGHT = f"Copyright 2026 The {FAMILY} Project Authors ({REPO_URL})"

# --------------------------------------------------------------------------
# Geometry
# --------------------------------------------------------------------------

class VPath:
    """Outline container for the variable build: a list of closed contours of
    line and cubic segments, kept exactly as drawn (no merging, no clean-up).
    It has the parts of the pathops.Path interface that the glyph code uses."""

    def __init__(self):
        self.contours = []      # [[("M", p), ("L", p) | ("C", c1, c2, p), ...]]
        self._cur = None

    def moveTo(self, x, y):
        self._cur = [("M", (x, y))]
        self.contours.append(self._cur)

    def lineTo(self, x, y):
        self._cur.append(("L", (x, y)))

    def cubicTo(self, x1, y1, x2, y2, x3, y3):
        self._cur.append(("C", (x1, y1), (x2, y2), (x3, y3)))

    def close(self):
        self._cur = None

    def draw(self, pen):
        for c in self.contours:
            pen.moveTo(c[0][1])
            for s in c[1:]:
                if s[0] == "L":
                    pen.lineTo(s[1])
                else:
                    pen.curveTo(*s[1:])
            pen.closePath()

    def getPen(self):
        return _VPathPen(self)


class _VPathPen(BasePen):
    def __init__(self, vp):
        super().__init__(None)
        self.vp = vp

    def _moveTo(self, p):
        self.vp.moveTo(*p)

    def _lineTo(self, p):
        self.vp.lineTo(*p)

    def _curveToOne(self, p1, p2, p3):
        self.vp.cubicTo(*p1, *p2, *p3)

    def _qCurveToOne(self, p1, p2):
        p0 = self._getCurrentPoint()
        c1 = (p0[0] + 2 / 3 * (p1[0] - p0[0]), p0[1] + 2 / 3 * (p1[1] - p0[1]))
        c2 = (p2[0] + 2 / 3 * (p1[0] - p2[0]), p2[1] + 2 / 3 * (p1[1] - p2[1]))
        self.vp.cubicTo(*c1, *c2, *p2)

    def _closePath(self):
        self.vp.close()

    def _endPath(self):
        self.vp.close()


def newpath():
    return VPath()


def _vp_copy(path):
    out = VPath()
    path.draw(out.getPen())
    return out


def _c_flat(c, n=12):
    """Polyline of one VPath contour."""
    pts = [c[0][1]]
    for s in c[1:]:
        if s[0] == "L":
            pts.append(s[1])
        else:
            pts.extend(bez_pts(pts[-1], s[1], s[2], s[3], n)[1:])
    return pts


def _c_area(c):
    pts = _c_flat(c)
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) / 2


def _inside(q, poly):
    x, y = q
    ins = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            ins = not ins
    return ins


def _c_reverse(c):
    """The same contour drawn the other way, from the same start point."""
    pts = [c[0][1]] + [s[-1] for s in c[1:]]
    if len(c) > 1 and math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]) < 1e-9:
        segs, start = c[1:], pts[0]
    else:
        segs, start = c[1:] + [("L", pts[0])], pts[0]
    ends = [start] + [s[-1] for s in segs]
    out = [("M", start)]
    for k in range(len(segs) - 1, -1, -1):
        s, p0 = segs[k], ends[k]
        out.append(("L", p0) if s[0] == "L" else ("C", s[2], s[1], p0))
    # The last reversed segment ends at the start point: drop it if it is an
    # implied closing line.
    if out[-1][0] == "L":
        out.pop()
    return out


def vnorm(path):
    """Variable build: orient every contour for nonzero filling. A contour that
    lies inside another contour of the same path and was drawn the other way is
    a hole (the counter of a ring, a bowl, .notdef) and runs clockwise. Every
    other contour runs counterclockwise, so overlapping strokes add ink and never
    cut a hole in each other."""
    if not isinstance(path, VPath):
        path = _vp_copy(path)
    flats = [_c_flat(c) for c in path.contours]
    areas = [_c_area(c) for c in path.contours]
    out = VPath()
    for i, c in enumerate(path.contours):
        hole = False
        for j, cj in enumerate(path.contours):
            if i == j or abs(areas[j]) <= abs(areas[i]) or (areas[i] > 0) == (areas[j] > 0):
                continue
            if all(_inside(q, flats[j]) for q in flats[i][::3]):
                hole = True
                break
        want_ccw = not hole
        if (areas[i] > 0) != want_ccw:
            c = _c_reverse(c)
        out.contours.append(list(c))
    return out


def vcat(paths):
    out = VPath()
    for p in paths:
        q = p if isinstance(p, VPath) else _vp_copy(p)
        out.contours.extend(list(c) for c in q.contours)
    return out


def _clip_contour(c, planes):
    """Clip one VPath contour to the convex region given by planes
    [(nx, ny, d)] (inside: nx*x + ny*y <= d). Lines are cut where they cross a
    plane (Sutherland-Hodgman). A curve must lie inside every plane, or wholly
    outside one plane, so its end points decide."""
    pts = [c[0][1]] + [s[-1] for s in c[1:]]
    segs = list(c[1:])
    if math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]) > 1e-9:
        segs.append(("L", pts[0]))
    # vertices: (end point, arriving segment)
    verts = [(s[-1], s) for s in segs]
    for nx, ny, d in planes:
        f = lambda q: nx * q[0] + ny * q[1] - d
        out = []
        n = len(verts)
        for k in range(n):
            S, (E, seg_) = verts[k - 1][0], verts[k]
            fs, fe = f(S), f(E)
            if seg_[0] == "C":
                ctrl = [f(seg_[1]), f(seg_[2])]
                if fs <= 1e-6 and fe <= 1e-6:
                    if max(ctrl) > 0.5:
                        raise ValueError("clip_var: curve crosses the clip line")
                    out.append((E, seg_))
                    continue
                if min(fs, fe, *ctrl) >= -1e-6:
                    continue          # wholly outside
                raise ValueError("clip_var: curve crosses the clip line")
            if fe <= 1e-9:
                if fs > 1e-9:
                    t = fs / (fs - fe)
                    I = (S[0] + t * (E[0] - S[0]), S[1] + t * (E[1] - S[1]))
                    out.append((I, ("L", I)))
                out.append((E, ("L", E)))
            elif fs <= 1e-9:
                t = fs / (fs - fe)
                I = (S[0] + t * (E[0] - S[0]), S[1] + t * (E[1] - S[1]))
                out.append((I, ("L", I)))
        verts = out
        if not verts:
            return None
    # Drop repeated points (a corner on a clip line).
    clean = []
    for v in verts:
        if clean and math.hypot(v[0][0] - clean[-1][0][0], v[0][1] - clean[-1][0][1]) < 1e-7 and v[1][0] == "L":
            continue
        clean.append(v)
    if len(clean) > 1 and math.hypot(clean[0][0][0] - clean[-1][0][0], clean[0][0][1] - clean[-1][0][1]) < 1e-7 \
            and clean[0][1][0] == "L":
        clean.pop(0)
    if len(clean) < 3:
        return None
    # Start at the vertex that ends the last arriving segment, so the contour
    # closes on its own first point.
    out = [("M", clean[-1][0])]
    for E, s in clean:
        out.append(s if s[0] == "C" else ("L", E))
    if out[-1][0] == "L":
        out.pop()             # implied closing line
    return out


def clip_var(path, y0, y1, x0=-5000, x1=5000):
    planes = [(0, -1, -y0), (0, 1, y1), (-1, 0, -x0), (1, 0, x1)]
    q = path if isinstance(path, VPath) else _vp_copy(path)
    out = VPath()
    for c in q.contours:
        r = _clip_contour(c, planes)
        if r:
            out.contours.append(r)
    return out


def _pt(cx, cy, rx, ry, t):
    return (cx + rx * math.cos(t), cy + ry * math.sin(t))


def _arc_to(p, cx, cy, rx, ry, t0, t1):
    """Append cubic segments that follow an ellipse from angle t0 to t1. Every
    axis extreme on the way gets an on-curve point, so the outline bounds and
    the hinting see true extremes."""
    h = math.pi / 2
    lo, hi = sorted((t0, t1))
    # An extreme closer than ARC_MIN_PIECE units (along the curve) to an end
    # of the arc is not split off: the piece would round to a one or two unit
    # segment. The extreme then lies inside a longer cubic, a fraction of a
    # unit from its true place.
    m = ARC_MIN_PIECE / max(rx, ry, 1.0)
    cuts = [k * h for k in range(math.floor(lo / h) + 1, math.ceil(hi / h))
            if lo + max(1e-3, m) < k * h < hi - max(1e-3, m)]
    if t1 < t0:
        cuts.reverse()
    stops = [t0] + cuts + [t1]
    for a, b in zip(stops, stops[1:]):
        _arc_seg(p, cx, cy, rx, ry, a, b)


ARC_MIN_PIECE = 3.0


def _arc_seg(p, cx, cy, rx, ry, t0, t1, pieces=None):
    """Cubics along an ellipse from t0 to t1: one per quarter turn or part of
    one, or exactly pieces of them."""
    n = pieces or max(1, math.ceil(abs(t1 - t0) / (math.pi / 2) - 1e-9))
    dt = (t1 - t0) / n
    k = 4 / 3 * math.tan(dt / 4)
    for i in range(n):
        a, b = t0 + i * dt, t0 + (i + 1) * dt
        x0, y0 = _pt(cx, cy, rx, ry, a)
        x3, y3 = _pt(cx, cy, rx, ry, b)
        d0 = (-rx * math.sin(a), ry * math.cos(a))
        d3 = (-rx * math.sin(b), ry * math.cos(b))
        p.cubicTo(x0 + k * d0[0], y0 + k * d0[1],
                  x3 - k * d3[0], y3 - k * d3[1], x3, y3)


def rect(x0, y0, x1, y1):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    p = newpath()
    p.moveTo(x0, y0); p.lineTo(x1, y0); p.lineTo(x1, y1); p.lineTo(x0, y1)
    p.close()
    return p


def rrect(x0, y0, x1, y1, r):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    r = min(r, (x1 - x0) / 2 - 0.5, (y1 - y0) / 2 - 0.5)
    if r < 1:
        r = max(r, 0.25)          # keep the eight segments at every weight
    h = math.pi / 2
    p = newpath()
    p.moveTo(x0 + r, y0)
    p.lineTo(x1 - r, y0)
    _arc_to(p, x1 - r, y0 + r, r, r, -h, 0)
    p.lineTo(x1, y1 - r)
    _arc_to(p, x1 - r, y1 - r, r, r, 0, h)
    p.lineTo(x0 + r, y1)
    _arc_to(p, x0 + r, y1 - r, r, r, h, 2 * h)
    p.lineTo(x0, y0 + r)
    _arc_to(p, x0 + r, y0 + r, r, r, 2 * h, 3 * h)
    p.close()
    return p


def _ellipse_into(p, cx, cy, rx, ry, ccw=True):
    t0, t1 = (0, 2 * math.pi) if ccw else (2 * math.pi, 0)
    p.moveTo(*_pt(cx, cy, rx, ry, t0))
    _arc_to(p, cx, cy, rx, ry, t0, t1)
    p.close()


def ellipse(cx, cy, rx, ry):
    p = newpath()
    _ellipse_into(p, cx, cy, rx, ry)
    return p


def dot(cx, cy, r):
    return ellipse(cx, cy, r, r)


def ring(cx, cy, rx, ry, wv, wh):
    """Closed elliptical stroke. wv = side thickness, wh = top/bottom thickness."""
    p = newpath()
    _ellipse_into(p, cx, cy, rx + wv / 2, ry + wh / 2, True)
    _ellipse_into(p, cx, cy, rx - wv / 2, ry - wh / 2, False)
    return p


def arc(cx, cy, rx, ry, a0, a1, wv, wh, ends=(True, True)):
    """Open elliptical stroke from angle a0 to a1 (degrees, counterclockwise).
    Each end listed in ends is a terminal and is cut square to the stroke
    (term_cut). An end that is hidden inside another part is cut on the line
    through the ellipse center: pass False for it.

    Each edge is cut only at the quarter turns (the axis extremes), so every
    whole quarter of the stroke is the plain quarter ellipse it is in o, and
    a letter that shares a round with o lies on it exactly. The piece that
    ends at a terminal changes size with the weight. The quarter beside it
    still keeps its handles: the tangent at a quarter turn has one direction
    at every weight, so the join stays smooth by itself
    (variable.equalize_joins leaves such a join as drawn)."""
    if a1 < a0:
        a0, a1 = a1, a0
        ends = ends[::-1]
    t0, t1 = math.radians(a0), math.radians(a1)
    ox, oy, ix, iy = rx + wv / 2, ry + wh / 2, rx - wv / 2, ry - wh / 2
    to0, ti0 = term_cut(cx, cy, rx, ry, wv, wh, t0) if ends[0] else (t0, t0)
    to1, ti1 = term_cut(cx, cy, rx, ry, wv, wh, t1) if ends[1] else (t1, t1)
    p = newpath()
    p.moveTo(*_pt(cx, cy, ox, oy, to0))
    _arc_to(p, cx, cy, ox, oy, to0, to1)
    p.lineTo(*_pt(cx, cy, ix, iy, ti1))
    _arc_to(p, cx, cy, ix, iy, ti1, ti0)
    p.close()
    return p


# Round terminals are cut square to the stroke direction at the end
# (term_cut), through the centerline point where the stroke ends.
#
# The opening of c and e, and the width of the round: two variants, both
# kept here. E_VARIANT names the one that is built.
#   close     degrees the lower end of c and e runs on past its 1.000 end.
#             0 is 1.000. The first 1.100 pass used 16, and the e then read
#             as a closed ring with a bar at 16 px.
#   round_w   outer width of o, c, e and every bowl, share of P.ow.
#             0.96 is the width of the 1.000 e. 1.0 is the width of the
#             1.000 o.
# E1: the end stops half way between 1.000 and the first 1.100 pass, on the
#     round of that pass.
# E2: the same end on a rounder round. o, c, e and the bowls get wider
#     together, so they still share one oval.
E_VARIANTS = {"E1": dict(close=8, round_w=0.96),
              "E2": dict(close=8, round_w=1.0)}
E_VARIANT = "E1"
CLEAN_E_CLOSE = E_VARIANTS[E_VARIANT]["close"]   # e and c: degrees the lower terminal runs on past its 1.000 end
ROUND_W = E_VARIANTS[E_VARIANT]["round_w"]       # outer width of o, c, e and every bowl, share of P.ow
BOWL_JOIN = 0.30        # bowl of a b d g p q: the counter runs this share of the stem into the stem (1.000)
CLEAN_R_ARM_END = 65    # r: angle (degrees) where the arm ends, on the n arch


def term_cut(cx, cy, rx, ry, wv, wh, t):
    """Outer and inner ellipse angles (radians) of the cut that ends a stroke
    on the centerline ellipse (cx, cy, rx, ry) at angle t, with pen wv on the
    sides and wh at top and bottom. The cut is square to the stroke: it runs
    along the normal of the centerline through its end point."""
    if abs(math.sin(2 * t)) < 1e-9:
        return t, t                  # an end on an axis: the cut is the same either way
    C = _pt(cx, cy, rx, ry, t)
    nrm = _v_unit((-rx * math.sin(t), ry * math.cos(t)))

    def on(ax, ay):
        f = lambda a: (cx + ax * math.cos(a) - C[0]) * nrm[0] + (cy + ay * math.sin(a) - C[1]) * nrm[1]
        # The root nearest t: step out from t on both sides until the sign
        # changes, within 100 degrees.
        step = math.radians(0.5)
        for k in range(1, 200):
            for a, b in ((t + (k - 1) * step, t + k * step), (t - (k - 1) * step, t - k * step)):
                if (f(a) > 0) != (f(b) > 0) or f(a) == 0:
                    lo, hi = a, b
                    for _ in range(60):
                        m = (lo + hi) / 2
                        lo, hi = (m, hi) if (f(lo) > 0) == (f(m) > 0) else (lo, m)
                    return (lo + hi) / 2
        raise SystemExit("term_cut: no cut found at %.1f degrees (rx %.0f ry %.0f, pen %.0f %.0f)"
                         % (math.degrees(t), rx, ry, wv, wh))
    return on(rx + wv / 2, ry + wh / 2), on(rx - wv / 2, ry - wh / 2)


def arc_stops(cx, cy, rx, ry, stops, wv, wh):
    """arc() from stops[0] to stops[-1] (degrees, counterclockwise), cut into
    pieces only at the given stops. Variable build: both masters get the same
    pieces wherever the ends fall."""
    ts = [math.radians(a) for a in stops]
    ox, oy, ix, iy = rx + wv / 2, ry + wh / 2, rx - wv / 2, ry - wh / 2
    p = newpath()
    p.moveTo(*_pt(cx, cy, ox, oy, ts[0]))
    for a, b in zip(ts, ts[1:]):
        _arc_seg(p, cx, cy, ox, oy, a, b)
    p.lineTo(*_pt(cx, cy, ix, iy, ts[-1]))
    for a, b in zip(ts[::-1], ts[::-1][1:]):
        _arc_seg(p, cx, cy, ix, iy, a, b)
    p.close()
    return p


def ring_band(cx, cy, rx, ry, wv, wh, y0, y1):
    """Right side of a ring between the heights y0 and y1 (both within the
    inner ellipse's height), cut flat at each height. Variable build only."""
    ox, oy, ix, iy = rx + wv / 2, ry + wh / 2, rx - wv / 2, ry - wh / 2
    so0, so1 = math.asin((y0 - cy) / oy), math.asin((y1 - cy) / oy)
    si0, si1 = math.asin((y0 - cy) / iy), math.asin((y1 - cy) / iy)
    p = VPath()
    p.moveTo(*_pt(cx, cy, ox, oy, so0))
    _arc_to(p, cx, cy, ox, oy, so0, so1)
    p.lineTo(*_pt(cx, cy, ix, iy, si1))
    _arc_to(p, cx, cy, ix, iy, si1, si0)
    p.close()
    return p


def seg(x0, y0, x1, y1, w, e0=0.0, e1=0.0):
    """Straight stroke of width w. e0/e1 extend the ends along the line."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    x0, y0 = x0 - ux * e0, y0 - uy * e0
    x1, y1 = x1 + ux * e1, y1 + uy * e1
    nx, ny = -uy * w / 2, ux * w / 2
    p = newpath()
    p.moveTo(x0 - nx, y0 - ny); p.lineTo(x1 - nx, y1 - ny)
    p.lineTo(x1 + nx, y1 + ny); p.lineTo(x0 + nx, y0 + ny)
    p.close()
    return p


def union(paths):
    """The parts as separate contours (vcat). Nothing is merged: overlapping
    contours are allowed in a variable font."""
    return vcat([vnorm(p) for p in paths])


def clip(path, y0, y1, x0=-5000, x1=5000):
    return clip_var(path, y0, y1, x0, x1)


def minus(a, b):
    raise NotImplementedError("minus() in the variable build: draw the shape directly")


def xform(path, m):
    res = newpath()
    path.draw(TransformPen(res.getPen(), m))
    return res


def bounds(path):
    bp = BoundsPen(None)
    path.draw(bp)
    return bp.bounds


def fillet(xe, ye, f, dx, dy):
    """Concave bracket where a serif meets a stem. (xe, ye) is the inside corner."""
    # The square minus the circle, drawn as one contour: one unit back into
    # the ink at the corner, out along the serif face, a quarter circle to
    # the stem, and back. Same contour at every weight.
    cx, cy = xe + dx * f, ye + dy * f
    a0 = math.atan2(-dy, 0)
    a1 = math.atan2(0, -dx)
    while a1 - a0 > math.pi:
        a1 -= 2 * math.pi
    while a0 - a1 > math.pi:
        a1 += 2 * math.pi
    p = VPath()
    p.moveTo(xe - dx, ye - dy)
    p.lineTo(cx, ye - dy)
    p.lineTo(cx, ye)
    _arc_to(p, cx, cy, f, f, a0, a1)
    p.lineTo(xe - dx, cy)
    p.close()
    return vnorm(p)


def _seg_cross(p, q, r, s):
    """Intersection parameter (t, u) of segments p-q and r-s, or None."""
    d1, d2 = _v_sub(q, p), _v_sub(s, r)
    den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-12:
        return None
    w = _v_sub(r, p)
    t = (w[0] * d2[1] - w[1] * d2[0]) / den
    u = (w[0] * d1[1] - w[1] * d1[0]) / den
    return (t, u) if 0 <= t <= 1 and 0 <= u <= 1 else None


def _poly_cross(A, B):
    """First crossing of two polylines: (point, index in A, index in B)."""
    for i in range(len(A) - 1):
        for j in range(len(B) - 1):
            c = _seg_cross(A[i], A[i + 1], B[j], B[j + 1])
            if c:
                t = c[0]
                return ((A[i][0] + t * (A[i + 1][0] - A[i][0]), A[i][1] + t * (A[i + 1][1] - A[i][1])), i, j)
    return None


def corner_fill(A, B, r):
    """Fillet of radius r in the corner where two outline edges meet.

    A and B are densely sampled edges that cross once; the parts after the
    crossing are the two edges that form the corner. The circle of radius r
    that touches both edges inside the angle between them is found from the
    offset edges. Returns (piece, center): piece is the region between the
    corner and the circle. For an inside corner (white wedge) add the piece to
    the ink; for an outside corner subtract it. The circle touches both edges
    on a tangent, so the fillet runs into each edge with no step. Also
    returns the two tangent points (on A, on B)."""
    K, i, j = _poly_cross(A, B)
    ea, eb = [K] + list(A[i + 1:]), [K] + list(B[j + 1:])

    def offset(e, other):
        probe = other[min(len(other) - 1, max(2, len(other) // 6))]
        out, foot = [], []
        for k in range(1, len(e)):
            t = _v_unit(_v_sub(e[k], e[k - 1]))
            n = (-t[1], t[0])
            if k == 1:
                sgn = 1 if (probe[0] - K[0]) * n[0] + (probe[1] - K[1]) * n[1] > 0 else -1
            n = (n[0] * sgn, n[1] * sgn)
            # The center sits CORNER_CLEAR past r from each edge: the drawn
            # edges are cubic approximations of the true curves (off by up to
            # about 0.1 unit), and a circle that cut into them would meet
            # them at an angle instead of on a tangent.
            out.append((e[k][0] + n[0] * (r + CORNER_CLEAR), e[k][1] + n[1] * (r + CORNER_CLEAR)))
            # The piece reaches 1.5 units into the ink, so it overlaps the
            # edge it fills against and leaves no hairline after the union.
            foot.append((e[k][0] - n[0] * 1.5, e[k][1] - n[1] * 1.5))
        return out, foot
    # A corner too tight for r inside the given edges gets a smaller radius.
    for _ in range(12):
        oa, fa = offset(ea, eb)
        ob, fb = offset(eb, ea)
        hit = _poly_cross(oa, ob)
        if hit is not None:
            break
        r *= 0.9
    else:
        raise SystemExit("corner_fill: no radius fits the corner")
    O, ia, ib = hit
    # Refine: the offset edges are crossed again on a 40 times finer sampling
    # near the first crossing, so the circle touches both edges to within a
    # few hundredths of a unit and meets them with no angle.
    def dense(pts, k):
        seg = pts[max(0, k - 3):k + 4]
        out = []
        for a, b in zip(seg, seg[1:]):
            out.extend((a[0] + (b[0] - a[0]) * t / 40, a[1] + (b[1] - a[1]) * t / 40) for t in range(40))
        return out + [seg[-1]]
    fine = _poly_cross(dense(oa, ia), dense(ob, ib))
    if fine:
        O = fine[0]

    def foot(e):
        best = None
        for k in range(len(e) - 1):
            a, b = e[k], e[k + 1]
            d = _v_sub(b, a)
            L2 = d[0] * d[0] + d[1] * d[1] or 1e-12
            t = max(0.0, min(1.0, ((O[0] - a[0]) * d[0] + (O[1] - a[1]) * d[1]) / L2))
            q = (a[0] + t * d[0], a[1] + t * d[1])
            dist = math.hypot(q[0] - O[0], q[1] - O[1])
            if best is None or dist < best[0]:
                best = (dist, k, q)
        return best
    _, ka, TA = foot(ea)
    _, kb, TB = foot(eb)
    # The piece follows each edge from the tangent point to the corner,
    # 1.5 units inside the ink, so it overlaps the edge and leaves no hairline.
    def inset(e, k, T, other):
        pts = [T] + e[1:k + 1][::-1]
        probe = other[min(len(other) - 1, max(2, len(other) // 6))]
        out = []
        for q in pts:
            out.append(q)
        t = _v_unit(_v_sub(e[1], e[0]))
        n = (-t[1], t[0])
        sgn = -1 if (probe[0] - K[0]) * n[0] + (probe[1] - K[1]) * n[1] > 0 else 1
        return [(q[0] + n[0] * 1.5 * sgn, q[1] + n[1] * 1.5 * sgn) for q in out]
    fa = inset(ea, ka, TA, eb)
    fb = inset(eb, kb, TB, ea)
    ia, ib = len(fa) - 1, len(fb) - 1
    bis = _v_unit(_v_sub(O, K))
    Kin = (K[0] - bis[0] * 3, K[1] - bis[1] * 3)
    poly = [O, TA] + fa + [Kin] + fb[::-1] + [TB]
    p = pathops.Path()
    p.moveTo(*poly[0])
    for q in poly[1:]:
        p.lineTo(*q)
    p.close()
    return minus(union([p]), ellipse(O[0], O[1], r, r)), TA, TB


CORNER_CLEAR = 0.0


def ell_edge(cx, cy, rx, ry, a0, a1, n=400):
    """Dense points on an ellipse from angle a0 to a1 (degrees), taken from
    the same quarter cubics that ring() and ellipse() draw, so a fillet that
    touches these points touches the drawn outline and not the true ellipse
    (they differ by up to about 0.1 unit)."""
    h = math.pi / 2
    lo, hi = sorted((math.radians(a0), math.radians(a1)))
    pts = []
    for k in range(math.floor(lo / h), math.ceil(hi / h)):
        t0, t1 = k * h, (k + 1) * h
        kk = 4 / 3 * math.tan(h / 4)
        x0, y0 = _pt(cx, cy, rx, ry, t0)
        x3, y3 = _pt(cx, cy, rx, ry, t1)
        d0 = (-rx * math.sin(t0), ry * math.cos(t0))
        d3 = (-rx * math.sin(t1), ry * math.cos(t1))
        for q in bez_pts((x0, y0), (x0 + kk * d0[0], y0 + kk * d0[1]),
                         (x3 - kk * d3[0], y3 - kk * d3[1]), (x3, y3), n):
            t = math.atan2((q[1] - cy) / ry, (q[0] - cx) / rx)
            while t < lo - 1e-9:
                t += 2 * math.pi
            while t > lo + 2 * math.pi:
                t -= 2 * math.pi
            if lo - 1e-9 <= t <= hi + 1e-9:
                pts.append((t, q))
    pts.sort()
    out = [q for _, q in pts]
    return out if a0 <= a1 else out[::-1]


def line_edge(p, q, n=200):
    return [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1)]


def hwidth(xa, ya, xb, yb, w):
    """Horizontal width of a slanted stroke of perpendicular width w."""
    return w * math.hypot(xb - xa, yb - ya) / abs(yb - ya)


def ell_pts(cx, cy, rx, ry, a0, a1, n=None):
    """Centerline points on an ellipse from angle a0 to a1 (degrees)."""
    n = n or max(8, int(abs(a1 - a0) / 3))
    return [_pt(cx, cy, rx, ry, math.radians(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def bez_pts(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def pen_width(wv, wh):
    """Stroke width as a function of direction: wv for vertical travel, wh for horizontal."""
    def f(dx, dy):
        L = math.hypot(dx, dy) or 1
        return math.hypot(wh * dx / L, wv * dy / L)
    return f


def _v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def _v_unit(v):
    L = math.hypot(*v) or 1.0
    return (v[0] / L, v[1] / L)


def _bez_at(b, t):
    s = 1 - t
    return (s ** 3 * b[0][0] + 3 * s * s * t * b[1][0] + 3 * s * t * t * b[2][0] + t ** 3 * b[3][0],
            s ** 3 * b[0][1] + 3 * s * s * t * b[1][1] + 3 * s * t * t * b[2][1] + t ** 3 * b[3][1])


def _bez_d1(b, t):
    s = 1 - t
    return (3 * s * s * (b[1][0] - b[0][0]) + 6 * s * t * (b[2][0] - b[1][0]) + 3 * t * t * (b[3][0] - b[2][0]),
            3 * s * s * (b[1][1] - b[0][1]) + 6 * s * t * (b[2][1] - b[1][1]) + 3 * t * t * (b[3][1] - b[2][1]))


def _bez_d2(b, t):
    return (6 * (1 - t) * (b[2][0] - 2 * b[1][0] + b[0][0]) + 6 * t * (b[3][0] - 2 * b[2][0] + b[1][0]),
            6 * (1 - t) * (b[2][1] - 2 * b[1][1] + b[0][1]) + 6 * t * (b[3][1] - 2 * b[2][1] + b[1][1]))


def _fit_bezier(d, u, t1, t2):
    """Least-squares cubic through points d at parameters u with end tangents t1, t2."""
    p0, p3 = d[0], d[-1]
    c00 = c01 = c11 = x0 = x1 = 0.0
    for p, t in zip(d, u):
        s = 1 - t
        b0, b1, b2, b3 = s ** 3, 3 * s * s * t, 3 * s * t * t, t ** 3
        a0 = (t1[0] * b1, t1[1] * b1)
        a1 = (t2[0] * b2, t2[1] * b2)
        c00 += a0[0] * a0[0] + a0[1] * a0[1]
        c01 += a0[0] * a1[0] + a0[1] * a1[1]
        c11 += a1[0] * a1[0] + a1[1] * a1[1]
        tx = p[0] - (p0[0] * (b0 + b1) + p3[0] * (b2 + b3))
        ty = p[1] - (p0[1] * (b0 + b1) + p3[1] * (b2 + b3))
        x0 += a0[0] * tx + a0[1] * ty
        x1 += a1[0] * tx + a1[1] * ty
    det = c00 * c11 - c01 * c01
    seg_len = math.hypot(*_v_sub(p3, p0))
    al1 = al2 = 0.0
    if abs(det) > 1e-12:
        al1 = (x0 * c11 - x1 * c01) / det
        al2 = (c00 * x1 - c01 * x0) / det
    if al1 < 1e-6 * seg_len or al2 < 1e-6 * seg_len:
        al1 = al2 = seg_len / 3
    return (p0, (p0[0] + t1[0] * al1, p0[1] + t1[1] * al1),
            (p3[0] + t2[0] * al2, p3[1] + t2[1] * al2), p3)


def _fit_run(d, t1, t2, tol):
    """Fit cubics to a smooth run of points (Schneider's method)."""
    if len(d) == 2:
        dist = math.hypot(*_v_sub(d[1], d[0])) / 3
        return [(d[0], (d[0][0] + t1[0] * dist, d[0][1] + t1[1] * dist),
                 (d[1][0] + t2[0] * dist, d[1][1] + t2[1] * dist), d[1])]
    u = [0.0]
    for i in range(1, len(d)):
        u.append(u[-1] + math.hypot(*_v_sub(d[i], d[i - 1])))
    u = [x / (u[-1] or 1) for x in u]

    def max_err(b, u):
        worst, idx = 0.0, len(d) // 2
        for i in range(1, len(d) - 1):
            q = _bez_at(b, u[i])
            e = math.hypot(q[0] - d[i][0], q[1] - d[i][1])
            if e > worst:
                worst, idx = e, i
        return worst, idx

    b = _fit_bezier(d, u, t1, t2)
    err, split = max_err(b, u)
    if err < tol:
        return [b]
    if err < tol * 6:
        for _ in range(12):
            nu = []
            for p, t in zip(d, u):
                q, q1, q2 = _bez_at(b, t), _bez_d1(b, t), _bez_d2(b, t)
                num = (q[0] - p[0]) * q1[0] + (q[1] - p[1]) * q1[1]
                den = q1[0] ** 2 + q1[1] ** 2 + (q[0] - p[0]) * q2[0] + (q[1] - p[1]) * q2[1]
                nu.append(min(1.0, max(0.0, t - num / den)) if den else t)
            u = nu
            b = _fit_bezier(d, u, t1, t2)
            err, split = max_err(b, u)
            if err < tol:
                return [b]
    tc = _v_unit(_v_sub(d[split - 1], d[split + 1]))
    return (_fit_run(d[:split + 1], t1, tc, tol) +
            _fit_run(d[split:], (-tc[0], -tc[1]), t2, tol))


def fit_curve(pts, tol=0.6, corner=35, smooth=(), single=False):
    """Cubic segments through a sampled polyline. Turns sharper than `corner`
    degrees stay corners; everything else becomes smooth curves. smooth:
    points where the fit must break but stay smooth (the end of a straight
    part): the run after the break starts on the tangent the run before it
    ends with. single: each run is one cubic (see stroke(fixed=True))."""
    # Variable build: no point closer than FIT_MIN_STEP to the one before.
    # A fold on the inside of a tight bend (Bold s) leaves a one-unit jog
    # between two offset points; without the union that cleans it up in
    # the static build, it would stay as a notch.
    keep = [pts[0]]
    for p in pts[1:-1]:
        if math.hypot(*_v_sub(p, keep[-1])) > FIT_MIN_STEP:
            keep.append(p)
    if len(pts) > 1:
        if len(keep) > 1 and math.hypot(*_v_sub(pts[-1], keep[-1])) <= FIT_MIN_STEP:
            keep[-1] = pts[-1]
        else:
            keep.append(pts[-1])
    pts = keep
    if len(pts) < 2:
        return []
    cut = [0]
    for i in range(1, len(pts) - 1):
        a = _v_unit(_v_sub(pts[i], pts[i - 1]))
        b = _v_unit(_v_sub(pts[i + 1], pts[i]))
        if a[0] * b[0] + a[1] * b[1] < math.cos(math.radians(corner)):
            cut.append(i)
    soft = set()
    for q in smooth:
        k = min(range(1, len(pts) - 1), key=lambda i: math.hypot(*_v_sub(pts[i], q)), default=None)
        if k is not None and k not in cut:
            soft.add(k)
    cut = sorted(set(cut) | soft)
    cut.append(len(pts) - 1)
    out = []
    carry = None
    for i0, i1 in zip(cut, cut[1:]):
        run = pts[i0:i1 + 1]
        t1 = carry if (i0 in soft and carry) else _v_unit(_v_sub(run[1], run[0]))
        t2 = _v_unit(_v_sub(run[-2], run[-1]))
        if single:
            # Single cubics: at a smooth break both runs take the central
            # difference there, which is much nearer the true tangent than a
            # chord on the inside of a tight bend.
            if i0 in soft:
                t1 = _v_unit(_v_sub(pts[i0 + 1], pts[i0 - 1]))
            if i1 in soft:
                t2 = _v_unit(_v_sub(pts[i1 - 1], pts[i1 + 1]))
        out.extend(_fit_single(run, t1, t2) if single else _g1(_fit_run(run, t1, t2, tol)))
        carry = (-t2[0], -t2[1])
    return out


FIT_ERR = []   # variable build: (largest error, run length) of each single-cubic run, for checks


def _fit_single(d, t1, t2):
    """One cubic through a smooth run of points with end tangents t1, t2:
    least squares, with Newton steps on the parameters (as in _fit_run)."""
    if len(d) == 2:
        return _fit_run(d, t1, t2, 1.0)
    u = [0.0]
    for i in range(1, len(d)):
        u.append(u[-1] + math.hypot(*_v_sub(d[i], d[i - 1])))
    u = [x / (u[-1] or 1) for x in u]

    def err(b, u):
        return max(math.hypot(*_v_sub(_bez_at(b, t), p)) for p, t in zip(d[1:-1], u[1:-1]))
    b = _fit_bezier(d, u, t1, t2)
    best = (err(b, u), b)
    for _ in range(30):
        nu = []
        for p, t in zip(d, u):
            q, q1, q2 = _bez_at(b, t), _bez_d1(b, t), _bez_d2(b, t)
            num = (q[0] - p[0]) * q1[0] + (q[1] - p[1]) * q1[1]
            den = q1[0] ** 2 + q1[1] ** 2 + (q[0] - p[0]) * q2[0] + (q[1] - p[1]) * q2[1]
            nu.append(min(1.0, max(0.0, t - num / den)) if den else t)
        u = nu
        b = _fit_bezier(d, u, t1, t2)
        e = err(b, u)
        if e < best[0]:
            best = (e, b)
    FIT_ERR.append((round(best[0], 2), len(d)))
    return [best[1]]


FIT_MIN_STEP = 3.0   # variable build: least distance between fitted offset points


def _g1(segs):
    """Force equal tangents where two fitted cubics of one smooth run join: both
    handles at the join take the mean direction and keep their lengths. (The
    fit already makes them nearly equal; this makes it exact.) Rounding to
    whole font units later is handled by smooth_joins()."""
    segs = [list(b) for b in segs]
    for a, b in zip(segs, segs[1:]):
        p = a[3]
        din, dout = _v_sub(p, a[2]), _v_sub(b[1], p)
        Lin, Lout = math.hypot(*din), math.hypot(*dout)
        if Lin < 1e-9 or Lout < 1e-9:
            continue
        u = _v_unit((din[0] / Lin + dout[0] / Lout, din[1] / Lin + dout[1] / Lout))
        a[2] = (p[0] - u[0] * Lin, p[1] - u[1] * Lin)
        b[1] = (p[0] + u[0] * Lout, p[1] + u[1] * Lout)
    return [tuple(b) for b in segs]


def _draw_cubics(p, segs):
    for b in segs:
        p.cubicTo(b[1][0], b[1][1], b[2][0], b[2][1], b[3][0], b[3][1])


def _untangle(side, center, win=4, with_index=False):
    """Offset side of a stroke, without the small loops it forms where the
    centerline bends tighter than half the stroke width. Points where the side
    runs backward against the centerline are dropped, and the side is then
    smoothed a few points either way of each drop, so the inside of a tight
    bend is a smooth curve and not the corner a boolean union would leave."""
    n = len(side)
    keep = [True] * n
    for i in range(1, n - 1):
        a, b = _v_sub(side[i + 1], side[i - 1]), _v_sub(center[i + 1], center[i - 1])
        La, Lb = math.hypot(*a), math.hypot(*b)
        if La < 1e-9 or (a[0] * b[0] + a[1] * b[1]) < 0.35 * La * Lb:
            keep[i] = False
    if all(keep):
        return (side, list(range(n))) if with_index else side
    near = set()
    for i in range(n):
        if not keep[i]:
            near.update(range(max(1, i - win * 2), min(n - 1, i + win * 2 + 1)))
    pts = [side[i] for i in range(n) if keep[i]]
    idx = [i for i in range(n) if keep[i]]
    out = list(pts)
    for _ in range(3):
        src = list(out)
        for k in range(1, len(src) - 1):
            if idx[k] in near:
                lo, hi = max(0, k - win), min(len(src) - 1, k + win)
                wsum = xs = ys = 0.0
                for j in range(lo, hi + 1):
                    w = win + 1 - abs(j - k)
                    wsum += w; xs += w * src[j][0]; ys += w * src[j][1]
                out[k] = (xs / wsum, ys / wsum)
    return (out, idx) if with_index else out


def stroke(pts, width, caps=False, smooth=(), fixed=False):
    """Stroke a sampled centerline. width is a number, a list (one per point),
    or a function of the travel direction (dx, dy). caps adds round ends.
    Both offset sides are fitted with cubic curves, so the outline is smooth
    and carries about as many points as a drawn ellipse.
    fixed (variable build): each run between the smooth break points is one
    cubic, with no further split. Both masters then have the same segments,
    split at the same places on the centerline, so the middle weights
    interpolate without bumps. The caller sets the break points."""
    keep = [i for i, p in enumerate(pts) if i == 0 or math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 0.01]
    if isinstance(width, (list, tuple)):
        width = [width[i] for i in keep]
    if fixed:
        smooth = sorted({min(range(len(keep)), key=lambda k: abs(keep[k] - i)) for i in smooth})
    pts = [pts[i] for i in keep]
    n = len(pts)
    left, right, ws = [], [], []
    for i in range(n):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        if callable(width):
            w = width(dx, dy)
        elif isinstance(width, (list, tuple)):
            w = width[i]
        else:
            w = width
        ws.append(w)
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        left.append((pts[i][0] + nx, pts[i][1] + ny))
        right.append((pts[i][0] - nx, pts[i][1] - ny))
    if fixed:
        # The break points follow the centerline index through _untangle(),
        # which may drop points on the inside of a tight bend.
        (left, il), (right, ir) = _untangle(left, pts, with_index=True), _untangle(right, pts, with_index=True)
        near = lambda side, idx, i: side[min(range(len(idx)), key=lambda k: abs(idx[k] - i))]
        sm_l = [near(left, il, i) for i in smooth]
        sm_r = [near(right, ir, i) for i in smooth]
    else:
        left, right = _untangle(left, pts), _untangle(right, pts)
        # smooth: centerline indices where the fit breaks smoothly (see fit_curve)
        sm_l = [left[i] for i in smooth if len(left) == n]
        sm_r = [right[i] for i in smooth if len(right) == n]
    single = fixed
    p = newpath()
    p.moveTo(*left[0])
    _draw_cubics(p, fit_curve(left, smooth=sm_l, single=single))
    if caps:
        d = _v_sub(pts[-1], pts[-2])
        a = math.atan2(d[1], d[0])
        _arc_to(p, pts[-1][0], pts[-1][1], ws[-1] / 2, ws[-1] / 2, a + math.pi / 2, a - math.pi / 2)
    else:
        p.lineTo(*right[-1])
    _draw_cubics(p, fit_curve(right[::-1], smooth=sm_r, single=single))
    if caps:
        d = _v_sub(pts[1], pts[0])
        a = math.atan2(d[1], d[0])
        _arc_to(p, pts[0][0], pts[0][1], ws[0] / 2, ws[0] / 2, a - math.pi / 2, a - 3 * math.pi / 2)
    p.close()
    return union([p])


def tapered(x0, y0, x1, y1, w0, w1):
    """Straight stroke with round ends whose width runs from w0 to w1: the hull
    of two circles, drawn as two arcs and two tangent lines. Each end arc is
    three equal cubics at every weight, so the masters split the ends at the
    same places and the middle weights have no kinks there. (Split at the
    extremes, an end that grows past a quarter turn at one weight gets an
    extra cubic at that weight only.)"""
    r0, r1 = w0 / 2, w1 / 2
    d = math.hypot(x1 - x0, y1 - y0)
    phi = math.atan2(y1 - y0, x1 - x0)
    beta = math.acos(max(-1.0, min(1.0, (r0 - r1) / d)))
    p = newpath()
    p.moveTo(*_pt(x0, y0, r0, r0, phi + beta))
    p.lineTo(*_pt(x1, y1, r1, r1, phi + beta))
    _arc_seg(p, x1, y1, r1, r1, phi + beta, phi - beta, pieces=3)
    p.lineTo(*_pt(x0, y0, r0, r0, phi - beta))
    _arc_seg(p, x0, y0, r0, r0, phi - beta, phi + beta - 2 * math.pi, pieces=3)
    p.close()
    return union([p])


def ell_y(cx, cy, rx, ry, x, upper=True):
    """y on an ellipse at x (upper or lower half). None if x is outside."""
    u = (x - cx) / rx
    if abs(u) > 1:
        return None
    v = ry * math.sqrt(1 - u * u)
    return cy + v if upper else cy - v


# --------------------------------------------------------------------------
# Parameters
# --------------------------------------------------------------------------

def wt(P, reg, bold):
    """A value that runs from its Regular value (P.t = 0) to its Bold value
    (P.t = 1). The variable masters are P.t = 0 (wght 400) and P.t = 1 (wght
    700). At P.t = 0 the result is the Regular value exactly."""
    return reg + (bold - reg) * P.t


# The sets. Every value that differs between the sets is written out for each
# set, so no set takes a value from another set by default. params() reads
# nothing else by set name.
#   sv sh sb    stem, horizontal stroke, and bar thickness at Regular
#   st sl       serif thickness and serif length at Regular
#   sr fil      serif corner radius and the fillet between serif and stem
#   co cn       counter of o and counter of n at Regular
#   S           side bearing unit of the punctuation and the signs
#   sbn         white between the stem of n and the advance edge (Tracy)
#   space       word space
#   figw        tabular figure advance at Regular and at Bold
#   exit        True: a d h i m n u end in exit strokes. False: foot serifs.
#   t_rise      height of t above the x-height
#   forms       font glyph name -> drawing (DRAWINGS), for the glyphs whose
#               drawing differs by set. U+0061 is always the glyph "a",
#               U+0067 the glyph "g", and U+00E6 the glyph "ae". A name with
#               a suffix is an alternate that only a stylistic set reaches.
#   features    the stylistic sets: (tag, name, letters). Each letter and
#               every accented form of it is swapped for its glyph with the
#               tag as suffix.
# Letterwell Primary Book is Letterwell Primary with the two-story a as the
# default a (and in ae). Letterwell Reader, for grades 3 to 5, has the Primary
# strokes and serifs, the two-story a and g, foot serifs in place of exit
# strokes, tighter spacing, a shorter t, and narrower figures.
SETS = {
    "Infant": dict(
        sv=86, sh=74, sb=72, st=42, sl=44, sr=12, fil=22, co=290, cn=226,
        S=84, sbn=84, space=320, figw=(540, 620), exit=False, t_rise=190,
        forms={"a": "a", "a.ss01": "a.book", "g": "g", "ae": "ae"},
        features=[("ss01", "Book-style a", ["a"])]),
    "Primary": dict(
        sv=80, sh=66, sb=66, st=38, sl=46, sr=5, fil=16, co=282, cn=220,
        S=68, sbn=73, space=310, figw=(520, 620), exit=True, t_rise=190,
        forms={"a": "a", "a.ss01": "a.book", "g": "g", "ae": "ae"},
        features=[("ss01", "Book-style a", ["a"])]),
    "Primary Book": dict(
        sv=80, sh=66, sb=66, st=38, sl=46, sr=5, fil=16, co=282, cn=220,
        S=68, sbn=73, space=310, figw=(520, 620), exit=True, t_rise=190,
        forms={"a": "a.book", "a.ss03": "a", "g": "g", "g.ss02": "g.book",
               "ae": "ae.book", "ae.ss03": "ae"},
        features=[("ss02", "Book-style g", ["g"]),
                  ("ss03", "Single-story a", ["a", "ae"])]),
    "Reader": dict(
        sv=80, sh=66, sb=66, st=38, sl=46, sr=5, fil=16, co=282, cn=220,
        S=60, sbn=64, space=280, figw=(500, 600), exit=False, t_rise=150,
        forms={"a": "a.book", "a.ss03": "a", "g": "g.book", "g.ss03": "g",
               "ae": "ae.book", "ae.ss03": "ae"},
        features=[("ss03", "Single-story a and g", ["a", "g", "ae"])]),
}
# The book-style g (ss02) is not added to Infant and Primary: a new glyph and
# a new feature would change their glyph order, GSUB, and GPOS, and both
# families stay as released in 1.100. To add it, give them the forms entry
# "g.ss02": "g.book" and the feature ("ss02", "Book-style g", ["g"]).


def set_of(file_name):
    """The set of a font file, from its name: LetterwellPrimaryBookSpaced-Bold.ttf
    is "Primary Book". The longest set name that fits wins."""
    stem = os.path.basename(file_name)
    hits = [s for s in SETS if stem.startswith(FAMILY + s.replace(" ", ""))]
    if not hits:
        raise SystemExit("no set for " + file_name)
    return max(hits, key=len)


def params(set_name, weight):
    """weight: "Regular", "Bold", or (variable build) a number t from 0 to 1."""
    if isinstance(weight, str):
        t = 1.0 if weight == "Bold" else 0.0
    else:
        t, weight = float(weight), ("Bold" if weight >= 1 else "Regular")
    P = SimpleNamespace(set_name=set_name, weight=weight, t=t,
                        xh=480, cap=700, asc=760, desc=-240, o=12)
    SET = SETS[set_name]
    d = {k: SET[k] for k in ("sv", "sh", "sb", "st", "sl", "sr", "fil", "co", "cn", "S", "exit", "space")}
    d["figw"], figw_bold = SET["figw"]
    sv_regular, sh_regular, figw_regular = d["sv"], d["sh"], d["figw"]
    # Every weight from one formula: each Bold factor scales in from 1 at
    # t = 0. Primary keeps its exit strokes at every weight.
    k = lambda f: 1 + (f - 1) * t
    # The stem, the horizontal stroke, and the counters are whole units at
    # both masters (t = 0 and t = 1): the Bold value is rounded, and the
    # weights between run on the straight line between the two. A stem is then
    # the same number of units wide wherever it stands, and a shape that two
    # letters share (an arch, a bowl, a turn) rounds to the same points in
    # both, also when one is the other turned over or moved along by a stem
    # and a counter (u on n, the second arch of m).
    w = lambda v, f: v + (round(v * f) - v) * t
    ow0, ow1 = 2 * d["sv"] + d["co"], 2 * round(d["sv"] * 1.52) + round(d["co"] * 0.86)
    d.update(sv=w(d["sv"], 1.52), sh=w(d["sh"], 1.42), sb=d["sb"] * k(1.45),
             st=d["st"] * k(1.28), sl=d["sl"] * k(1.15), fil=d["fil"] * k(1.2), co=w(d["co"], 0.86),
             cn=w(d["cn"], 0.84), figw=d["figw"] + (figw_bold - d["figw"]) * t)
    P.svr, P.shr = sv_regular, sh_regular
    P.svb = round(sv_regular * 1.52)     # the Bold stem (see su())
    P.figw0, P.figw1 = figw_regular, figw_bold
    P.plain_foot = False     # see ogonek_base()
    P.cap_grow = (d["sv"] - P.svr) * CAP_BOLD_GROW
    for k, v in d.items():
        setattr(P, k, v)
    # Measured spacing (Tracy method by area). sbn is the white between the n stem
    # and the advance edge. Infant is about 15 percent looser than Primary,
    # and Reader about 12 percent tighter.
    P.sbn = SET["sbn"]
    P.cap_k = 1.22       # H stem white relative to n
    P.round_k = 0.74     # o white at its extremes, relative to the n stem white
    P.depth = 0.20       # depth limit of the white area, fraction of the band height
    P.arch_k = 0.96
    P.bold = weight == "Bold"
    P.aperture = wt(P, 4, 14)          # degrees added to round-letter openings
    P.ow = 2 * P.sv + P.co            # width unit for the round and diagonal letters
    # One round: o, c, e and the bowls of a b d g p q have the same outer
    # ellipse (outer width P.rw), so the letters lie on each other exactly
    # where they share a curve. o, c and e also share the counter. The
    # counter of a bowl is wider toward its stem (BOWL_JOIN, see bowl()).
    # The width is a whole unit at both masters, so the stem of a d g q
    # stands on whole units as the stem of n does.
    P.rw0, P.rw1 = round(ow0 * ROUND_W), round(ow1 * ROUND_W)   # the round at the two masters
    P.rw = round(ow0 * ROUND_W) + (round(ow1 * ROUND_W) - round(ow0 * ROUND_W)) * t
    P.bw = P.rw                       # bowl width for a b d g p q: the o
    P.nw = 2 * P.sv + P.cn            # outer width of n
    P.turn_r = rad(P, TURN_R)
    P.dot_r = P.sv * 0.62
    P.dot_gap = P.sv * 0.95
    P.mark_gap = 64
    P.t_rise = SET["t_rise"]
    P.forms = dict(SET["forms"])
    P.features = [(tag, label, list(letters)) for tag, label, letters in SET["features"]]
    P.side = {"s": P.S, "r": P.S * 0.64, "o": P.S * 0.5, "x": P.S * 0.5,
              "d": P.S * 0.25, "p": P.S * 0.6, "z": 0}
    return P


def su(P, k):
    """k stem widths as a distance that is a whole unit at both masters (see
    params()). A stem that stands this far from the origin has its edges on
    whole units, so what it carries (a serif, a turn) rounds to the same
    points as on a stem that starts at 0."""
    a, b = round(k * P.svr), round(k * P.svb)
    return a + (b - a) * P.t


def rad(P, mult):
    """Curve radius that grows more slowly than the stem, so bold counters stay open."""
    return mult * P.svr + (P.sv - P.svr) * 0.6


def cw(P, w, stems):
    """Capital width. Bold capitals grow by CAP_BOLD_GROW of the extra stem
    weight for each vertical stroke (stems), so their counters do not close
    up and their measured advances are their own, not those of Regular."""
    return w + stems * P.cap_grow


CAP_BOLD_GROW = 0.5
CAP_ROUND_W = 0.95   # outer width of O, Q, C and G, share of their height: one round for the four


def cap_round_w(P):
    """Outer width of the capital round. O, Q, C and G are the same ellipse,
    so they lie on each other exactly where they share a curve."""
    return cw(P, (P.cap + 2 * P.o) * CAP_ROUND_W, 2)


# --------------------------------------------------------------------------
# Glyph builder
# --------------------------------------------------------------------------

class Glyph:
    def __init__(self, P):
        self.P = P
        self.parts = []
        self.lref = self.rref = None
        self.ls = self.rs = "r"
        self.adv = None        # explicit advance (spaces)
        self.ax = None         # x of the top mark anchor
        self.tab = False       # tabular figure: center in figure width
        self.zero = False      # zero-width combining mark
        self.center_bounds = None
        self.flicked = False   # right stem ends in an exit stroke
        self.overhang = False  # descender may reach under a neighbor (q)
        self.band = None       # "x" or "c": letter spaced by measurement in that band
        self.bx = None         # x of the bottom mark anchor
        self.base = None       # composites: name of the base glyph
        self.mark_paths = []
        self.has_top = False
        self.stack_top = None
        self.name = None
        self._path = None

    def add(self, *ps):
        self.parts.extend(ps)

    def addc(self, p, y0, y1, x0=-5000, x1=5000):
        self.parts.append(clip(p, y0, y1, x0, x1))

    def path(self):
        if self._path is None:
            self._path = vcat([vnorm(q) for q in self.parts])
        return self._path

    # -- strokes ------------------------------------------------------------
    def stem(self, x, y0, y1, top=None, bot=None, w=None, et=None, eb=None, th=None):
        w = self.P.sv if w is None else w
        self.add(rect(x - w / 2, y0, x + w / 2, y1))
        if top:
            self.serif(x, y1, top, w, et, th, at_top=True)
        if bot:
            self.serif(x, y0, bot, w, eb, th, at_top=False)

    def serif(self, x, y, side, w=None, ext=None, th=None, at_top=False):
        P = self.P
        w = P.sv if w is None else w
        t = P.st if th is None else th
        e = P.sl if ext is None else ext
        el, er = e if isinstance(e, tuple) else (e, e)
        if side not in ("L", "B"):
            el = 0
        if side not in ("R", "B"):
            er = 0
        y0, y1 = (y - t, y) if at_top else (y, y + t)
        self.add(rrect(x - w / 2 - el, y0, x + w / 2 + er, y1, P.sr))
        f = P.fil
        face, dy = (y0, -1) if at_top else (y1, 1)
        if f > 0:
            if el >= f:
                self.add(fillet(x - w / 2, face, f, -1, dy))
            if er >= f:
                self.add(fillet(x + w / 2, face, f, 1, dy))

    def slab(self, x, y, hw, ext, top=True):
        """Serif slab centered on the end of a slanted stroke."""
        P = self.P
        y0, y1 = (y - P.st, y) if top else (y, y + P.st)
        self.add(rrect(x - hw / 2 - ext, y0, x + hw / 2 + ext, y1, P.sr))

    def turn(self, x, ybot, w=None, R=None, lift=None):
        """The turn at the foot of a stem. The exit strokes of Primary and
        the foot of t are this one shape. The tail of q is drawn the same
        way with its own radius and lift (Q_TAIL_R, Q_TAIL_LIFT), so it is
        longer. The stem centered on x turns right, as a pencil does at the
        end of a manuscript letter before a cursive join.

        The turn is drawn from ellipse arcs, the way a bowl is: the pen is w
        on the sides and P.sh at the bottom, so the stroke keeps one thickness
        and never thins. The centerline turns on one circle of radius R
        (default P.turn_r, TURN_R of a counter radius) from 180 degrees
        through 270 (the bottom) and on by lift degrees (default TURN_LIFT),
        so the tip rises. The end is cut square to the stroke (term_cut):
        blunt, with no point. The lowest ink sits at ybot.

        The outline has the same pieces at every weight, so the masters match
        point for point: the outer edge is one arc from 180 to 270 and one for
        the lift, and the inner edge is one arc from 180 to the end.

        Returns the height where the turn starts (the stem above it ends
        there) and the horizontal reach of the tip past the stem's right
        edge."""
        P = self.P
        w = P.sv if w is None else w
        sh = P.sh
        R = P.turn_r if R is None else R
        lift = TURN_LIFT if lift is None else lift
        h = math.pi / 2
        cx, cy = x + R, ybot + R + sh / 2
        to, ti = term_cut(cx, cy, R, R, w, sh, 3 * h + math.radians(lift))
        ox, oy, ix, iy = R + w / 2, R + sh / 2, R - w / 2, R - sh / 2
        p = VPath()
        p.moveTo(*_pt(cx, cy, ox, oy, 2 * h))
        _arc_seg(p, cx, cy, ox, oy, 2 * h, 3 * h, pieces=1)
        _arc_seg(p, cx, cy, ox, oy, 3 * h, to, pieces=1)
        p.lineTo(*_pt(cx, cy, ix, iy, ti))
        _arc_seg(p, cx, cy, ix, iy, ti, 2 * h, pieces=1)
        p.close()
        self.add(p)
        # The lower corner of the end cut is the rightmost point.
        tip_x = max(_pt(cx, cy, ox, oy, to)[0], _pt(cx, cy, ix, iy, ti)[0])
        # Shortest control arm of the three arcs, for the checks.
        arm = lambda r, a0, a1: 4 / 3 * math.tan(abs(a1 - a0) / 4) * r
        self.turn_arm = min(arm(min(ox, oy), 3 * h, to), arm(min(ix, iy), ti, 2 * h))
        return cy, tip_x - (x + w / 2)

    def flick(self, x, ytop, w=None):
        """Stem that ends in an exit stroke: the turn (turn()) with its lowest
        ink at -P.o / 2, the overshoot of the u cup. Spacing uses only
        FLICK_OPTIC of the reach (optical_path)."""
        P = self.P
        w = P.sv if w is None else w
        cy, reach = self.turn(x, -P.o / 2, w)
        if ytop > cy:
            self.add(rect(x - w / 2, cy, x + w / 2, ytop))
        self.flicked = True
        self.flick_reach = reach
        self.flick_xref = x + w / 2 + FLICK_OPTIC * reach

    def bowl(self, xl, xr, y0=None, y1=None, join=None):
        """Round bowl: a ring, pen P.sv on the sides and P.sh at top and
        bottom. join='l' or 'r' names the side that meets a stem.

        Without join the ring is the o. With join (the bowl of a b d g p q)
        the outer edge is still the o oval, and it runs unchanged into the
        side of the stem. The counter is wider than the counter of o by
        BOWL_JOIN of the stem, all of it toward the stem, as in 1.000. The
        side away from the stem keeps the full pen. Toward the
        stem the bowl gets thinner, and the counter runs past the stem edge
        into the stem, so it meets that edge at two corners and not on a
        tangent. This is the one place where the junction rule of arch()
        does not hold: the join stays open and crisp in Bold and at large
        sizes."""
        P = self.P
        y0 = -P.o if y0 is None else y0
        y1 = P.xh + P.o if y1 is None else y1
        cx, cy = (xl + xr) / 2, (y0 + y1) / 2
        rx, ry = (xr - xl - P.sv) / 2, (y1 - y0 - P.sh) / 2
        if join:
            # The outer edge is the o oval. The counter is widened by
            # BOWL_JOIN of the stem toward the stem, so the bowl thins where
            # it enters the stem and the counter meets the stem edge at two
            # corners.
            d = P.sv * BOWL_JOIN * (1 if join == "r" else -1)
            p = newpath()
            _ellipse_into(p, cx, cy, rx + P.sv / 2, ry + P.sh / 2, True)
            _ellipse_into(p, cx + d / 2, cy, rx - P.sv / 2 + abs(d) / 2, ry - P.sh / 2, False)
            self.add(p)
        else:
            self.add(ring(cx, cy, rx, ry, P.sv, P.sh))
        return cx, cy, rx, ry

    def beak(self, x, y, side, up, w=None):
        """Short vertical serif on the end of a horizontal arm. x is the arm end,
        y the outer edge of the arm, side 'r' or 'l' is the end, up=True for an
        arm on the baseline. w is the beak width (default P.st)."""
        P = self.P
        w = P.st if w is None else w
        h = P.sb + P.sl * 0.6
        x0, x1 = (x - w, x) if side == "r" else (x, x + w)
        y0, y1 = (y, y + h) if up else (y - h, y)
        self.add(rrect(x0, y0, x1, y1, P.sr))

    def arch(self, xl, xr, ytop, w=None, end=0):
        """Arch from the stem centered on xl to the stem centered on xr: half
        an ellipse, pen w on the sides and P.sh at the crown. With end set,
        the arch stops at that angle (degrees) in a cut square to the stroke
        (the arm of r).

        The junction rule, for the arch of h m n r and the cup of u: the
        curve is a whole stroke of one thickness that starts on the stem's
        own center line. Its inner edge leaves the stem edge on a tangent.
        Its outer edge crosses the stem and comes out through the stem's
        side, below the stem's square end, at a plain corner. Nothing is
        added in that corner: no fillet, no blend. The bowl of a b d g p q
        keeps the outer half of the rule and not the inner half: its counter
        runs into the stem (see bowl())."""
        P = self.P
        w = P.sv if w is None else w
        rx = (xr - xl) / 2
        ry = rx * P.arch_k
        cy = ytop - P.sh / 2 - ry
        self.add(arc((xl + xr) / 2, cy, rx, ry, end, 180, w, P.sh, ends=(bool(end), False)))
        return cy

    def n_arch(self, xl, end=0):
        """The one arch of h, m, n and r: it leaves the stem centered on xl,
        spans the n counter (P.cn), and tops out half an overshoot above the
        x-height. Returns the center of the stem it lands on and the height
        where it meets that stem."""
        P = self.P
        xr = xl + P.sv + P.cn
        return xr, self.arch(xl, xr, P.xh + P.o / 2, end=end)

    def cup(self, xl, xr, ybot):
        P = self.P
        rx = (xr - xl) / 2
        ry = rx * P.arch_k
        cy = ybot + P.sh / 2 + ry
        self.add(arc((xl + xr) / 2, cy, rx, ry, 180, 360, P.sv, P.sh))
        return cy

    def diag(self, xa, ya, xb, yb, w, y0=None, y1=None, x0=-5000, x1=5000):
        """Slanted stroke through (xa, ya) and (xb, yb), clipped to a band."""
        lo = min(ya, yb) if y0 is None else y0
        hi = max(ya, yb) if y1 is None else y1
        self.addc(seg(xa, ya, xb, yb, w, w * 2, w * 2), lo, hi, x0, x1)


def leg_foot(g, P, xa, ya, xe, w, ytop, ext, e0=0.0):
    """Slanted leg from (xa, ya) down to (xe, 0) with a foot slab, as on R, K, k.
    The leg and the slab are joined into one part before the glyph is cleaned.
    The slab reaches ext past the leg's left edge at the slab top and past its
    right edge at the baseline, so it never ends a few units past the leg in a
    small notch."""
    hw = hwidth(xa, ya, xe, 0, w)
    leg = clip(seg(xa, ya, xe, 0, w, e0, w * 2), 0, ytop)
    run = (xe - xa) * P.st / ya
    x0 = xe - hw / 2 - run - ext
    x1 = xe + hw / 2 + ext
    g.add(union([leg, rrect(x0, 0, x1, P.st, P.sr)]))


GLYPHS = {}     # glyph name -> (code point, drawing function), in glyph order: the glyphs of every set
DRAWINGS = {}   # drawing name -> function: every glyph above under its own name, and the forms that
                # a set gives a glyph name of its own (the forms entry of SETS)
ALTERNATES_AFTER = "z"   # glyph order: the alternates of a set (a.ss01, g.ss02, ...) follow this glyph


def glyph(name, uni=None):
    def deco(fn):
        GLYPHS[name] = (uni, fn)
        DRAWINGS[name] = fn
        return fn
    return deco


def drawing(name):
    """A form with no glyph name of its own: a set names the glyph that
    takes it (forms in SETS)."""
    def deco(fn):
        DRAWINGS[name] = fn
        return fn
    return deco


def glyph_table(P):
    """Glyph name -> (code point, drawing function) for the set of P, in
    glyph order. A glyph that the set lists in its forms takes the drawing
    named there, and the alternates of the set stand after ALTERNATES_AFTER.
    Every code point keeps its glyph name in every set: U+0061 is "a" and
    U+0067 is "g", whichever form the set draws there."""
    out = {}
    for name, (uni, fn) in GLYPHS.items():
        out[name] = (uni, DRAWINGS[P.forms.get(name, name)])
        if name == ALTERNATES_AFTER:
            for alt, src in P.forms.items():
                if alt not in GLYPHS:
                    out[alt] = (None, DRAWINGS[src])
    return out


def form_glyph(P, drawing_name):
    """The glyph of the set of P that takes a drawing ("a.book" is the glyph
    a.ss01 in Infant and the glyph a in Reader), or None."""
    for name, src in P.forms.items():
        if src == drawing_name:
            return name
    return None


# --------------------------------------------------------------------------
# Lowercase
# --------------------------------------------------------------------------

@glyph("a", 0x61)
def _a(g, P):
    bw = P.bw
    cx, *_ = g.bowl(0, bw, join="r")
    xs = bw - P.sv / 2
    if P.exit:
        g.flick(xs, P.xh)
    else:
        g.stem(xs, 0, P.xh, bot=None if P.plain_foot else "R")
    g.rref, g.rs, g.ax = bw, "s", cx


@glyph("b", 0x62)
def _b(g, P):
    g.stem(P.sv / 2, 0, P.asc, top="L")
    cx, *_ = g.bowl(0, P.bw, join="l")
    g.lref, g.ls, g.ax = 0, "s", cx


@glyph("c", 0x63)
def _c(g, P):
    # The o, open on the right. Both ends are cut across the stroke, as on r,
    # f, and t. No added serif. The lower end is the lower end of e
    # (round_close): the same angle and the same cut. The upper end comes
    # round further than in 1.000 (C_UPPER), so the upper arm is not short
    # beside the longer lower one.
    w = P.rw
    rx, ry = (w - P.sv) / 2, (P.xh + 2 * P.o - P.sh) / 2
    cx, cy = w / 2, P.xh / 2
    a = C_UPPER + P.aperture
    lo = round_close(P)
    g.add(arc(cx, cy, rx, ry, a, 360 - lo, P.sv, P.sh))
    # The right side is spaced as if the lower end stopped at its 1.000
    # angle, as on e.
    g.space_ref = vnorm(arc(cx, cy, rx, ry, a, 360 - (46 + P.aperture), P.sv, P.sh))
    g.rs, g.ax = "o", w / 2


C_UPPER = 40   # c: degrees above the horizontal where the upper terminal ends, before P.aperture


def round_close(P):
    """Degrees below the horizontal where the lower terminal of c and e ends.
    Bold opens wider so the counter stays clear."""
    return wt(P, 38, 46) + P.aperture - CLEAN_E_CLOSE


@glyph("d", 0x64)
def _d(g, P):
    bw = P.bw
    cx, *_ = g.bowl(0, bw, join="r")
    xs = bw - P.sv / 2
    if P.exit:
        g.flick(xs, P.asc)
        g.serif(xs, P.asc, "L", at_top=True)
    else:
        g.stem(xs, 0, P.asc, top="L", bot="R")
    g.rref, g.rs, g.ax = bw, "s", cx


@glyph("e", 0x65)
def _e(g, P):
    # The o with a crossbar, open below it on the right: the bowl is the o
    # ring at every weight, and the lower terminal is the lower terminal of c
    # (round_close), a plain cut across the stroke as on r, f, and t.
    w = P.rw
    sh = P.sh
    rx, ry = (w - P.sv) / 2, (P.xh + 2 * P.o - sh) / 2
    cy = P.xh / 2
    cx = w / 2
    a = round_close(P)
    # Bold: the crossbar is thinner, so the eye stays open. The bar keeps its
    # center.
    sb = P.sb * wt(P, 1.0, E_BOLD_SB)
    yb = cy - sb / 2
    g.add(arc(cx, cy, rx, ry, 0, 360 - a, P.sv, sh))
    # Right side of the bowl ends flush with the underside of the crossbar.
    band = ring_band(cx, cy, rx, ry, P.sv, sh, yb, cy + 1)
    g.add(band)
    # The crossbar runs E_BAR_IN past the inner edge of the bowl, into the ink
    # of the bowl, so no hairline opens between the two where the coordinates
    # round apart (ae: the e stands at a fraction of a unit).
    bar = rect(P.sv * 0.5, yb, w - P.sv + E_BAR_IN, cy + sb / 2)
    g.add(bar)
    # The right side is spaced as if the lower terminal ended at its 1.000
    # angle (CLEAN_E_CLOSE degrees sooner), so the longer terminal does not
    # open the space after e.
    ref = arc(cx, cy, rx, ry, 0, 360 - a - CLEAN_E_CLOSE, P.sv, sh)
    g.space_ref = vcat([vnorm(q) for q in (ref, band, bar)])
    g.ax = w / 2


E_BOLD_SB = 0.84   # Bold e: crossbar, relative to P.sb
E_BAR_IN = 2       # e: the crossbar ends this far inside the ink of the bowl


@glyph("f", 0x66)
def _f(g, P):
    sv = P.sv
    bl, br = su(P, 0.8), sv * 1.05
    xs = sv / 2 + bl
    R = rad(P, 1.3)
    ry = R * 0.92
    cy = P.asc - P.sh / 2 - ry
    g.stem(xs, 0, cy, bot="B")
    g.add(arc(xs + R, cy, R, ry, 52, 180, sv, P.sh))
    g.add(rect(xs - sv / 2 - bl, P.xh - P.sb, xs + sv / 2 + br, P.xh))
    g.ls = g.rs = "d"
    g.ax = xs


@glyph("g", 0x67)
def _g(g, P):
    bw = P.bw
    cx, *_ = g.bowl(0, bw, join="r")
    xs = bw - P.sv / 2
    rx = (bw - P.sv) / 2 * 0.98
    ry = -P.desc * 0.5
    cy = P.desc + ry + P.sh / 2
    g.add(rect(xs - P.sv / 2, cy, xs + P.sv / 2, P.xh))
    g.add(arc(xs - rx, cy, rx, ry, 196, 360, P.sv, P.sh))
    g.rref, g.rs, g.ax = bw, "s", cx


@glyph("h", 0x68)
def _h(g, P):
    xl = P.sv / 2
    g.stem(xl, 0, P.asc, top="L", bot="B")
    xr, cy = g.n_arch(xl)
    if P.exit:
        g.flick(xr, cy)
    else:
        g.stem(xr, 0, cy, bot="B")
    g.lref, g.rref, g.ls, g.rs, g.ax = 0, P.nw, "s", "s", P.nw / 2


def _i_stem(g, P):
    xs = P.sv / 2
    if P.exit:
        g.flick(xs, P.xh)
        g.serif(xs, P.xh, "L", at_top=True)
    else:
        g.stem(xs, 0, P.xh, top="L", bot=None if P.plain_foot else "B")
    g.lref, g.rref, g.ls, g.rs, g.ax = 0, P.sv, "s", "s", xs


@glyph("dotlessi", 0x131)
def _dotlessi(g, P):
    _i_stem(g, P)


@glyph("i", 0x69)
def _i(g, P):
    _i_stem(g, P)
    g.add(dot(P.sv / 2, P.xh + P.dot_gap + P.dot_r, P.dot_r))


@glyph("j", 0x6A)
def _j(g, P):
    sv = P.sv
    rj = rad(P, 1.4)
    ry = -P.desc * 0.42
    cy = P.desc + ry + P.sh / 2
    # The stem is drawn around x = 0. With an odd stem width its center
    # moves half a unit, so its edges stand on whole units as on i.
    x0 = sv / 2 - su(P, 0.5)
    g.stem(x0, cy, P.xh, top="L")
    g.add(arc(x0 - rj, cy, rj, ry, 198, 360, sv, P.sh))
    g.add(dot(x0, P.xh + P.dot_gap + P.dot_r, P.dot_r))
    # The stem is spaced like a stem. The hook hangs into the left
    # sidebearing, under the letter before (kern_feature keeps it clear).
    g.lref = x0 - sv / 2
    g.overhang = True
    g.rref, g.ls, g.rs, g.ax = x0 + sv / 2, "d", "s", x0


@glyph("k", 0x6B)
def _k(g, P):
    sv = P.sv
    kw = P.nw * 0.94
    w = sv * 0.9
    g.stem(sv / 2, 0, P.asc, top="L", bot="B")
    jx, jy = sv * 0.55, P.xh * 0.30
    ax_, ay = kw - w * 0.6, P.xh
    g.addc(seg(jx, jy, ax_, ay, w, 0, w * 2), -100, P.xh)
    t = 0.42
    lx, ly = jx + t * (ax_ - jx), jy + t * (ay - jy)
    xe = kw - w * 0.62
    leg_foot(g, P, lx, ly, xe, sv * 0.95, P.xh, P.sl * 0.6)
    g.lref, g.ls, g.rs, g.ax = 0, "s", "d", kw / 2


@glyph("l", 0x6C)
def _l(g, P):
    # Locked form: top serif and full foot serif in every family.
    et = P.sl * 1.25
    eb = P.sl * 1.45
    g.stem(P.sv / 2, 0, P.asc, top="L", bot="B", et=et, eb=eb, th=P.st * 1.15)
    g.lref, g.rref, g.ls, g.rs, g.ax = 0, P.sv, "s", "s", P.sv / 2


@glyph("m", 0x6D)
def _m(g, P):
    # Two n arches on three stems: each arch is the arch of n and h, so m
    # lies exactly on n (its left half, and its right half moved over).
    x1 = P.sv / 2
    g.stem(x1, 0, P.xh, top="L", bot="B")
    x2, cy = g.n_arch(x1)
    x3, _ = g.n_arch(x2)
    g.stem(x2, 0, cy, bot="B")
    if P.exit:
        g.flick(x3, cy)
    else:
        g.stem(x3, 0, cy, bot="B")
    g.lref, g.rref, g.ls, g.rs, g.ax = 0, x3 + P.sv / 2, "s", "s", x2


@glyph("n", 0x6E)
def _n(g, P):
    xl = P.sv / 2
    g.stem(xl, 0, P.xh, top="L", bot="B")
    xr, cy = g.n_arch(xl)
    if P.exit:
        g.flick(xr, cy)
    else:
        g.stem(xr, 0, cy, bot="B")
    g.lref, g.rref, g.ls, g.rs, g.ax = 0, P.nw, "s", "s", P.nw / 2


@glyph("o", 0x6F)
def _o(g, P):
    cx, *_ = g.bowl(0, P.rw)
    g.ax = cx


@glyph("p", 0x70)
def _p(g, P):
    g.stem(P.sv / 2, P.desc, P.xh, top="L", bot="B")
    cx, *_ = g.bowl(0, P.bw, join="l")
    g.lref, g.ls, g.ax = 0, "s", cx


@glyph("q", 0x71)
def _q(g, P):
    # q keeps its tail in every family so it never reads as a flipped p.
    bw = P.bw
    cx, *_ = g.bowl(0, bw, join="r")
    xs = bw - P.sv / 2
    # The tail is q's own: it turns on the 1.000 radius (Q_TAIL_R) and runs
    # on until it reaches as far past the stem as in 1.000 (Q_TAIL_LIFT). It
    # is longer than the exit strokes and the foot of t, so q keeps a tail
    # that shows at small sizes. It is drawn as they are (turn()): one
    # thickness, a square end, the lowest ink on the descender line.
    cy, _ = g.turn(xs, P.desc, R=rad(P, Q_TAIL_R), lift=Q_TAIL_LIFT)
    g.add(rect(xs - P.sv / 2, cy, xs + P.sv / 2, P.xh))
    g.rref, g.rs, g.ax = bw, "s", cx
    g.overhang = True


Q_TAIL_R = 1.15    # tail of q: centerline radius, as rad(P, Q_TAIL_R). The 1.000 radius.
Q_TAIL_LIFT = 37   # tail of q: degrees it runs on past its bottom. 1.000 stopped at 35 with a cut that
                   # was not square. With the square cut, 37 gives the 1.000 reach past the stem
                   # within 2 units (Primary 129 and 158, Infant 139 and 170; 1.000: 128, 159, 137, 170).


@glyph("r", 0x72)
def _r(g, P):
    sv = P.sv
    xs = sv / 2
    # The stem, its top serif, and the junction are those of n. The foot
    # serif is the one of 1.000: a tenth longer on the right than on the
    # left, so the foot stands under the arm.
    g.stem(xs, 0, P.xh, top="L", bot="B", eb=(P.sl, P.sl * R_FOOT_RIGHT))
    # The arm is the arch of n, h and m, cut at CLEAN_R_ARM_END square to the
    # stroke: r lies exactly on n from the stem to the end of the arm.
    xr, _ = g.n_arch(xs, end=CLEAN_R_ARM_END)
    rx = (xr - xs) / 2
    xe = xs + rx + rx * math.cos(math.radians(CLEAN_R_ARM_END))
    g.lref, g.ls, g.rs, g.ax = 0, "s", "d", xe / 2


R_FOOT_RIGHT = 1.1   # r: right side of the foot serif, relative to P.sl (the 1.000 value)


def _s_shape(g, P, height, width, overshoot, scale=1.0):
    """One continuous stroke: upper bowl, diagonal spine, lower bowl."""
    sv, sh = P.sv * 0.96, P.sh
    cx = width / 2
    ym = height * 0.52
    top, bot = height + overshoot - sh / 2, -overshoot + sh / 2
    ryu, ryl = (top - ym) / 2, (ym - bot) / 2
    cyu, cyl = ym + ryu, ym - ryl
    rxl = (width - P.sv) / 2
    rxu = rxl * 0.9
    tu, tl = 212, 32
    # The ends stop at the aperture angles and are cut across the stroke, as on
    # r, f, and t. No added serif.
    # Variable build: a fixed number of centerline points, so both masters
    # have the same points and the stroke breaks at the same places.
    a_s = 36 + P.aperture
    pu = ell_pts(cx, cyu, rxu, ryu, a_s, tu, S_RUN_N)
    # Bold: the lower terminal stops earlier, so its cut does not run out into
    # a long, pointed flag at the lower left.
    a_e = -148 - P.aperture + wt(P, 0, S_BOLD_TRIM)
    pl = ell_pts(cx, cyl, rxl, ryl, tl, a_e, S_RUN_N)
    a, b = math.radians(tu), math.radians(tl)
    d0 = (-rxu * math.sin(a), ryu * math.cos(a))
    d3 = (rxl * math.sin(b), -ryl * math.cos(b))
    L0, L3 = math.hypot(*d0), math.hypot(*d3)
    k = math.hypot(pl[0][0] - pu[-1][0], pl[0][1] - pu[-1][1]) * 0.36
    p0, p3 = pu[-1], pl[0]
    spine = bez_pts(p0, (p0[0] + d0[0] / L0 * k, p0[1] + d0[1] / L0 * k),
                    (p3[0] - d3[0] / L3 * k, p3[1] - d3[1] / L3 * k), p3)
    # Each bowl breaks into three runs and the spine into two, each run one
    # cubic (stroke(fixed=True)), so the masters split the outline at the
    # same places and the middle weights have no bumps.
    nu, ns, nl = len(pu) - 1, len(spine) - 1, len(pl) - 1
    R = S_BOWL_RUNS
    # The top of the upper bowl and the bottom of the lower bowl are run
    # breaks. The centerline point nearest each one moves onto it, so each
    # side of the stroke has an on-curve point with a level tangent at its
    # highest and lowest place, and the hinting sees the top and the bottom
    # of s S $ as it sees those of o and O.
    iu = min(range(1, nu), key=lambda i: abs(pu[i][0] - cx))
    il = min(range(1, nl), key=lambda i: abs(pl[i][0] - cx))
    pu[iu] = (cx, cyu + ryu)
    pl[il] = (cx, cyl - ryl)
    brk = ([iu, nu * 2 // R] + [nu, nu + ns // 2, nu + ns]
           + [nu + ns + nl // R, nu + ns + il])
    g.add(stroke(pu[:-1] + spine + pl[1:], pen_width(sv, sh), smooth=brk, fixed=True))
    g.ax = cx


S_BOLD_TRIM = 16   # degrees taken off the lower terminal of s S $ in Bold
S_RUN_N = 54       # variable build: centerline points on each bowl of s S $
S_BOWL_RUNS = 3    # variable build: single-cubic runs on each bowl of s S $


@glyph("s", 0x73)
def _s(g, P):
    _s_shape(g, P, P.xh, P.ow * 0.80, P.o)


@glyph("t", 0x74)
def _t(g, P):
    sv = P.sv
    bl, br = su(P, 0.75), sv * 1.1
    xs = sv / 2 + bl
    # The foot is the turn of the exit strokes (turn()).
    cy, _ = g.turn(xs, -P.o / 2)
    g.add(rect(xs - sv / 2, cy, xs + sv / 2, P.xh + P.t_rise))
    g.add(rect(xs - sv / 2 - bl, P.xh - P.sb, xs + sv / 2 + br, P.xh))
    g.ls = g.rs = "d"
    g.ax = xs


@glyph("u", 0x75)
def _u(g, P):
    xl, xr = P.sv / 2, P.nw - P.sv / 2
    cy = g.cup(xl, xr, -P.o / 2)
    g.stem(xl, cy, P.xh, top="L")
    if P.exit:
        g.flick(xr, P.xh)
        g.serif(xr, P.xh, "L", at_top=True)
    else:
        g.stem(xr, 0, P.xh, top="L", bot=None if P.plain_foot else "R")
    g.lref, g.rref, g.ls, g.rs, g.ax = 0, P.nw, "s", "s", P.nw / 2


def _v_shape(g, P, height, width, serif=True):
    w = P.sv * 0.92
    hw = hwidth(0, height, width / 2, 0, w)
    a = hw / 2
    g.diag(a, height, width / 2, 0, w, 0, height)
    g.diag(width - a, height, width / 2, 0, w, 0, height)
    if serif:
        g.slab(a, height, hw, P.sl * 0.7)
        g.slab(width - a, height, hw, P.sl * 0.7)
    g.ls = g.rs = "d"
    g.ax = width / 2


@glyph("v", 0x76)
def _v(g, P):
    _v_shape(g, P, P.xh, P.ow * 1.0)


def _w_shape(g, P, height, width):
    w = P.sv * 0.84
    wi = w
    hw = hwidth(0, height, width * 0.25, 0, w)
    a = hw / 2
    xs = [a, width * 0.27, width / 2, width * 0.73, width - a]

    def vertex(xt_l, wl, xb, xt_r, wr):
        # The two strokes of a lower vertex end on one flat cut at the
        # baseline. Each one's outer edge ends at a corner of that cut, so the
        # outer edges run straight down to the baseline and the cut is level.
        bl = br = xb
        for _ in range(3):
            hl, hr = hwidth(xt_l, height, bl, 0, wl), hwidth(xt_r, height, br, 0, wr)
            W = max(hl, hr)
            bl, br = xb - W / 2 + hl / 2, xb + W / 2 - hr / 2
        g.diag(xt_l, height, bl, 0, wl, 0, height)
        g.diag(xt_r, height, br, 0, wr, 0, height)
    vertex(xs[0], w, xs[1], xs[2], wi)
    vertex(xs[2], wi, xs[3], xs[4], w)
    g.slab(xs[0], height, hw, P.sl * 0.6)
    g.slab(xs[4], height, hw, P.sl * 0.6)
    g.ls = g.rs = "d"
    g.ax = width / 2


@glyph("w", 0x77)
def _w(g, P):
    ww = P.ow * 1.42
    _w_shape(g, P, P.xh, ww)


def _x_shape(g, P, height, width):
    w = P.sv * 0.9
    hw = hwidth(0, 0, width, height, w)
    a = hw / 2
    g.diag(a, height, width - a, 0, w, 0, height)
    g.diag(width - a, height, a, 0, w, 0, height)
    e = P.sl * 0.55
    for x in (a, width - a):
        g.slab(x, height, hw, e, top=True)
        g.slab(x, 0, hw, e, top=False)
    g.ls = g.rs = "d"
    g.ax = width / 2


@glyph("x", 0x78)
def _x(g, P):
    _x_shape(g, P, P.xh, P.ow * 0.96)


@glyph("y", 0x79)
def _y(g, P):
    yw = P.ow * 1.0
    w = P.sv * 0.92
    xb = yw * 0.16
    hw = hwidth(yw, P.xh, xb, P.desc, w)
    a = hw / 2
    xt = yw - a
    x0 = xt + (xb - xt) * P.xh / (P.xh - P.desc)
    g.diag(xt, P.xh, xb, P.desc, w, P.desc, P.xh)
    g.diag(a, P.xh, x0, 0, w, 0, P.xh)
    e = P.sl * 0.7
    g.slab(a, P.xh, hw, e)
    g.slab(xt, P.xh, hw, e)
    g.ls = g.rs = "d"
    g.ax = yw / 2


def _z_shape(g, P, height, width):
    g.add(rect(0, height - P.sb, width, height))
    g.add(rect(0, 0, width, P.sb))
    g.beak(0, height, "l", False)
    g.beak(width, 0, "r", True)
    g.diag(width - P.sv * 0.5, height - P.sb * 0.5, P.sv * 0.5, P.sb * 0.5,
           P.sh * 1.2, 0, height, 0, width)
    g.ls = g.rs = "p"
    g.ax = width / 2


@glyph("z", 0x7A)
def _z(g, P):
    _z_shape(g, P, P.xh, P.ow * 0.86)


# Book-style a: the two-story a. The glyph a.ss01 in Infant and Primary, where
# the default a stays single-story, and the default a of Primary Book and
# Reader (forms in SETS). Same code point in every set.

@drawing("a.book")
def _a_book(g, P):
    sv, sh = P.sv, P.sh
    w = P.bw * 0.9
    xs = w - sv / 2
    rh = (w - sv) / 2 * 0.95
    ryh = rh * 0.78
    cyh = P.xh + P.o - sh / 2 - ryh
    # The hook ends in the same square cut at every weight. Bold stops it
    # sooner, by the degrees that open every round letter (P.aperture), so
    # the opening under the hook stays as wide as in 1.000.
    g.add(arc(xs - rh, cyh, rh, ryh, 0, 152 - (P.aperture - 4), sv, sh))
    yb = P.xh * 0.6
    # The bowl reaches the stem's right edge at every weight, and its
    # counter runs BOWL_JOIN of the stem into the stem (see bowl()). The
    # bowl gets thinner where it enters the stem, and the counter meets the
    # stem edge at two corners, so the ink beside the counter is less than
    # the stem. Infant and Reader (foot serifs): the stem ends flat on the
    # baseline, so the heavier weights lose the overshoot under this small
    # bowl. Its outer curve then meets the stem above the foot at a plain
    # corner and does not pass under the stem.
    g.bowl(0, w, -P.o if P.exit else -wt(P, P.o, 0), yb, join="r")
    if P.exit:
        g.flick(xs, cyh)
    else:
        g.stem(xs, 0, cyh, bot=None if P.plain_foot else "R")
    g.rref, g.rs, g.ax = w, "s", w / 2 - sv * 0.2


# Book-style g: the two-story g. The default g of Reader and the glyph g.ss02
# of Primary Book (forms in SETS). Same code point in every set.

@drawing("g.book")
def _g_book(g, P):
    """The two-story g: an upper bowl, a closed lower loop, a link, an ear.

    The bowl and the loop are rings drawn with the pen of o (P.sv on the
    sides, P.sh at top and bottom), so the stroke has one thickness all the
    way round and both counters are plain ovals. The loop is closed. The two
    rings stand on one center line.

    The link is half an ellipse with the same pen. It leaves the lowest
    point of the bowl, swings left, and comes back into the highest point of
    the loop, so its two ends lie exactly on the two rings and the right side
    of the link runs into both rings on a tangent. On the left the link is
    set back from the bowl and from the loop, and it meets each of them at a
    plain corner. The white bay between bowl and loop opens to the right.

    The ear is a level bar of the thickness of the bars of t and f (P.sb),
    with its top on the x-height and a square end. Its underside meets the
    bowl at a plain corner."""
    sv, sh = P.sv, P.sh
    lin = lambda a, b: a + (b - a) * P.t
    # Whole units at both masters. The loop is wider than the bowl by a
    # whole number of units on each side, so the two rings share a center.
    # The bowl width is an even number, so the center line stands on a
    # whole unit and the link ends on the same points as the rings.
    bw0, bw1 = 2 * round(P.rw0 * G_BOWL_W / 2), 2 * round(P.rw1 * G_BOWL_W / 2)
    out0, out1 = round(P.rw0 * G_LOOP_OUT[0]), round(P.rw1 * G_LOOP_OUT[1])
    bw, out = lin(bw0, bw1), lin(out0, out1)
    lw = bw + 2 * out
    cx = lw / 2
    yb = wt(P, *G_BOWL_BOTTOM)     # lowest ink of the bowl
    yl = wt(P, *G_LOOP_TOP)        # highest ink of the loop
    top = P.xh + P.o
    _, bcy, brx, bry = g.bowl(out, out + bw, yb, top)
    g.bowl(0, lw, P.desc, yl)
    # The link: its center line runs from the bottom of the bowl's center
    # line to the top of the loop's.
    bay = wt(P, *G_BAY)
    g.add(arc(cx, (yb + yl) / 2, sv / 2 + bay, (yb - yl + sh) / 2, 90, 270, sv, sh, ends=(False, False)))
    # The ear. Its left end is hidden in the bowl: it lies between the
    # counter at the height of the ear's underside and the outer curve at
    # the height of its top.
    y1, y0 = P.xh, P.xh - P.sb
    xi = (brx - sv / 2) * math.sqrt(max(0.0, 1 - ((y0 - bcy) / (bry - sh / 2)) ** 2)) if abs(y0 - bcy) < bry - sh / 2 else 0.0
    xo = (brx + sv / 2) * math.sqrt(1 - ((y1 - bcy) / (bry + sh / 2)) ** 2)
    if xi >= xo:
        raise SystemExit("g: no room for the ear's hidden end")
    xe = out + bw + wt(P, *G_EAR) * sv
    g.add(rect(cx + (xi + xo) / 2, y0, xe, y1))
    g.ax = cx


G_BOWL_W = 0.84           # g: outer width of the upper bowl, share of the o (P.rw)
G_LOOP_OUT = (0.07, 0.05)  # g: the loop reaches this far past the bowl on each side, share of the o, Regular and Bold
G_BOWL_BOTTOM = (172, 166)   # g: lowest ink of the upper bowl, Regular and Bold
G_LOOP_TOP = (44, 62)     # g: highest ink of the loop, Regular and Bold
G_BAY = (30, 18)          # g: the bay between bowl and loop runs this far left of the center line
G_EAR = (0.45, 0.32)      # g: the ear ends this far right of the bowl, in stems


# --------------------------------------------------------------------------
# Capitals
# --------------------------------------------------------------------------

@glyph("A", 0x41)
def _A(g, P):
    C = P.cap
    aw = cw(P, C * 0.92, 2)
    w = P.sv * 0.95
    hw = hwidth(0, 0, aw / 2, C, w)
    a = hw / 2
    g.diag(a, 0, aw / 2, C, w, 0, C)
    g.diag(aw - a, 0, aw / 2, C, w, 0, C)
    yb = C * 0.28
    xl = a + (aw / 2 - a) * (yb / C)
    g.add(rect(xl, yb, aw - xl, yb + P.sb))
    e = P.sl * 0.8
    g.slab(a, 0, hw, e, top=False)
    g.slab(aw - a, 0, hw, e, top=False)
    g.ls = g.rs = "d"
    g.ax = aw / 2


@glyph("B", 0x42)
def _B(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    bw = cw(P, C * 0.66, 1.5)
    ym = C * 0.54
    g.stem(sv / 2, 0, C, top="L", bot="L")
    bu = bw * 0.92
    xu = sv + (bu - sv) * 0.30
    xl = sv + (bw - sv) * 0.30
    g.add(rect(0, C - sh, xu + 10, C))
    g.add(rect(0, ym - sh / 2, max(xu, xl) + 10, ym + sh / 2))
    g.add(rect(0, 0, xl + 10, sh))
    ryu = (C - sh / 2 - ym) / 2
    g.add(arc(xu, ym + ryu, bu - sv / 2 - xu, ryu, -90, 90, sv, sh))
    ryl = (ym - sh / 2) / 2
    g.add(arc(xl, sh / 2 + ryl, bw - sv / 2 - xl, ryl, -90, 90, sv, sh))
    g.lref, g.ls, g.ax = 0, "s", bw / 2


@glyph("C", 0x43)
def _C(g, P):
    C = P.cap
    cw_ = cap_round_w(P)       # the O, open on the right
    rx, ry = (cw_ - P.sv) / 2, (C + 2 * P.o - P.sh) / 2
    cx, cy = cw_ / 2, C / 2
    a = 44 + P.aperture
    g.add(arc(cx, cy, rx, ry, a, 360 - a, P.sv, P.sh))
    g.rs, g.ax = "o", cw_ / 2


@glyph("D", 0x44)
def _D(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    dw = cw(P, C * 0.84, 2)
    g.stem(sv / 2, 0, C, top="L", bot="L")
    xb = sv + (dw - sv) * 0.22
    g.add(rect(0, C - sh, xb + 10, C))
    g.add(rect(0, 0, xb + 10, sh))
    g.add(arc(xb, C / 2, dw - sv / 2 - xb, (C - sh) / 2, -90, 90, sv, sh))
    g.lref, g.ls, g.ax = 0, "s", dw / 2


@glyph("E", 0x45)
def _E(g, P):
    C = P.cap
    ew = cw(P, C * 0.58, 1)
    g.stem(P.sv / 2, 0, C, top="L", bot="L")
    g.add(rect(0, C - P.sb, ew, C))
    ym = C * 0.51
    g.add(rect(0, ym - P.sb / 2, ew * 0.86, ym + P.sb / 2))
    g.add(rect(0, 0, ew, P.sb))
    g.beak(ew, C, "r", False)
    g.beak(ew, 0, "r", True)
    g.lref, g.ls, g.rs, g.ax = 0, "s", "d", ew / 2


@glyph("F", 0x46)
def _F(g, P):
    C = P.cap
    fw = cw(P, C * 0.56, 1)
    g.stem(P.sv / 2, 0, C, top="L", bot="B")
    g.add(rect(0, C - P.sb, fw, C))
    g.beak(fw, C, "r", False)
    ym = C * 0.49
    g.add(rect(0, ym - P.sb / 2, fw * 0.86, ym + P.sb / 2))
    g.lref, g.ls, g.rs, g.ax = 0, "s", "d", fw / 2


@glyph("G", 0x47)
def _G(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    gw = cap_round_w(P)        # the O, with the C's upper terminal
    cx, cy = gw / 2, C / 2
    rx, ry = (gw - sv) / 2, (C + 2 * P.o - sh) / 2
    a = 44 + P.aperture
    g.add(arc(cx, cy, rx, ry, a, 360, sv, sh))
    # The bar stops at the outer edge of the bowl.
    # The bar's right end follows the outer edge of the bowl.
    ox, oy = rx + sv / 2, ry + sh / 2
    xl, ylo = cx + rx * 0.08, cy - P.sb
    a = math.asin(max(-1.0, (ylo - cy) / oy))
    p = VPath()
    p.moveTo(xl, ylo)
    p.lineTo(*_pt(cx, cy, ox, oy, a))
    _arc_to(p, cx, cy, ox, oy, a, 0)
    p.lineTo(xl, cy)
    p.close()
    g.add(p)
    g.ax = cx


@glyph("H", 0x48)
def _H(g, P):
    C = P.cap
    hw = cw(P, C * 0.80, 2)
    vs = P.sv
    g.stem(vs / 2, 0, C, top="B", bot="B", w=vs)
    g.stem(hw - vs / 2, 0, C, top="B", bot="B", w=vs)
    g.add(rect(vs / 2, C * 0.5 - P.sb / 2, hw - vs / 2, C * 0.5 + P.sb / 2))
    g.lref, g.rref, g.ls, g.rs, g.ax = 0, hw, "s", "s", hw / 2


@glyph("I", 0x49)
def _I(g, P):
    # Locked form: full crossbars top and bottom in every family.
    e = P.sv * 0.90
    g.stem(e + P.sv / 2, 0, P.cap, top="B", bot="B", et=e, eb=e, th=P.st * 1.30)
    g.ls = g.rs = "x"
    g.ax = e + P.sv / 2


@glyph("J", 0x4A)
def _J(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    jw = cw(P, C * 0.56, 1)
    xs = jw - sv / 2
    rj = (jw - sv) / 2 * 0.98
    ry = C * 0.22
    cy = -P.o + sh / 2 + ry
    g.stem(xs, cy, C, top="B", et=P.sl * 1.3)
    g.add(arc(xs - rj, cy, rj, ry, 192, 360, sv, sh))
    g.rref, g.ls, g.rs, g.ax = jw, "d", "s", jw / 2


@glyph("K", 0x4B)
def _K(g, P):
    C, sv = P.cap, P.sv
    kw = cw(P, C * 0.80, 2)
    w = sv * 0.92
    g.stem(sv / 2, 0, C, top="B", bot="B")
    jx, jy = sv * 0.6, C * 0.34
    ax_, ay = kw - w * 0.6, C
    g.addc(seg(jx, jy, ax_, ay, w, 0, w * 2), -100, C)
    t = 0.32
    lx, ly = jx + t * (ax_ - jx), jy + t * (ay - jy)
    xe = kw - w * 0.62
    leg_foot(g, P, lx, ly, xe, sv * 0.95, C, P.sl * 0.6)
    g.lref, g.ls, g.rs, g.ax = 0, "s", "d", kw / 2


@glyph("L", 0x4C)
def _L(g, P):
    C = P.cap
    lw = cw(P, C * 0.56, 1)
    g.stem(P.sv / 2, 0, C, top="B", bot="L")
    g.add(rect(0, 0, lw, P.sb))
    g.beak(lw, 0, "r", True)
    g.lref, g.ls, g.rs, g.ax = 0, "s", "d", lw / 2


@glyph("M", 0x4D)
def _M(g, P):
    C, sv = P.cap, P.sv
    mw = cw(P, C * 0.98, 3)
    w = P.sh * wt(P, 1.15, 0.95)
    vs = sv
    g.stem(vs / 2, 0, C, top="L", bot="B", w=vs)
    g.stem(mw - vs / 2, 0, C, top="R", bot="B", w=vs)
    g.diag(vs * 0.6, C, mw / 2, 0, w, 0, C, 0, mw)
    g.diag(mw - vs * 0.6, C, mw / 2, 0, w, 0, C, 0, mw)
    g.lref, g.rref, g.ls, g.rs, g.ax = 0, mw, "s", "s", mw / 2


@glyph("N", 0x4E)
def _N(g, P):
    C, sv = P.cap, P.sv
    nw = cw(P, C * 0.80, 2)
    vs = sv * 0.9
    dw = sv * wt(P, 1.0, 0.78)
    g.stem(vs / 2, 0, C, top="L", bot="B", w=vs)
    g.stem(nw - vs / 2, 0, C, top="B", w=vs)
    g.diag(vs * 0.55, C, nw - vs * 0.55, 0, dw, 0, C, 0, nw)
    g.lref, g.rref, g.ls, g.rs, g.ax = 0, nw, "s", "s", nw / 2


@glyph("O", 0x4F)
def _O(g, P):
    C = P.cap
    ow = cap_round_w(P)
    cx, *_ = g.bowl(0, ow, -P.o, C + P.o)
    g.ax = cx


@glyph("P", 0x50)
def _P(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    pw = cw(P, C * 0.66, 1.5)
    yb = C * 0.40
    g.stem(sv / 2, 0, C, top="L", bot="B")
    xb = sv + (pw - sv) * 0.30
    g.add(rect(0, C - sh, xb + 10, C))
    g.add(rect(0, yb, xb + 10, yb + sh))
    ry = (C - sh / 2 - (yb + sh / 2)) / 2
    g.add(arc(xb, yb + sh / 2 + ry, pw - sv / 2 - xb, ry, -90, 90, sv, sh))
    g.lref, g.ls, g.ax = 0, "s", pw / 2


@glyph("Q", 0x51)
def _Q(g, P):
    C = P.cap
    qw = cap_round_w(P)
    cx, cy, rx, ry = g.bowl(0, qw, -P.o, C + P.o)
    tw = P.sv * 0.9
    x1, y1 = cx + rx * 1.0, -C * 0.10
    g.add(seg(cx + rx * 0.28, C * 0.22, x1, y1, tw))
    g.add(dot(x1, y1, tw / 2))
    g.ax = cx


@glyph("R", 0x52)
def _R(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    rw = cw(P, C * 0.72, 1.5)
    pw = rw * 0.9
    yb = C * 0.42
    g.stem(sv / 2, 0, C, top="L", bot="B")
    xb = sv + (pw - sv) * 0.30
    g.add(rect(0, C - sh, xb + 10, C))
    g.add(rect(0, yb, xb + 10, yb + sh))
    ry = (C - sh / 2 - (yb + sh / 2)) / 2
    g.add(arc(xb, yb + sh / 2 + ry, pw - sv / 2 - xb, ry, -90, 90, sv, sh))
    w = sv * 0.95
    xa, xe = xb + (pw - xb) * 0.1, rw - w * 0.6
    leg_foot(g, P, xa, yb + sh / 2, xe, w, yb + sh, P.sl * 0.6, e0=w * 2)
    g.lref, g.ls, g.rs, g.ax = 0, "s", "d", rw / 2


@glyph("S", 0x53)
def _S(g, P):
    _s_shape(g, P, P.cap, cw(P, P.cap * 0.64, 1), P.o)


@glyph("T", 0x54)
def _T(g, P):
    C = P.cap
    tw = cw(P, C * 0.74, 1)
    g.add(rect(0, C - P.sb, tw, C))
    g.beak(0, C, "l", False)
    g.beak(tw, C, "r", False)
    g.stem(tw / 2, 0, C, bot="B")
    g.ls = g.rs = "d"
    g.ax = tw / 2


@glyph("U", 0x55)
def _U(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    uw = cw(P, C * 0.80, 2)
    xl, xr = sv / 2, uw - sv / 2
    rx = (xr - xl) / 2
    ry = rx * 0.98
    cy = -P.o + sh / 2 + ry
    g.add(arc(uw / 2, cy, rx, ry, 180, 360, sv, sh))
    g.stem(xl, cy, C, top="B", w=sv)
    g.stem(xr, cy, C, top="B", w=sv)
    g.lref, g.rref, g.ls, g.rs, g.ax = 0, uw, "s", "s", uw / 2


@glyph("V", 0x56)
def _V(g, P):
    _v_shape(g, P, P.cap, cw(P, P.cap * 0.88, 2))


@glyph("W", 0x57)
def _W(g, P):
    _w_shape(g, P, P.cap, cw(P, P.cap * 1.24, 3))


@glyph("X", 0x58)
def _X(g, P):
    _x_shape(g, P, P.cap, cw(P, P.cap * 0.84, 2))


@glyph("Y", 0x59)
def _Y(g, P):
    C, sv = P.cap, P.sv
    yw = cw(P, C * 0.86, 2)
    w = sv * 0.92
    ym = C * 0.42
    hw = hwidth(0, C, yw / 2, ym, w)
    a = hw / 2
    # The two arms together are wider than the stem where they meet (hx, the
    # horizontal width of an arm, against sv). Each arm runs on below the
    # fork until its outer edge reaches the side of the stem, and is cut on
    # the stem's far side, so the arm runs into the stem with no ledge.
    hx = hwidth(a, C, yw / 2, ym, w)
    ys = ym - max(0.0, (hx - sv) / 2) * (C - ym) / (yw / 2 - a)
    g.diag(a, C, yw / 2, ym, w, ys, C, x1=yw / 2 + sv / 2)
    g.diag(yw - a, C, yw / 2, ym, w, ys, C, x0=yw / 2 - sv / 2)
    g.stem(yw / 2, 0, ym + hw * 0.3, bot="B")
    e = P.sl * 0.7
    g.slab(a, C, hw, e)
    g.slab(yw - a, C, hw, e)
    g.ls = g.rs = "d"
    g.ax = yw / 2


@glyph("Z", 0x5A)
def _Z(g, P):
    _z_shape(g, P, P.cap, cw(P, P.cap * 0.74, 1))


# --------------------------------------------------------------------------
# Figures (tabular: every figure has the same advance)
# --------------------------------------------------------------------------

def _fbw(P):
    # Width of the figure body inside the tabular advance: a whole unit at
    # both masters (see params()), so 9 is 6 turned over, point for point.
    a, b = round(P.figw0 * 0.74), round(P.figw1 * 0.74)
    return a + (b - a) * P.t


def _fig_beak(P):
    # Beak width on the arms of 2 5 7. Bold arms are thick, so the Bold beak
    # keeps the Regular ratio of beak width to arm thickness.
    return wt(P, P.st, max(P.st, P.sb * 0.62))


@glyph("zero", 0x30)
def _zero(g, P):
    # Narrow oval so 0 never reads as O.
    w = _fbw(P) * wt(P, 0.90, 0.96)
    g.bowl(0, w, -P.o, P.cap + P.o)
    g.tab = True


@glyph("one", 0x31)
def _one(g, P):
    # Locked form: flag and full base in every family.
    C, sv = P.cap, P.sv
    fbw = _fbw(P)
    xs = fbw * 0.55
    g.stem(xs, 0, C, bot="B", eb=fbw * 0.24, th=P.st * 1.30)
    # The upper edge of the flag passes through the top-left corner of the
    # stem, so the flag runs into the flat top with no square block above it.
    # The start is found by iteration: corner plus half the flag width along
    # the normal. The flag runs sv on into the stem and is clipped at the
    # stem's right edge.
    w = P.sh * 1.05
    kx, ky = xs - sv / 2, C
    ex, ey = xs - fbw * 0.40, C * 0.68
    sx, sy = kx, ky - w / 2
    for _ in range(8):
        ux, uy = _v_unit((ex - sx, ey - sy))
        sx, sy = kx - uy * w / 2, ky + ux * w / 2
    g.addc(seg(sx, sy, ex, ey, w, sv, 0), 0, C, -5000, xs + sv / 2)
    g.tab = True


@glyph("two", 0x32)
def _two(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    fbw = _fbw(P)
    rx, ry = (fbw - sv) / 2, C * 0.26
    cx, cy = fbw / 2, C + P.o - sh / 2 - ry
    tx, ty = sv * 0.5, P.sb * 0.5

    def cross(t):
        ex, ey = cx + rx * math.cos(t), cy + ry * math.sin(t)
        dx, dy = rx * math.sin(t), -ry * math.cos(t)
        return (tx - ex) * dy - (ty - ey) * dx
    # The outer (upper-left) edge of the diagonal meets the base at its top
    # left corner (0, P.sb), so the base has no ledge left of the diagonal.
    # The center target is found by iteration: that corner plus half the
    # stroke width along the normal.
    for _ in range(8):
        lo, hi = math.radians(-89), math.radians(40)
        for _ in range(60):
            mid = (lo + hi) / 2
            if (cross(lo) > 0) == (cross(mid) > 0):
                lo = mid
            else:
                hi = mid
        t = (lo + hi) / 2
        ex, ey = cx + rx * math.cos(t), cy + ry * math.sin(t)
        w = math.hypot(sh * math.sin(t), sv * math.cos(t))
        u = _v_unit((tx - ex, ty - ey))
        nrm = (-u[1], u[0])
        tx, ty = nrm[0] * w / 2, P.sb + nrm[1] * w / 2
    # Each edge of the diagonal leaves its own edge of the bowl on a tangent,
    # so the bowl runs into the diagonal with no kink.
    ox, oy, ix, iy = rx + sv / 2, ry + sh / 2, rx - sv / 2, ry - sh / 2

    def tangent(ax, ay, px, py):
        def f(a):
            qx, qy = cx + ax * math.cos(a), cy + ay * math.sin(a)
            dx, dy = ax * math.sin(a), -ay * math.cos(a)
            return (px - qx) * dy - (py - qy) * dx
        lo, hi = math.radians(-89), math.radians(40)
        for _ in range(60):
            mid = (lo + hi) / 2
            if (f(lo) > 0) == (f(mid) > 0):
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    To = (tx + nrm[0] * w / 2, ty + nrm[1] * w / 2)
    Ti = (tx - nrm[0] * w / 2, ty - nrm[1] * w / 2)
    to, ti = tangent(ox, oy, *To), tangent(ix, iy, *Ti)
    a0 = math.radians(162)
    ao, ai = term_cut(cx, cy, rx, ry, sv, sh, a0)    # the terminal
    pth = newpath()
    pth.moveTo(*_pt(cx, cy, ox, oy, ao))
    _arc_to(pth, cx, cy, ox, oy, ao, to)
    po, pi_ = _pt(cx, cy, ox, oy, to), _pt(cx, cy, ix, iy, ti)
    uo, ui = _v_unit(_v_sub(To, po)), _v_unit(_v_sub(Ti, pi_))
    pth.lineTo(To[0] + uo[0] * sv * 2, To[1] + uo[1] * sv * 2)
    pth.lineTo(Ti[0] + ui[0] * sv * 2, Ti[1] + ui[1] * sv * 2)
    pth.lineTo(*pi_)
    _arc_to(pth, cx, cy, ix, iy, ti, ai)
    pth.close()
    g.addc(union([pth]), 0, C + 100, 0, fbw)
    g.add(rect(0, 0, fbw, P.sb))
    g.beak(fbw, 0, "r", True, w=_fig_beak(P))
    g.tab = True


@glyph("three", 0x33)
def _three(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    fbw = _fbw(P)
    ym = C * 0.55
    ryu = (C + P.o - sh / 2 - ym) / 2
    ryl = (ym - (-P.o + sh / 2)) / 2
    rxl = (fbw - sv) / 2
    rxu = rxl * 0.86
    cxl = fbw / 2
    cxu = cxl - (rxl - rxu)
    g.add(arc(cxu, ym + ryu, rxu, ryu, -90, 152, sv, sh))
    g.add(arc(cxl, ym - ryl, rxl, ryl, -152, 90, sv, sh))
    g.add(rect(fbw * 0.30, ym - sh / 2, max(cxu, cxl) + 2, ym + sh / 2))
    g.tab = True


@glyph("four", 0x34)
def _four(g, P):
    # Open top, as children write it.
    C, sv = P.cap, P.sv
    fbw = _fbw(P)
    xs = fbw * 0.72
    yb = C * 0.30
    g.stem(xs, 0, C)
    # The diagonal runs sv past the cap height before the clip, so its top is
    # one flat cut. The crossbar starts on the diagonal's left edge, so the
    # left end of the 4 continues that edge with no ledge.
    ax, ay, bx, by, w = fbw * 0.40, C, sv * 0.5, yb + P.sb * 0.5, sv * 0.92
    # Variable build: the diagonal is not cut at x = 0, so its left edge runs
    # down to the bar's lower left corner on the same line as the bar's end,
    # with no short vertical piece (the union of the static build hides it).
    g.addc(seg(ax, ay, bx, by, w, sv, sv), yb, C, -5000, fbw)
    ux, uy = _v_unit((bx - ax, by - ay))
    nx, ny = -uy, ux
    if nx > 0:
        nx, ny = -nx, -ny
    lx, ly = ax + nx * w / 2, ay + ny * w / 2

    def left_x(y):
        # Variable build: the bar starts FOUR_TUCK units inside the diagonal,
        # so the two contours never share an edge (a shared edge renders a
        # little darker where the coverage of both adds up).
        return lx + (y - ly) * ux / uy + FOUR_TUCK
    bar = newpath()
    bar.moveTo(left_x(yb), yb); bar.lineTo(fbw, yb); bar.lineTo(fbw, yb + P.sb)
    bar.lineTo(left_x(yb + P.sb), yb + P.sb); bar.close()
    g.add(bar)
    g.tab = True


FOUR_TUCK = 6   # variable build: the 4's bar starts this far inside the diagonal


@glyph("five", 0x35)
def _five(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    fbw = _fbw(P)
    rx = (fbw - sv) / 2 * 0.98
    ry = (C * 0.60 + P.o - sh) / 2
    cx, cy = fbw / 2 + sv * 0.05, -P.o + sh / 2 + ry
    vx = cx - rx * 0.62
    # The stem ends where its left edge meets the outer edge of the bowl. The
    # bowl runs on until its outer edge reaches the stem, so nothing sticks out.
    xl = vx - sv / 2
    ox = rx + sv / 2
    t = math.acos((xl - cx) / ox)
    _five_var(g, P, fbw, cx, cy, rx, ry, vx, t)


def _pt_ell_dist(q, cx, cy, ax, ay, lo, hi):
    """Least distance from q to the ellipse arc from angle lo to hi
    (radians), and the angle of the nearest point."""
    best = None
    n = 400
    for k in range(n + 1):
        a = lo + (hi - lo) * k / n
        x, y = _pt(cx, cy, ax, ay, a)
        d = math.hypot(x - q[0], y - q[1])
        if best is None or d < best[0]:
            best = (d, a)
    d, a = best
    step = (hi - lo) / n
    for _ in range(40):
        for c in (a - step, a + step):
            x, y = _pt(cx, cy, ax, ay, c)
            dc = math.hypot(x - q[0], y - q[1])
            if dc < d:
                d, a = dc, c
        step /= 2
    return d, a


def _circle_arc(p, O, r, A, B):
    """Append the shorter circle arc around O from point A to point B."""
    a0 = math.atan2(A[1] - O[1], A[0] - O[0])
    a1 = math.atan2(B[1] - O[1], B[0] - O[0])
    while a1 - a0 > math.pi:
        a1 -= 2 * math.pi
    while a0 - a1 > math.pi:
        a1 += 2 * math.pi
    _arc_to(p, O[0], O[1], r, r, a0, a1)


def _five_var(g, P, fbw, cx, cy, rx, ry, vx, t):
    """5, drawn as two contours with no boolean operations. The stem contour carries the
    rounded foot: down the left edge, a circle into the middle of the old flat
    cut, a second circle on to the counter, along the counter to the stem's
    right edge, and up. The bowl stops where the counter meets that edge, so
    its end lies inside the stem contour."""
    C, sv, sh = P.cap, P.sv, P.sh
    xl, xr = vx - sv / 2, vx + sv / 2
    ox, oy, ix, iy = rx + sv / 2, ry + sh / 2, rx - sv / 2, ry - sh / 2
    K1 = (xl, cy + oy * math.sin(t))
    K2 = _pt(cx, cy, ix, iy, t)
    u = _v_unit(_v_sub(K2, K1))
    half = math.hypot(*_v_sub(K2, K1)) / 2
    M = (K1[0] + u[0] * half, K1[1] + u[1] * half)
    # First circle: tangent to the stem edge and to the cut, half a cut from K1.
    th = math.acos(max(-1.0, min(1.0, u[1])))           # angle between up and u
    r1 = half * math.tan(th / 2)
    T1 = (xl, K1[1] + half)
    n = _v_unit((-u[1], u[0]))
    if n[0] < 0:
        n = (-n[0], -n[1])                                # toward the ink (right)
    O1 = (M[0] + n[0] * r1, M[1] + n[1] * r1)
    # Second circle: tangent to the cut at M and to the counter.
    lo, hi = 1e-3, r1 * 6
    for _ in range(60):
        r = (lo + hi) / 2
        O = (M[0] + n[0] * r, M[1] + n[1] * r)
        d, _ = _pt_ell_dist(O, cx, cy, ix, iy, t - math.radians(80), t + math.radians(10))
        lo, hi = (r, hi) if d > r else (lo, r)
    r2 = (lo + hi) / 2
    O2 = (M[0] + n[0] * r2, M[1] + n[1] * r2)
    _, a2 = _pt_ell_dist(O2, cx, cy, ix, iy, t - math.radians(80), t + math.radians(10))
    T2 = _pt(cx, cy, ix, iy, a2)
    a3 = math.acos(max(-1.0, min(1.0, (xr - cx) / ix)))  # counter meets the stem's right edge
    if not a3 < a2 < t:
        raise SystemExit("five: foot geometry out of order (%.1f %.1f %.1f)" % tuple(map(math.degrees, (a3, a2, t))))
    g.add(arc(cx, cy, rx, ry, -148, math.degrees(a3), sv, sh, ends=(True, False)))
    p = VPath()
    p.moveTo(xr, C)
    p.lineTo(xl, C)
    p.lineTo(*T1)
    _circle_arc(p, O1, r1, T1, M)
    # The second circle runs straight on to the point where the counter
    # meets the stem's right edge. It touches the counter 1 to 3 units
    # before that point (T2). A piece of counter that short, drawn by
    # itself, becomes a straight line of 3 units when the overlaps are
    # removed, and the join beside it then pulls the counter out of place.
    E = (xr, cy + iy * math.sin(a3))
    _circle_arc(p, O2, r2, M, E)
    # The last piece ends on that point exactly (the line that closes the
    # contour is then the stem's right edge, vertical), and it arrives along
    # the counter's own direction, so the join with the counter of the bowl
    # is smooth in the masters.
    _, c1, c2, e = p._cur[-1]
    arm = math.hypot(e[0] - c2[0], e[1] - c2[1])
    te = _v_unit((ix * math.sin(a3), -iy * math.cos(a3)))
    p._cur[-1] = ("C", c1, (E[0] - te[0] * arm, E[1] - te[1] * arm), E)
    p.close()
    g.add(p)
    g.add(rect(vx - sv / 2, C - P.sb, fbw * 0.96, C))
    g.beak(fbw * 0.96, C, "r", False, w=_fig_beak(P))
    g.tab = True


@glyph("six", 0x36)
def _six(g, P):
    # One stroke, as children write it: start at the upper right, go up and
    # over to the left, down the left side, and around into a closed bowl.
    # The bowl is the bowl of 9 turned over (same rx, ry, and counter). The
    # spine runs straight down the bowl's left side and meets it on the
    # vertical tangent at mid-bowl, so the two left sides are one curve. The
    # shoulder is an ellipse quarter of FIG6_SHOULDER times the bowl radii,
    # so its top is about as round as the top of the bowl. The terminal is a
    # cut across the stroke at FIG6_TERM of cap height, as on c e s. The
    # outline is one path: the bowl's outer edge runs up until it meets the
    # spine's inner edge, and that crotch is a plain corner with no fillet.
    C, sv, sh = P.cap, P.sv, P.sh
    fbw = _fbw(P)
    rx, ry = (fbw - sv) / 2, C * 0.30
    cx, cy = fbw / 2, -P.o + sh / 2 + ry
    xl = cx - rx                              # centerline of the left side
    a, b = rx * FIG6_SHOULDER[0], ry * FIG6_SHOULDER[1]
    sx, sy = xl + a, C + P.o - sh / 2 - b     # shoulder center
    th = math.asin((C * FIG6_TERM - sy) / b)  # terminal angle
    ao, bo, ai, bi = a + sv / 2, b + sh / 2, a - sv / 2, b - sh / 2
    xi = xl + sv / 2                          # inner edge of the straight spine

    def inner_x(y):
        if y <= sy:
            return xi
        u = min(1.0, (y - sy) / bi)
        return sx - ai * math.sqrt(1 - u * u)
    # Crotch: where the bowl's outer edge, going up its left half, meets the
    # spine's inner edge.
    bx, by = rx + sv / 2, ry + sh / 2
    lo, hi = math.pi / 2, math.pi
    for _ in range(80):
        m = (lo + hi) / 2
        x, y = _pt(cx, cy, bx, by, m)
        if x > inner_x(y):
            lo = m
        else:
            hi = m
    phi = (lo + hi) / 2
    kx, ky = _pt(cx, cy, bx, by, phi)
    tho, thi = term_cut(sx, sy, a, b, sv, sh, th)   # the terminal
    p = newpath()
    p.moveTo(*_pt(sx, sy, ao, bo, tho))
    _arc_to(p, sx, sy, ao, bo, tho, math.pi)
    p.lineTo(xl - sv / 2, cy)
    _arc_to(p, cx, cy, bx, by, math.pi, 2 * math.pi + phi)
    if ky < sy:
        p.lineTo(xi, sy)
        t0 = math.pi
    else:
        t0 = math.atan2((ky - sy) / bi, (kx - sx) / ai)
        p.lineTo(*_pt(sx, sy, ai, bi, t0))
    _arc_to(p, sx, sy, ai, bi, t0, thi)
    p.close()
    _ellipse_into(p, cx, cy, rx - sv / 2, ry - sh / 2, False)
    g.add(union([p]))
    g.tab = True


FIG6_SHOULDER = (0.85, 0.85)  # 6: shoulder radii, relative to the bowl's rx and ry
FIG6_TERM = 0.82              # 6: terminal height (centerline), share of cap height
FIG_SOFT_R = 0       # 9 and 5: fillet where the bowl leaves the stem. 0: none. That corner is open
                     # (about 100 degrees), not a wedge, and a small fillet there rounds to kinks.


@glyph("seven", 0x37)
def _seven(g, P):
    C, sv = P.cap, P.sv
    fbw = _fbw(P)
    g.add(rect(0, C - P.sb, fbw, C))
    g.beak(0, C, "l", False, w=_fig_beak(P))
    # The right edge of the diagonal meets the right end of the bar (fbw at
    # the bar's lower edge), so there is no step. The top of the centerline is
    # found by iteration from the horizontal width of the stroke.
    w, xb = sv * 0.95, fbw * 0.30
    yt = C - P.sb
    hw = w
    for _ in range(8):
        xt = fbw - hw / 2
        ang = math.atan2(yt, xt - xb)
        hw = w / math.sin(ang)
    g.diag(fbw - hw / 2, yt, xb, 0, w, 0, C, 0, fbw)
    g.tab = True


@glyph("eight", 0x38)
def _eight(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    fbw = _fbw(P)
    ym = C * 0.55
    rxl = (fbw - sv) / 2
    rxu = rxl * 0.86
    ryl = (ym - (-P.o + sh / 2)) / 2
    ryu = (C + P.o - sh / 2 - ym) / 2
    g.add(ring(fbw / 2, ym - ryl, rxl, ryl, sv, sh))
    g.add(ring(fbw / 2, ym + ryu, rxu, ryu, sv, sh))
    g.tab = True


@glyph("nine", 0x39)
def _nine(g, P):
    # Straight stem so 9 never reads as g or q.
    C, sv, sh = P.cap, P.sv, P.sh
    fbw = _fbw(P)
    rx = (fbw - sv) / 2
    ry = C * 0.30
    cx, cy = fbw / 2, C + P.o - sh / 2 - ry
    # The 6 turned over, with a straight stem in place of the shoulder: the
    # bowl and the stem are one stroke that meets on a vertical tangent at
    # mid-bowl, and the outline is one path, as on 6. The bowl's outer edge
    # runs around from the stem's outer edge until it meets the stem's inner
    # edge, and that crotch is a plain corner with no fillet. Both figures
    # then have the same bowl and the same crotch, point for point.
    xs = fbw - sv                             # inner edge of the stem
    bx, by = rx + sv / 2, ry + sh / 2
    phi = 2 * math.pi - math.acos((xs - cx) / bx)      # the crotch, on the bowl's outer edge
    p = newpath()
    p.moveTo(xs, 0)
    p.lineTo(fbw, 0)
    p.lineTo(fbw, cy)
    _arc_to(p, cx, cy, bx, by, 0, phi)
    p.close()
    _ellipse_into(p, cx, cy, rx - sv / 2, ry - sh / 2, False)
    g.add(union([p]))
    g.tab = True


# --------------------------------------------------------------------------
# Punctuation and symbols
# --------------------------------------------------------------------------

def _comma_shape(g, P, y0):
    r = P.dot_r
    g.add(dot(r, y0 + r, r))
    g.add(seg(r + r * 0.55, y0 + r * 0.7, r - r * 0.85, y0 - r * 2.3, r * 0.95, 0, 0))


@glyph("period", 0x2E)
def _period(g, P):
    g.add(dot(P.dot_r, P.dot_r - P.o / 2, P.dot_r))
    g.ls = g.rs = "p"


@glyph("comma", 0x2C)
def _comma(g, P):
    _comma_shape(g, P, -P.o / 2)
    g.ls = g.rs = "p"


@glyph("colon", 0x3A)
def _colon(g, P):
    r = P.dot_r
    g.add(dot(r, r - P.o / 2, r))
    g.add(dot(r, P.xh - r, r))
    g.ls = g.rs = "p"


@glyph("semicolon", 0x3B)
def _semicolon(g, P):
    _comma_shape(g, P, -P.o / 2)
    g.add(dot(P.dot_r, P.xh - P.dot_r, P.dot_r))
    g.ls = g.rs = "p"


@glyph("exclam", 0x21)
def _exclam(g, P):
    r, sv = P.dot_r, P.sv
    p = newpath()
    p.moveTo(r - sv * 0.36, P.cap * 0.30); p.lineTo(r + sv * 0.36, P.cap * 0.30)
    p.lineTo(r + sv * 0.55, P.cap); p.lineTo(r - sv * 0.55, P.cap); p.close()
    g.add(p)
    g.add(dot(r, r - P.o / 2, r))
    g.ls = g.rs = "p"


@glyph("question", 0x3F)
def _question(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    rx, ry = C * 0.23, C * 0.2
    cx, cy = rx + sv / 2, C + P.o - sh / 2 - ry
    g.add(arc(cx, cy, rx, ry, -90, 162, sv, sh))
    g.add(rect(cx - sv / 2, C * 0.30, cx + sv / 2, cy - ry + sh / 2))
    g.add(dot(cx, P.dot_r - P.o / 2, P.dot_r))
    g.ls = g.rs = "p"


def _inverted(g, P, src):
    s = Glyph(P)
    GLYPHS[src][1](s, P)
    path = s.path()
    xmin, ymin, xmax, ymax = bounds(path)
    # Rotate 180 degrees, then hang it from the x-height as Spanish print does.
    g.add(xform(path, (-1, 0, 0, -1, xmin + xmax, P.xh + ymin)))
    g.ls = g.rs = "p"


@glyph("exclamdown", 0xA1)
def _exclamdown(g, P):
    _inverted(g, P, "exclam")


@glyph("questiondown", 0xBF)
def _questiondown(g, P):
    _inverted(g, P, "question")


@glyph("quotesingle", 0x27)
def _quotesingle(g, P):
    g.add(rrect(0, P.cap - P.cap * 0.30, P.sv * 0.8, P.cap + P.o, P.sv * 0.2))
    g.ls = g.rs = "p"


@glyph("quotedbl", 0x22)
def _quotedbl(g, P):
    w = P.sv * 0.8
    for x in (0, w * 2.1):
        g.add(rrect(x, P.cap - P.cap * 0.30, x + w, P.cap + P.o, P.sv * 0.2))
    g.ls = g.rs = "p"


def _quote(g, P, flip, double):
    xs = (0, P.dot_r * 2.6) if double else (0,)
    for x in xs:
        s = Glyph(P)
        _comma_shape(s, P, 0)
        path = s.path()
        top = P.cap + P.o
        if flip:
            b = bounds(path)
            path = xform(path, (-1, 0, 0, -1, b[0] + b[2], b[1] + b[3]))
        b = bounds(path)
        g.add(xform(path, (1, 0, 0, 1, x, top - b[3])))
    g.ls = g.rs = "p"


@glyph("quoteleft", 0x2018)
def _quoteleft(g, P):
    _quote(g, P, True, False)


@glyph("quoteright", 0x2019)
def _quoteright(g, P):
    _quote(g, P, False, False)


@glyph("quotedblleft", 0x201C)
def _quotedblleft(g, P):
    _quote(g, P, True, True)


@glyph("quotedblright", 0x201D)
def _quotedblright(g, P):
    _quote(g, P, False, True)


def _math_y(P):
    """Axis of the hyphen and the dashes (lowercase text)."""
    return P.xh * 0.52


def _op_y(P):
    """Axis of + - = x / < >: the middle of the cap-height figures."""
    return P.cap * 0.5


@glyph("hyphen", 0x2D)
def _hyphen(g, P):
    y = _math_y(P)
    # The length grows only by the extra stem weight, so the hyphen stays
    # clearly shorter than the en dash at every weight.
    g.add(rect(0, y - P.sb / 2, P.svr * 2.8 + (P.sv - P.svr), y + P.sb / 2))
    g.ls = g.rs = "p"


@glyph("endash", 0x2013)
def _endash(g, P):
    y = _math_y(P)
    g.add(rect(0, y - P.sb / 2, 500 - P.S, y + P.sb / 2))
    g.ls = g.rs = "d"


@glyph("emdash", 0x2014)
def _emdash(g, P):
    y = _math_y(P)
    g.add(rect(0, y - P.sb / 2, 1000 - P.S * 0.6, y + P.sb / 2))
    g.ls = g.rs = "z"


def _paren(g, P, right):
    top, bot = P.asc + 20, P.desc * 0.75
    ry = (top - bot) / 2 / math.sin(math.radians(68))
    rx = ry * 0.52
    cy = (top + bot) / 2
    if right:
        g.add(arc(0, cy, rx, ry, -68, 68, P.sv * 0.95, P.sh))
    else:
        g.add(arc(0, cy, rx, ry, 112, 248, P.sv * 0.95, P.sh))
    g.ls = g.rs = "p"


@glyph("parenleft", 0x28)
def _parenleft(g, P):
    _paren(g, P, False)


@glyph("parenright", 0x29)
def _parenright(g, P):
    _paren(g, P, True)


def _bracket(g, P, right):
    top, bot = P.asc + 20, P.desc * 0.75
    w = P.sv * 2.2
    sv = P.sv * 0.95
    if right:
        g.add(rect(w - sv, bot, w, top), rect(0, top - P.sb, w, top), rect(0, bot, w, bot + P.sb))
    else:
        g.add(rect(0, bot, sv, top), rect(0, top - P.sb, w, top), rect(0, bot, w, bot + P.sb))
    g.ls = g.rs = "p"


@glyph("bracketleft", 0x5B)
def _bracketleft(g, P):
    _bracket(g, P, False)


@glyph("bracketright", 0x5D)
def _bracketright(g, P):
    _bracket(g, P, True)


@glyph("slash", 0x2F)
def _slash(g, P):
    top, bot = P.asc, P.desc * 0.6
    w = (top - bot) * 0.36
    g.diag(0, bot, w, top, P.sh * 1.1, bot, top)
    g.ls = g.rs = "d"


@glyph("plus", 0x2B)
def _plus(g, P):
    y = _op_y(P)
    hw = P.ow * 0.46
    g.add(rect(0, y - P.sb / 2, 2 * hw, y + P.sb / 2))
    g.add(rect(hw - P.sb / 2, y - hw, hw + P.sb / 2, y + hw))
    g.ls = g.rs = "p"


@glyph("minus", 0x2212)
def _minus(g, P):
    y = _op_y(P)
    hw = P.ow * 0.46
    g.add(rect(0, y - P.sb / 2, 2 * hw, y + P.sb / 2))
    g.ls = g.rs = "p"


@glyph("equal", 0x3D)
def _equal(g, P):
    y = _op_y(P)
    hw = P.ow * 0.46
    gap = P.sb * 0.85
    g.add(rect(0, y + gap / 2, 2 * hw, y + gap / 2 + P.sb))
    g.add(rect(0, y - gap / 2 - P.sb, 2 * hw, y - gap / 2))
    g.ls = g.rs = "p"


@glyph("multiply", 0xD7)
def _multiply(g, P):
    y = _op_y(P)
    r = P.ow * 0.32
    g.add(seg(-r, y - r, r, y + r, P.sb))
    g.add(seg(-r, y + r, r, y - r, P.sb))
    # Same spacing box as + - = /, so all the operators share one advance.
    # lref is a whole unit, so the advance rounds the same way as for +.
    g.lref = -round(P.ow * 0.46)
    g.rref = g.lref + 2 * P.ow * 0.46
    g.ls = g.rs = "p"


@glyph("divide", 0xF7)
def _divide(g, P):
    y = _op_y(P)
    hw = P.ow * 0.46
    g.add(rect(0, y - P.sb / 2, 2 * hw, y + P.sb / 2))
    # The dots end where the arms of + end (y +- hw), so the ink of / and +
    # has the same height. The dot shrinks if the gap to the bar would fall
    # under half the bar thickness.
    r = min(P.dot_r * 0.9, (hw - P.sb / 2 - P.sb * 0.5) / 2)
    g.add(dot(hw, y + hw - r, r))
    g.add(dot(hw, y - hw + r, r))
    g.ls = g.rs = "p"


def _angle(g, P, right):
    """< and >: two arms with square ends that meet in a mitred vertex. The
    miter is cut flat half a stroke past the vertex, so every end is square
    and the ink reaches as far as the old round vertex did."""
    y = _op_y(P)
    h = P.ow * 0.40
    w = P.ow * 0.70
    t = P.sb / 2
    L = math.hypot(w, h)
    nx, ny = -h / L * t, w / L * t          # normal of the upper arm, up and left
    sa = h / L                               # sine of the half angle at the vertex
    ox, ix = -t / sa, t / sa                 # outer and inner miter points (x)
    pts = [(ox, y), (w + nx, y + h + ny), (w - nx, y + h - ny), (ix, y),
           (w - nx, y - h + ny), (w + nx, y - h - ny)]
    p = newpath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    p.close()
    p = clip(p, -5000, 5000, -t, 5000)
    if right:
        p = xform(p, (-1, 0, 0, 1, w, 0))
    g.add(p)
    # Same spacing box as + - = /, centered on the ink (flat vertex cut at
    # -t, arm ends at w + h / L * t). lref is a whole unit, so the advance
    # rounds the same way as for +.
    mid = (-t + w + h / L * t) / 2
    if right:
        mid = w - mid
    g.lref = round(mid - P.ow * 0.46)
    g.rref = g.lref + 2 * P.ow * 0.46
    g.ls = g.rs = "p"


@glyph("less", 0x3C)
def _less(g, P):
    _angle(g, P, False)


@glyph("greater", 0x3E)
def _greater(g, P):
    _angle(g, P, True)


@glyph("percent", 0x25)
def _percent(g, P):
    C = P.cap
    w = C * 0.86
    r = C * 0.15
    th = P.sh * 0.85
    # The rings overshoot the cap height and the baseline by P.o, as the
    # round figures do.
    g.add(ring(r + th / 2, C + P.o - r - th / 2, r, r, th, th))
    g.add(ring(w - r - th / 2, -P.o + r + th / 2, r, r, th, th))
    g.diag(w * 0.12, 0, w * 0.88, C, P.sh, 0, C)
    g.ls = g.rs = "p"


@glyph("asterisk", 0x2A)
def _asterisk(g, P):
    # Bold: longer arms and a lighter stroke, so the star keeps open spaces
    # between its arms.
    cx, cy = 0, P.cap * 0.74
    r, th = wt(P, P.cap * 0.17, P.cap * 0.21), wt(P, P.sb * 0.75, P.sb * 0.68)
    for a in (90, 30, 150):
        t = math.radians(a)
        g.add(seg(cx - r * math.cos(t), cy - r * math.sin(t),
                  cx + r * math.cos(t), cy + r * math.sin(t), th))
    g.ls = g.rs = "p"


@glyph("numbersign", 0x23)
def _numbersign(g, P):
    C = P.cap
    w = C * 0.78
    th = P.sb * 0.9
    for x in (w * 0.36, w * 0.72):
        g.diag(x - w * 0.08, 0, x + w * 0.04, C * 0.9, th, 0, C * 0.9)
    for y in (C * 0.30, C * 0.60):
        g.add(rect(0, y - th / 2, w, y + th / 2))
    g.ls = g.rs = "p"


@glyph("underscore", 0x5F)
def _underscore(g, P):
    g.add(rect(0, -P.sb - 60, P.ow * 1.1, -60))
    g.ls = g.rs = "z"


@glyph("dollar", 0x24)
def _dollar(g, P):
    s = Glyph(P)
    sw = P.cap * wt(P, 0.56, 0.64)
    _s_shape(s, P, P.cap * 0.86, sw, P.o)
    path = xform(s.path(), (1, 0, 0, 1, 0, P.cap * 0.07))
    g.add(path)
    cx = sw / 2
    x0, x1 = cx - P.sh * 0.5, cx + P.sh * 0.5
    # The bar is two stubs, above and below the S, so the counters stay
    # open. Each stub runs half a stroke into the S.
    b = bounds(path)
    g.add(rect(x0, -P.cap * 0.06, x1, b[1] + P.sh * 0.5))
    g.add(rect(x0, b[3] - P.sh * 0.5, x1, P.cap * 1.04))
    g.tab = True


@glyph("ampersand", 0x26)
def _ampersand(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    w = C * 0.80
    # Heavier weights: the upper loop grows with the extra stem weight (and
    # drops by as much, so its top stays put), so its counter stays open.
    gx, gy = (sv - P.svr) * 0.40, (sv - P.svr) * 0.25
    cxu, cyu, rxu, ryu = w * 0.38, C * 0.77 - gy, w * 0.17 + gx, C * 0.16 + gy
    wu = sv * 0.9
    shu = sh
    # Leg from the lower left of the loop to the foot at the right. It starts
    # inside the loop stroke and loses only the loop's counter, so it leaves
    # the loop with no step at either edge.
    xa, ya = cxu - rxu * 0.55, cyu - ryu * 0.85
    xf = w - sv * 0.45
    lw = sv * 0.92
    # The left edge of the leg is a tangent of the loop's outer edge, and the
    # leg starts at the height of the point of contact, so the loop runs into
    # the leg with no step. With the start at xa (the 1.000 start) the edge
    # missed the tangent, and the leg's corner stood 0.3 to 3.0 units outside
    # the loop (Regular to Bold). The leg starts at xs, where its edge touches.
    # The lower bowl below still starts from xa, so its outline is the same.
    ox, oy = rxu + wu / 2, ryu + shu / 2

    def leg_edge(x):
        ux, uy = _v_unit((xf - x, -ya))
        mx, my = uy, -ux                   # the outward normal of the left edge
        h = math.hypot(ox * mx, oy * my)   # center of the loop to its tangent with that normal
        return (x - cxu) * mx + (ya - cyu) * my + lw / 2 - h, cyu + oy * oy * my / h

    lo, hi = xa - AMP_LEG_REACH, xa + AMP_LEG_REACH
    if not leg_edge(lo)[0] > 0 > leg_edge(hi)[0]:
        raise SystemExit("ampersand: the leg edge does not reach the loop within AMP_LEG_REACH")
    for _ in range(50):
        mid = (lo + hi) / 2
        if leg_edge(mid)[0] > 0:
            lo = mid
        else:
            hi = mid
    xs = (lo + hi) / 2
    yt = leg_edge(xs)[1]                   # height of the point of contact
    full = seg(xs, ya, xf, 0, lw, lw * 1.5, lw * 2)
    # The part of the leg above yt that the static build keeps (inside
    # the loop's outer edge, outside its counter) lies inside the loop
    # stroke, and the counter lies above yt. So the leg below yt, plus
    # the ring, is the same shape with no boolean operation.
    leg = clip(full, 0, yt)
    g.add(ring(cxu, cyu, rxu, ryu, wu, shu), leg)
    # Lower bowl and tail: one stroke. The tail leaves the bowl on the bowl's
    # own tangent, so there is no corner where they meet.
    rxl, ryl = w * 0.32, C * 0.28 - (-P.o + sh / 2)
    cxl, cyl = w * 0.40, C * 0.28
    te = 345
    # The bowl starts where its centerline crosses the leg's centerline, so
    # its cut end lies inside the leg and leaves no spur.
    def off(t):
        x, y = _pt(cxl, cyl, rxl, ryl, math.radians(t))
        return (x - xa) * (0 - ya) - (y - ya) * (xf - xa)
    lo, hi = 60.0, 150.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if (off(lo) > 0) == (off(mid) > 0):
            lo = mid
        else:
            hi = mid
    bowl = ell_pts(cxl, cyl, rxl, ryl, (lo + hi) / 2, te, AMP_BOWL_N)
    t = math.radians(te)
    d0 = _v_unit((-rxl * math.sin(t), ryl * math.cos(t)))
    p0, p3 = bowl[-1], (w - sv * 0.1, C * 0.47)
    k = math.hypot(*_v_sub(p3, p0)) * 0.4
    u3 = _v_unit(_v_sub(p3, p0))
    tail = bez_pts(p0, (p0[0] + d0[0] * k, p0[1] + d0[1] * k), (p3[0] - u3[0] * k * 0.5, p3[1] - u3[1] * k * 0.5), p3, 16)
    # The bowl breaks into AMP_RUNS runs and the tail into two, each run one
    # cubic (stroke(fixed=True)), so the masters split the outline at the
    # same places and the middle weights have no facets.
    nb, nt = len(bowl) - 1, len(tail) - 1
    brk = [nb * k // AMP_RUNS for k in range(1, AMP_RUNS)] + [nb, nb + nt // 2]
    g.add(stroke(bowl[:-1] + tail, pen_width(sv, sh), smooth=brk, fixed=True))
    g.ls = g.rs = "o"


AMP_BOWL_N = 80    # variable build: centerline points on the lower bowl of the ampersand
AMP_LEG_REACH = 20  # ampersand: most that the leg start moves to make its left edge a tangent of the loop
AMP_RUNS = 6       # variable build: single-cubic runs on that bowl


@glyph("at", 0x40)
def _at(g, P):
    C, sv, sh = P.cap, P.sv * 0.8, P.sh * 0.85
    w = C * 1.08
    cx, cy = w / 2, C * 0.40
    rx, ry = w / 2 - sv / 2, C * 0.52
    ci = cx - rx * 0.08
    rxi, ryi = rx * 0.34, ry * 0.36
    g.add(ring(ci, cy, rxi, ryi, sv, sh))
    xs = ci + rxi + sv * 0.1
    g.add(rect(xs - sv / 2, cy, xs + sv / 2, cy + ryi + sh / 2))
    x0 = cx + rx
    r2 = (x0 - xs) / 2
    g.add(arc(xs + r2, cy, r2, ryi * 0.9, 180, 360, sv, sh))
    g.add(arc(cx, cy, rx, ry, 0, 318, sv, sh))
    g.ls = g.rs = "o"


@glyph("cent", 0xA2)
def _cent(g, P):
    s = Glyph(P)
    GLYPHS["c"][1](s, P)
    g.add(s.path())
    cx = s.ax
    x0, x1 = cx - P.sh * 0.42, cx + P.sh * 0.42
    # Two stubs, above and below the c, so the counter stays open. The stubs
    # reach 70 past the c at wght 400 and 110 at wght 700, so at small sizes
    # the sign does not read as c with a cedilla.
    b = bounds(s.path())
    reach = wt(P, 70, 110)
    g.add(rect(x0, -reach, x1, b[1] + P.sh * 0.5))
    g.add(rect(x0, b[3] - P.sh * 0.5, x1, P.xh + reach))
    g.tab = True


@glyph("backslash", 0x5C)
def _backslash(g, P):
    top, bot = P.asc, P.desc * 0.6
    w = (top - bot) * 0.36
    g.diag(w, bot, 0, top, P.sh * 1.1, bot, top)
    g.ls = g.rs = "d"


def _brace(g, P, right):
    top, bot = P.asc + 20, P.desc * 0.75
    mid = (top + bot) / 2
    r = P.sv * 0.75
    c = r * 2
    # The strokes grow at half the rate of the stems, so the braces stay
    # light at heavy weights.
    pw = pen_width(0.9 * (P.svr + (P.sv - P.svr) * 0.5), P.shr + (P.sh - P.shr) * 0.5)
    # Each end runs one unit on along its tangent, so every end cut is exactly
    # vertical. At the middle point only the upper stroke runs on: its cut is
    # the point, and the lower stroke's end lies inside it, so the two cuts
    # never coincide.
    up = ([(c + r + 1, top)] + ell_pts(c + r, top - r, r, r, 90, 180)[:-1]
          + ell_pts(c - r, mid + r, r, r, 0, -90) + [(c - r - 1, mid)])
    dn = (ell_pts(c - r, mid - r, r, r, 90, 0)[:-1]
          + ell_pts(c + r, bot + r, r, r, 180, 270) + [(c + r + 1, bot)])
    path = union([stroke(up, pw), stroke(dn, pw)])
    if right:
        # Mirrored about a whole unit, so points that round together in the
        # left brace round together in the right one.
        b = bounds(path)
        path = xform(path, (-1, 0, 0, 1, round(b[0] + b[2]), 0))
    g.add(path)
    g.ls = g.rs = "p"


@glyph("braceleft", 0x7B)
def _braceleft(g, P):
    _brace(g, P, False)


@glyph("braceright", 0x7D)
def _braceright(g, P):
    _brace(g, P, True)


@glyph("bar", 0x7C)
def _bar(g, P):
    g.add(rect(0, P.desc * 0.75, P.sv * 0.8, P.asc + 20))
    g.ls = g.rs = "s"


@glyph("asciicircum", 0x5E)
def _asciicircum(g, P):
    C = P.cap
    hw = P.ow * 0.34
    w = P.sb * 0.9
    # The legs end in square cuts across the stroke. Only the apex is cut
    # flat at the cap height.
    g.addc(union([seg(0, C * 0.52, hw, C, w, 0, w), seg(2 * hw, C * 0.52, hw, C, w, 0, w)]), -5000, C)
    g.ls = g.rs = "p"


@glyph("asciitilde", 0x7E)
def _asciitilde(g, P):
    th = P.sb * 0.9
    tw = P.ow * 0.9 - th
    amp = 38
    y = _math_y(P)
    n = 48
    pts = [(tw * i / n, y + amp * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    g.add(stroke(pts, th, caps=True))
    g.ls = g.rs = "p"


def _chevrons(g, P, right, count):
    h = P.xh * 0.21
    w = P.xh * 0.22
    y = P.xh * 0.48
    th = P.sb * 0.85
    # The second chevron sits far enough right that the two never touch: the
    # step is at least 1.45 times the horizontal width of an arm at this weight.
    step = max(w * 1.25, (th * 1.45) / math.sin(math.atan2(h, w)))
    for k in range(count):
        x = k * step
        if right:
            g.add(seg(x, y + h, x + w, y, th), seg(x, y - h, x + w, y, th), dot(x + w, y, th / 2))
        else:
            g.add(seg(x + w, y + h, x, y, th), seg(x + w, y - h, x, y, th), dot(x, y, th / 2))
    g.ls = g.rs = "p"


@glyph("guillemotleft", 0xAB)
def _guillemotleft(g, P):
    _chevrons(g, P, False, 2)


@glyph("guillemotright", 0xBB)
def _guillemotright(g, P):
    _chevrons(g, P, True, 2)


@glyph("guilsinglleft", 0x2039)
def _guilsinglleft(g, P):
    _chevrons(g, P, False, 1)


@glyph("guilsinglright", 0x203A)
def _guilsinglright(g, P):
    _chevrons(g, P, True, 1)


@glyph("quotesinglbase", 0x201A)
def _quotesinglbase(g, P):
    _comma_shape(g, P, -P.o / 2)
    g.ls = g.rs = "p"


@glyph("quotedblbase", 0x201E)
def _quotedblbase(g, P):
    _comma_shape(g, P, -P.o / 2)
    s = Glyph(P)
    _comma_shape(s, P, -P.o / 2)
    g.add(xform(s.path(), (1, 0, 0, 1, P.dot_r * 2.6, 0)))
    g.ls = g.rs = "p"


@glyph("ellipsis", 0x2026)
def _ellipsis(g, P):
    r = P.dot_r
    for k in range(3):
        g.add(dot(r + k * r * 3.4, r - P.o / 2, r))
    g.ls = g.rs = "p"


@glyph("bullet", 0x2022)
def _bullet(g, P):
    g.add(dot(0, _math_y(P), P.dot_r * 1.45))
    g.ls = g.rs = "p"


@glyph("periodcentered", 0xB7)
def _periodcentered(g, P):
    g.add(dot(0, _math_y(P), P.dot_r))
    g.ls = g.rs = "p"


@glyph("degree", 0xB0)
def _degree(g, P):
    r = P.cap * 0.12
    th = P.sh * 0.8
    g.add(ring(0, P.cap + P.o - r - th / 2, r, r, th, th))   # overshoots like the round figures
    g.ls = g.rs = "p"


def _ordinal(g, P, letter):
    """Spanish and Portuguese ordinal indicators: a small o or single-story a
    over an underline, raised so the letter tops out at cap height. The small
    letter is drawn with the same bowl and stem as the full one, at 62 percent
    of the x-height, with strokes at 72 percent, so it does not look thin."""
    # Bold: strokes at ORD_BOLD_KW of the Bold weight, so the small counters
    # (above all the bowl of the a, which meets its stem) stay open.
    k, kw = 0.62, wt(P, 0.72, ORD_BOLD_KW)
    Q = SimpleNamespace(**vars(P))
    Q.xh = round(P.xh * k)
    Q.o = P.o * k
    Q.sv, Q.sh, Q.sb = P.sv * kw, P.sh * kw, P.sb * kw
    Q.ow = 2 * Q.sv + P.co * k
    Q.rw = Q.bw = Q.ow * ROUND_W
    s = Glyph(Q)
    if letter == "a":
        bw = Q.bw
        s.bowl(0, bw, join="r")
        s.add(rect(bw - Q.sv, 0, bw, Q.xh))
        width = bw
    else:
        width = Q.rw
        s.bowl(0, width)
    base = P.cap - Q.xh
    g.add(xform(s.path(), (1, 0, 0, 1, 0, base)))
    # The white over the underline is at least ORD_GAP units, so it stays
    # open (one pixel or more) at 16 to 20 px.
    gap = max(P.sb * 0.55, ORD_GAP)
    g.add(rect(0, base - Q.o - gap - Q.sb, width, base - Q.o - gap))
    g.ls = g.rs = "o"
    g.ax = width / 2


ORD_BOLD_KW = 0.60   # Bold ordinals: stroke weight relative to the Bold strokes
ORD_GAP = 60         # least white between the ordinal letter and its underline


@glyph("ordfeminine", 0xAA)
def _ordfeminine(g, P):
    _ordinal(g, P, "a")


@glyph("ordmasculine", 0xBA)
def _ordmasculine(g, P):
    _ordinal(g, P, "o")


# Spacing forms of the accents.
SPACING_MARKS = [("grave", 0x60, "grave"), ("dieresis", 0xA8, "dieresis"), ("macron", 0xAF, "macron"),
                 ("acute", 0xB4, "acute"), ("cedilla", 0xB8, "cedilla"), ("circumflex", 0x2C6, "circumflex"),
                 ("caron", 0x2C7, "caron"), ("breve", 0x2D8, "breve"), ("tilde", 0x2DC, "tilde"),
                 # GF Latin Core
                 ("dotaccent", 0x2D9, "dotaccent"), ("ring", 0x2DA, "ring"), ("ogonek", 0x2DB, "ogonek"),
                 ("hungarumlaut", 0x2DD, "hungarumlaut")]


# --------------------------------------------------------------------------
# Letters for family languages
# --------------------------------------------------------------------------

def _draw(name, P):
    """The glyph of that name in the set of P, drawn alone."""
    s = Glyph(P)
    DRAWINGS[P.forms.get(name, name)](s, P)
    return s


@glyph("uni0237", 0x237)
def _dotlessj(g, P):
    sv = P.sv
    rj = rad(P, 1.4)
    ry = -P.desc * 0.42
    cy = P.desc + ry + P.sh / 2
    x0 = sv / 2 - su(P, 0.5)      # as on j
    g.stem(x0, cy, P.xh, top="L")
    g.add(arc(x0 - rj, cy, rj, ry, 198, 360, sv, P.sh))
    g.lref = x0 - sv / 2
    g.overhang = True
    g.rref, g.ls, g.rs, g.ax = x0 + sv / 2, "d", "s", x0


@glyph("AE", 0xC6)
def _AE(g, P):
    C, sv = P.cap, P.sv
    aw = cw(P, C * 1.02, 2)
    w = sv * 0.95
    xm = aw * 0.45
    hw = hwidth(0, 0, xm, C, w)
    a = hw / 2
    g.diag(a, 0, xm + w * 0.3, C, w, 0, C)
    g.slab(a, 0, hw, P.sl * 0.8, top=False)
    xs = xm + sv * 0.2
    g.add(rect(xs, 0, xs + sv, C))
    yb = C * 0.28
    xl = a + (xm - a) * (yb / C)
    g.add(rect(xl, yb, xs + 1, yb + P.sb))
    g.add(rect(xs, C - P.sb, aw, C), rect(xs, 0, aw, P.sb))
    g.add(rect(xs, C * 0.51 - P.sb / 2, xs + (aw - xs) * 0.86, C * 0.51 + P.sb / 2))
    g.beak(aw, C, "r", False)
    g.beak(aw, 0, "r", True)
    g.ax = aw * 0.6


@glyph("ae", 0xE6)
def _ae(g, P):
    # The single-story a and the e share one straight stem. The stem stands
    # at the full x-height with square shoulders above both bowls, so ae
    # never reads as oe. The e starts AE_INSET inside the stem's left edge, so
    # its outer curve stays inside the stem and never crosses the counter of
    # the a at a shallow angle.
    sv = P.sv
    bw = P.bw * 0.92
    g.bowl(0, bw, join="r")
    g.add(rect(bw - sv, 0, bw, P.xh + AE_STEM_TOP))
    e = _draw("e", P)
    g.add(xform(e.path(), (1, 0, 0, 1, bw - sv + AE_INSET, 0)))


AE_INSET = 2        # ae oe: the e starts this far inside the shared stroke's left edge
AE_STEM_TOP = 12    # ae: stem top above the x-height (the bowl overshoot)


@drawing("ae.book")
def _ae_book(g, P):
    # The ae of the sets whose default a is the two-story a (Primary Book,
    # Reader): the hook and the bowl of that a (_a_book) and the e share one
    # straight stem. The stem ends on the baseline with no exit stroke and
    # no foot serif, because the e joins it there. The hook leaves the top
    # of the stem to the left and the e leaves it to the right, and the two
    # meet over the stem in a plain corner. The e starts AE_INSET inside the
    # stem's left edge, as in the ae of the single-story a. The stem ends
    # flat on the baseline, so the heavier weights lose the overshoot under
    # the small bowl, as the two-story a with a foot serif does (_a_book):
    # the bowl then meets the stem above its foot at a plain corner.
    sv, sh = P.sv, P.sh
    w = P.bw * 0.9
    xs = w - sv / 2
    rh = (w - sv) / 2 * 0.95
    ryh = rh * 0.78
    cyh = P.xh + P.o - sh / 2 - ryh
    g.add(arc(xs - rh, cyh, rh, ryh, 0, 152 - (P.aperture - 4), sv, sh))
    g.bowl(0, w, -wt(P, P.o, 0), P.xh * 0.6, join="r")
    g.add(rect(w - sv, 0, w, cyh))
    e = _draw("e", P)
    g.add(xform(e.path(), (1, 0, 0, 1, w - sv + AE_INSET, 0)))


@glyph("OE", 0x152)
def _OE(g, P):
    C, sv = P.cap, P.sv
    ow = cw(P, C * 0.78, 1.5)
    g.bowl(0, ow, -P.o, C + P.o)
    xs = ow - sv
    g.add(rect(xs, 0, ow, C))
    ew = C * 0.48
    g.add(rect(xs, C - P.sb, xs + ew, C), rect(xs, 0, xs + ew, P.sb))
    g.add(rect(xs, C * 0.51 - P.sb / 2, xs + ew * 0.86, C * 0.51 + P.sb / 2))
    g.beak(xs + ew, C, "r", False)
    g.beak(xs + ew, 0, "r", True)
    g.ax = (xs + ew) / 2


@glyph("oe", 0x153)
def _oe(g, P):
    sv = P.sv
    ow = P.ow * 0.92
    g.bowl(0, ow)
    # The left side of the e lies on the right side of the o. Its outer curve
    # starts AE_INSET inside the o stroke and never crosses the o counter, so
    # the shared stroke has no shallow kinks.
    e = _draw("e", P)
    g.add(xform(e.path(), (1, 0, 0, 1, ow - sv + AE_INSET, 0)))


# --------------------------------------------------------------------------
# GF Latin Core: the letters and signs Google Fonts asks every Latin family
# to cover. Each one is drawn from the same strokes as the letters above.
# --------------------------------------------------------------------------

CORE_BAR = 0.90   # bars on Ð Đ đ Ħ ħ and the slashes on Ł ł: thickness relative to P.sb


def _cross_bar(g, P, x0, x1, y):
    t = P.sb * CORE_BAR
    g.add(rect(x0, y - t / 2, x1, y + t / 2))


@glyph("Eth", 0xD0)
def _Eth(g, P):
    GLYPHS["D"][1](g, P)
    # The bar crosses the stem at mid height and stops inside the bowl.
    _cross_bar(g, P, -P.sv * 0.75, P.sv * 1.95, P.cap * 0.5)


@glyph("Dcroat", 0x110)
def _Dcroat(g, P):
    _Eth(g, P)


@glyph("dcroat", 0x111)
def _dcroat(g, P):
    GLYPHS["d"][1](g, P)
    xs = P.bw - P.sv / 2
    _cross_bar(g, P, xs - P.sv * 1.45, xs + P.sv * 1.05, P.xh + (P.asc - P.xh) * 0.50)


@glyph("Hbar", 0x126)
def _Hbar(g, P):
    GLYPHS["H"][1](g, P)
    hw = g.rref
    _cross_bar(g, P, -P.sv * 0.30, hw + P.sv * 0.30, P.cap * 0.76)


@glyph("hbar", 0x127)
def _hbar(g, P):
    GLYPHS["h"][1](g, P)
    xl = P.sv / 2
    _cross_bar(g, P, xl - P.sv * 1.05, xl + P.sv * 1.45, P.xh + (P.asc - P.xh) * 0.50)


@glyph("Lslash", 0x141)
def _Lslash(g, P):
    GLYPHS["L"][1](g, P)
    x = P.sv / 2
    g.add(seg(x - P.sv * 0.95, P.cap * 0.34, x + P.sv * 1.15, P.cap * 0.58, P.sb * CORE_BAR))


@glyph("lslash", 0x142)
def _lslash(g, P):
    GLYPHS["l"][1](g, P)
    x = P.sv / 2
    g.add(seg(x - P.sv * 1.00, P.asc * 0.40, x + P.sv * 1.00, P.asc * 0.62, P.sb * CORE_BAR))


def _slashed(g, P, bowl_w, y0, y1):
    """Ø ø: the bowl with a straight stroke from the lower left to the upper
    right. The stroke runs a little past the bowl at both ends."""
    g.add(seg(bowl_w * 0.08, y0, bowl_w * 0.92, y1, P.sh * 1.05))


@glyph("Oslash", 0xD8)
def _Oslash(g, P):
    GLYPHS["O"][1](g, P)
    ow = bounds(union(g.parts))[2]
    _slashed(g, P, ow, -P.o - 40, P.cap + P.o + 40)


@glyph("oslash", 0xF8)
def _oslash(g, P):
    GLYPHS["o"][1](g, P)
    ow = P.rw
    _slashed(g, P, ow, -P.o - 40, P.xh + P.o + 40)


@glyph("Thorn", 0xDE)
def _Thorn(g, P):
    # The stem of P with the bowl moved down to the middle of the cap height.
    C, sv, sh = P.cap, P.sv, P.sh
    pw = cw(P, C * 0.64, 1.5)
    g.stem(sv / 2, 0, C, top="B", bot="B")
    y0, y1 = C * 0.19, C * 0.81
    xb = sv + (pw - sv) * 0.30
    g.add(rect(0, y1 - sh, xb + 10, y1))
    g.add(rect(0, y0, xb + 10, y0 + sh))
    ry = (y1 - sh / 2 - (y0 + sh / 2)) / 2
    g.add(arc(xb, y0 + sh / 2 + ry, pw - sv / 2 - xb, ry, -90, 90, sv, sh))
    g.lref, g.ls, g.ax = 0, "s", pw / 2


@glyph("thorn", 0xFE)
def _thorn(g, P):
    # The ascender of b and the descender of p on one stem, with the p bowl.
    g.stem(P.sv / 2, P.desc, P.asc, top="L", bot="B")
    cx, *_ = g.bowl(0, P.bw, join="l")
    g.lref, g.ls, g.ax = 0, "s", cx


@glyph("eth", 0xF0)
def _eth(g, P):
    # The o bowl, and one stroke that leaves its right side and curls up and
    # back to the left over the bowl, with a short crossing stroke.
    sv, sh = P.sv, P.sh
    ow = P.rw
    cx, cy, rx, ry = g.bowl(0, ow)
    top = P.asc - sh / 2
    p0 = (cx + rx, cy)
    p3 = (cx - rx * 0.30, top)
    pts = bez_pts(p0, (cx + rx * 1.02, cy + ry * 1.9), (cx + rx * 0.55, top), p3, 40)
    # The end runs one unit on along its horizontal tangent, so the end cut
    # is exactly vertical.
    pts.append((p3[0] - 1, top))
    g.add(stroke(pts, pen_width(sv, sh)))
    # The crossing stroke is centered on the rising stroke, low on the ascender.
    yb = P.xh + (P.asc - P.xh) * 0.36
    xb = min(pts, key=lambda q: abs(q[1] - yb) if q[0] > cx else 1e9)[0]
    g.add(seg(xb - rx * 0.62, yb - 30, xb + rx * 0.50, yb + 30, P.sb * 0.85))
    g.ax = cx


def _clear_end(cx, rx, sv):
    """Start angle of a lower bowl that runs from its bottom left round to its
    top: as far left as it can go while its outer edge stays 0.8 stem widths
    clear of the stem (whose right edge is at sv)."""
    a = -180.0
    while a < -60 and cx + rx * math.cos(math.radians(a)) - sv / 2 < sv * 1.8:
        a += 1
    return a


GERMANDBLS_RUN = 5   # ß: see _germandbls()


@glyph("germandbls", 0xDF)
def _germandbls(g, P):
    # One stroke: the stem rises, turns over a small upper bowl into a waist,
    # and a wider lower bowl ends on the baseline clear of the stem.
    # The upper bowl ends at its bottom and the lower bowl starts at its top,
    # both on the same vertical line through the waist, with the same
    # thickness there. Their ends make one flat cut, as in the 3, with no
    # step, no spur, and no kink at any weight. The lower bowl is a fitted
    # stroke, so its end is a plain cut across the stroke, clear of the stem.
    sv, sh = P.sv, P.sh
    w = P.nw * 1.02
    xs = sv / 2
    ru = (w * 0.80 - sv) / 2
    yw = P.xh * 0.98
    ryu = (P.asc - sh / 2 - yw) / 2
    cyu = yw + ryu
    g.stem(xs, 0, cyu, bot="B")
    g.add(arc(xs + ru, cyu, ru, ryu, -90, 180, sv, sh))
    xw = xs + ru
    rxl = w - sv / 2 - xw
    ryl = (yw - (-P.o + sh / 2)) / 2
    cyl = yw - ryl
    # The lower bowl runs on GERMANDBLS_RUN units to the left along its
    # tangent: its cut is the waist, and the end of the upper bowl lies inside
    # it, so the two cuts never coincide. The run is longer than the 3 units
    # within which the static clean-up merges points, so the cut stays
    # exactly vertical.
    run = [(xw - GERMANDBLS_RUN, yw)]
    lo = run + ell_pts(xw, cyl, rxl, ryl, 90, _clear_end(xw, rxl, sv), 60)
    g.add(stroke(lo, pen_width(sv, sh)))
    g.lref, g.ls, g.rs, g.ax = 0, "s", "o", w / 2


@glyph("uni1E9E", 0x1E9E)
def _Germandbls(g, P):
    # Capital sharp s: a stem that turns into a flat top, a diagonal down to
    # the middle, and a lower bowl like the bowl of B.
    C, sv, sh = P.cap, P.sv, P.sh
    w = cw(P, C * 0.74, 1.5)
    xs = sv / 2
    R = rad(P, 1.2)
    cy = C - sh / 2 - R
    g.stem(xs, 0, cy, bot="B")
    g.add(arc(xs + R, cy, R, R, 90, 180, sv, sh))
    xt = w * 0.86
    ym = C * 0.56
    xm = w * 0.48
    # The top bar ends where the diagonal's center line meets the cap height,
    # in the middle of the diagonal's flat top, so the top edge is one level
    # line with no short step at the corner.
    xc = xt + (sh / 2) * (xt - xm) / (C - sh / 2 - ym)
    # The bar ends on the diagonal's center line, slanted with it, so its
    # end lies inside the diagonal at every weight: no nick where the
    # two edges nearly meet and no corner standing out of the diagonal.
    xcb = xt - (sh / 2) * (xt - xm) / (C - sh / 2 - ym)
    bar = newpath()
    bar.moveTo(xs + R, C - sh); bar.lineTo(xcb, C - sh); bar.lineTo(xc, C); bar.lineTo(xs + R, C)
    bar.close()
    g.add(bar)
    # The diagonal runs into the top of the lower bowl and is cut flat at the
    # bowl's inner edge, so its lower end is a clean point with no step, and
    # the flat cut runs into the inner curve on a tangent.
    g.addc(seg(xt, C - sh / 2, xm, ym, sh * 1.15, sh * 2, sh * 2), ym - sh / 2, C)
    rxl = (w - sv / 2) - xm
    ryl = (ym - (-P.o + sh / 2)) / 2
    cyl = ym - ryl
    a0 = _clear_end(xm, rxl, sv)
    # The bowl's start lies on either side of -90 degrees depending on the
    # weight, so arc() would cut it into different pieces at each master.
    # Fixed stops (the start, half way to 0, 0, 90) give both masters the
    # same pieces, and the middle weights have no wobble.
    g.add(arc_stops(xm, cyl, rxl, ryl, [a0, a0 / 2, 0, 90], sv, sh))
    g.lref, g.ls, g.rs, g.ax = 0, "s", "o", w / 2


# Signs ----------------------------------------------------------------------

@glyph("sterling", 0xA3)
def _sterling(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    w = _fbw(P)
    xs = w * 0.36
    R = (w - (xs - sv / 2)) / 2 * 0.80
    cy = C + P.o - sh / 2 - R
    g.add(rect(xs - sv / 2, P.sb * 0.5, xs + sv / 2, cy))
    g.add(arc(xs + R, cy, R, R, 25, 180, sv, sh))
    g.add(rect(0, 0, w, P.sb))
    _cross_bar(g, P, xs - sv * 1.15, xs + sv * 1.55, C * 0.44)
    g.tab = True


@glyph("yen", 0xA5)
def _yen(g, P):
    C, sv = P.cap, P.sv
    yw = _fbw(P) * 1.08
    w = sv * 0.88
    ym = C * 0.44
    hw = hwidth(0, C, yw / 2, ym, w)
    a = hw / 2
    g.diag(a, C, yw / 2, ym, w, ym, C)
    g.diag(yw - a, C, yw / 2, ym, w, ym, C)
    g.stem(yw / 2, 0, ym + hw * 0.3, bot="B")
    e = P.sl * 0.6
    g.slab(a, C, hw, e)
    g.slab(yw - a, C, hw, e)
    for y in (C * 0.33, C * 0.17):
        _cross_bar(g, P, yw * 0.16, yw * 0.84, y)
    g.tab = True


@glyph("Euro", 0x20AC)
def _euro(g, P):
    C, sv, sh = P.cap, P.sv, P.sh
    w = _fbw(P) * 1.04
    ew = w * 0.86
    rx, ry = (ew - sv) / 2, (C + 2 * P.o - sh) / 2
    cx, cy = w - ew / 2, C / 2
    a = 44 + P.aperture
    g.add(arc(cx, cy, rx, ry, a, 360 - a, sv, sh))
    t = P.sb * 0.80
    for y in (C * 0.40, C * 0.60):
        g.add(rect(0, y - t / 2, cx + rx * 0.20, y + t / 2))
    g.tab = True


@glyph("section", 0xA7)
def _section(g, P):
    # Two S curves that share one closed loop in the middle. The upper S runs
    # from its top terminal over a small upper bowl and down its spine into
    # the right side of the loop. The lower S leaves the lower left of the
    # loop on its spine and ends in the bottom terminal. The loop is a ring,
    # and each spine meets it on its own tangent, with the ring's own
    # thickness, so there are no loose terminals and no nicks.
    C, sh = P.cap, P.sh * 0.92
    sv = P.sv * 0.90
    # Heavier weights widen the sign, so the three counters stay open.
    sw = C * 0.50 + (P.sv - P.svr) * 1.6
    cx = sw / 2
    top_c = C * 1.02 + P.o - sh / 2
    bot_c = -C * 0.10 - P.o + sh / 2
    Hc = top_c - bot_c
    ya = top_c - Hc * SECTION_U
    yb = ya - Hc * SECTION_M
    rxm = (sw - P.sv) / 2
    rym = (ya - yb) / 2
    cym = (ya + yb) / 2
    rxu, ryu, cyu = rxm * 0.9, (top_c - ya) / 2, (top_c + ya) / 2
    rxl, ryl, cyl = rxm, (yb - bot_c) / 2, (yb + bot_c) / 2
    g.add(ring(cx, cym, rxm, rym, sv, sh))
    pw = pen_width(sv, sh)

    def on_ring(a, cw):
        """Middle of the ring's ink on the normal at angle a, the ink width
        there, and the travel direction (cw: clockwise)."""
        t = math.radians(a)
        q = _pt(cx, cym, rxm, rym, t)
        n = _v_unit((math.cos(t) / rxm, math.sin(t) / rym))

        def hit(rx, ry, lo, hi):
            # lo lies inside the ellipse, hi outside.
            f = lambda d: ((q[0] + n[0] * d - cx) / rx) ** 2 + ((q[1] + n[1] * d - cym) / ry) ** 2 - 1
            for _ in range(60):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
            return (lo + hi) / 2
        so = hit(rxm + sv / 2, rym + sh / 2, 0.0, 2 * sv)
        si = hit(rxm - sv / 2, rym - sh / 2, -1.5 * sv, 0.0)
        m = (q[0] + n[0] * (so + si) / 2, q[1] + n[1] * (so + si) / 2)
        d = (n[1], -n[0]) if cw else (-n[1], n[0])
        return m, so - si, d

    def hook(arc_pts, p0, d0, m, wm, dm, reverse):
        """arc_pts: the bowl from its terminal to the spine; then a spine from
        p0 (leaving on d0) to the ring point m (arriving on dm)."""
        k = math.hypot(m[0] - p0[0], m[1] - p0[1]) * 0.36
        sp = bez_pts(p0, (p0[0] + d0[0] * k, p0[1] + d0[1] * k), (m[0] - dm[0] * k, m[1] - dm[1] * k), m, 24)
        pts = arc_pts[:-1] + sp + [(m[0] + dm[0] * 2, m[1] + dm[1] * 2)]
        ws = []
        for i, q in enumerate(pts):
            a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            w = pw(b[0] - a[0], b[1] - a[1])
            j = i - (len(arc_pts) - 1)
            if j > 0:
                u = min(1.0, j / (len(sp) - 1))
                u = u * u * (3 - 2 * u)
                w = w + (wm - w) * u
            ws.append(w)
        join = len(arc_pts) - 1          # where the bowl becomes the spine
        # The bowl breaks into three runs and the spine into two, each run
        # one cubic (stroke(fixed=True)), so the masters split the outline
        # at the same places and the middle weights have no facets.
        ns = len(sp) - 1
        brk = [join // 3, 2 * join // 3, join, join + ns // 2]
        if reverse:
            pts, ws = pts[::-1], ws[::-1]
            brk = [len(pts) - 1 - i for i in brk]
        g.add(stroke(pts, ws, smooth=brk, fixed=True))

    # Upper S: terminal at the upper right, bowl over the top to 212 degrees,
    # spine into the ring at 32 degrees, travelling clockwise.
    pu = ell_pts(cx, cyu, rxu, ryu, 36 + P.aperture, 200, S_RUN_N)
    t = math.radians(200)
    d0 = _v_unit((-rxu * math.sin(t), ryu * math.cos(t)))
    m, wm, dm = on_ring(SECTION_JOIN, True)
    hook(pu, pu[-1], d0, m, wm, dm, False)
    # Lower S: leaves the ring at 212 degrees (counterclockwise), spine to
    # the lower bowl at 32 degrees, bowl round to the bottom terminal.
    pl = ell_pts(cx, cyl, rxl, ryl, 20, -148 - P.aperture + wt(P, 0, S_BOLD_TRIM), S_RUN_N)[::-1]
    t = math.radians(20)
    d0 = _v_unit((rxl * math.sin(t), -ryl * math.cos(t)))
    m, wm, dm = on_ring(180 + SECTION_JOIN, False)
    # Drawn from the terminal: the reversed spine arrives at the ring going
    # clockwise from 212 degrees.
    hook(pl, pl[-1], (-d0[0], -d0[1]), m, wm, (-dm[0], -dm[1]), True)
    g.ls = g.rs = "p"


SECTION_U = 0.30    # section sign: share of the centerline height in the upper bowl
SECTION_M = 0.40    # section sign: share in the middle loop
SECTION_JOIN = 12   # section sign: angle on the loop where each spine meets it (and 180 + this)


@glyph("paragraph", 0xB6)
def _paragraph(g, P):
    C = P.cap
    sv = P.sv * 0.80
    w = C * 0.60
    x1, x2 = w * 0.54, w - sv / 2
    yb = P.desc * 0.55
    g.add(rect(x1 - sv / 2, yb, x1 + sv / 2, C))
    g.add(rect(x2 - sv / 2, yb, x2 + sv / 2, C))
    g.add(rect(x1, C - P.sh * 0.9, x2, C))
    ry = C * 0.25
    p = VPath()
    p.moveTo(x1, C)
    _arc_to(p, x1, C - ry, x1, ry, math.pi / 2, 3 * math.pi / 2)
    p.close()
    g.add(p)
    g.ls = g.rs = "p"


def _circled(g, P):
    """Ring for © and ®: as tall as the round capitals."""
    C = P.cap
    th = P.sh * 0.80
    r = (C + 2 * P.o - th) / 2
    cx, cy = r + th / 2, C / 2
    g.add(ring(cx, cy, r, r, th, th))
    g.ls = g.rs = "o"
    g.ax = cx
    return cx, cy, r, th


@glyph("copyright", 0xA9)
def _copyright(g, P):
    cx, cy, r, th = _circled(g, P)
    ri = r * 0.46
    a = 48 + P.aperture
    g.add(arc(cx, cy, ri, ri, a, 360 - a, P.sv * 0.70, th * 0.9))


@glyph("registered", 0xAE)
def _registered(g, P):
    cx, cy, r, th = _circled(g, P)
    sv, t = P.sv * 0.70, th * 0.9
    h = r * 0.98
    x0 = cx - r * 0.36
    y0, y1 = cy - h / 2, cy + h / 2
    g.add(rect(x0, y0, x0 + sv, y1))
    ym = cy - h * 0.05
    xb = x0 + sv + r * 0.16
    g.add(rect(x0, y1 - t, xb, y1), rect(x0, ym, xb, ym + t))
    ryb = (y1 - t / 2 - (ym + t / 2)) / 2
    rxb = r * 0.24
    g.add(arc(xb, ym + t / 2 + ryb, rxb, ryb, -90, 90, sv, t))
    g.add(clip(seg(xb, ym + t / 2, xb + rxb + sv * 0.35, y0, sv, sv, sv), y0, ym + t))


@glyph("uni25CC", 0x25CC)
def _dottedcircle(g, P):
    # Dotted circle: the base that shaping engines show under a mark that has
    # no letter to sit on. Twelve dots on a circle the size of o.
    r = P.xh * 0.42
    cy = P.xh / 2
    for k in range(12):
        t = 2 * math.pi * k / 12
        g.add(dot(r * math.cos(t), cy + r * math.sin(t), P.dot_r * 0.45))
    g.ls = g.rs = "o"


@glyph("trademark", 0x2122)
def _trademark(g, P):
    # T and M at 40 percent of the cap height, hanging from the cap height.
    C = P.cap
    h = C * 0.40
    sv = P.sv * 0.62
    t = P.sb * 0.62
    tw = h * 0.95
    g.add(rect(0, C - t, tw, C))
    g.add(rect(tw / 2 - sv / 2, C - h, tw / 2 + sv / 2, C))
    x0 = tw + h * 0.22
    mw = h * 1.22
    g.add(rect(x0, C - h, x0 + sv, C), rect(x0 + mw - sv, C - h, x0 + mw, C))
    d = sv * 0.95
    g.addc(union([seg(x0 + sv * 0.5, C, x0 + mw / 2, C - h * 0.78, d, d, d),
                  seg(x0 + mw - sv * 0.5, C, x0 + mw / 2, C - h * 0.78, d, d, d)]),
           C - h * 0.86, C, x0, x0 + mw)
    g.ls = g.rs = "p"

# --------------------------------------------------------------------------
# Marks and composites
# --------------------------------------------------------------------------

def _chevron(P, hw, h, w, up=True):
    # The legs run on past the apex far enough that their end caps lie
    # wholly above the flat top cut at every weight, so the outline has the
    # same corners at 400 and 700.
    a = seg(-hw, 0, 0, h, w, w, w * 1.6)
    b = seg(hw, 0, 0, h, w, w, w * 1.6)
    path = clip(union([a, b]), 0, h + w * 0.35)
    path = clip(path, 0, 5000, -hw - w * 0.4, hw + w * 0.4)
    if not up:
        path = xform(path, (1, 0, 0, -1, 0, h + w * 0.35))
    return path


def mark_path(name, P, caps=False, maxw=None):
    """Mark outlines. Top marks sit on y=0. The cedilla hangs from y=0.
    maxw: the widest the ink may be (Bold dotless i, so its marks stay inside
    the advance). The spread of the mark narrows; stroke weights stay."""
    if maxw is None:
        return _mark_path(name, P, caps, 1.0)
    if name == "dieresis":
        r = P.dot_r * 0.92
        half = maxw / 2
        if 2 * (1.9 * r + r) <= maxw:
            return _mark_path(name, P, caps, 1.0)
        # Smaller dots, and the white between them stays one dot radius wide.
        r2 = min(r, half / 2.5)
        c = half - r2
        return union([dot(-c, r2, r2), dot(c, r2, r2)])
    lo, hi = 0.3, 1.0
    p = _mark_path(name, P, caps, 1.0)
    b = bounds(p)
    if b[2] - b[0] <= maxw:
        return p
    for _ in range(30):
        mid = (lo + hi) / 2
        b = bounds(_mark_path(name, P, caps, mid))
        lo, hi = (mid, hi) if b[2] - b[0] <= maxw else (lo, mid)
    return _mark_path(name, P, caps, lo)


def _mark_path(name, P, caps, sq):
    """sq (0..1] narrows the horizontal spread of the mark."""
    sv, sh = P.sv, P.sh
    k = 1.0 if not caps else 0.92
    hk = 1.0 if not caps else 0.82
    if name in ("acute", "grave"):
        wtop, wb = sh * 1.05, sh * 0.6
        s = 1 if name == "acute" else -1
        y0, y1 = wb / 2, 150 * hk - wtop / 2
        # Every weight keeps the Regular angle: the spread follows the height.
        rise_r = 150 * hk - P.shr * 1.05 / 2 - P.shr * 0.6 / 2
        half = P.svr * 0.55 * k * (y1 - y0) / rise_r
        x0, x1 = -half * s * sq, half * s * sq
        return tapered(x0, y0, x1, y1, wb, wtop)
    if name in ("circumflex", "caron"):
        # Heavier weights: the stroke grows more slowly than the letters
        # (toward 0.80 of sh at 700) and the spread grows with the stem, so
        # the counter under the chevron stays open.
        hw = (P.ow * 0.21 * k + (P.sv - P.svr) * 0.5) * sq
        return _chevron(P, hw, 125 * hk, sh * wt(P, 0.95, 0.80), up=name == "circumflex")
    if name == "dieresis":
        r = P.dot_r * 0.92
        return union([dot(-r * 1.9, r, r), dot(r * 1.9, r, r)])
    if name == "macron":
        mw = P.ow * (0.30 if not caps else 0.36) * sq
        return rect(-mw, 0, mw, P.sb * 0.9)
    if name == "breve":
        # A deep bowl with a lighter stroke, so the breve reads as a round
        # cup, clearly not the pointed caron, at small sizes and in Bold.
        rx, ry = P.ow * 0.22 * sq, 90 * hk
        th = min(sh * 0.70, ry * 0.9)
        return arc(0, ry + th / 2, rx, ry, 190, 350, sv * 0.72, th)
    if name == "tilde":
        th = sh * 0.82
        amp = 30 * hk
        # The wave is at least wide enough that its tightest bend has a radius
        # of 0.6 stroke widths, so the inner side of the stroke never folds
        # into a cusp (which would leave a corner in the outline).
        tw = max(P.ow * 0.56 - th, 2 * math.pi * math.sqrt(amp * 0.6 * th))
        n = 40
        pts = [(-tw / 2 + tw * i / n, amp + th / 2 + amp * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
        return stroke(pts, th, caps=True)
    if name == "cedilla":
        th = sh * 0.8
        pts = [(0, 20), (0, -50)] + ell_pts(0, -100, 58, 50, 90, -150)[1:]
        return stroke(pts, th)
    # GF Latin Core marks.
    if name == "dotaccent":
        r = P.dot_r * (0.92 if caps else 1.0)
        return dot(0, r, r)
    if name == "ring":
        r = P.ow * 0.105 * k + (P.sv - P.svr) * 0.25
        th = min(sh * 0.80, r * 1.0)
        return ring(0, r + th / 2, r, r, th, th)
    if name == "hungarumlaut":
        wtop, wb = sh * 0.95, sh * 0.55
        dx = (sv * 0.42 + wtop * 0.75) * k * sq
        parts = []
        for x in (-dx, dx):
            parts.append(tapered(x - sv * 0.42 * k * sq, wb / 2, x + sv * 0.42 * k * sq, 150 * hk - wtop / 2, wb, wtop))
        return union(parts)
    if name == "commaaccent":
        # A comma below the baseline (Romanian s and t; Latvian g k l n).
        # It stays above -290, inside the 300-unit descender of every font.
        s = Glyph(P)
        _comma_shape(s, P, 0)
        b0 = bounds(s.path())
        top = -P.mark_gap * 0.55
        k = min(COMMA_BELOW_K, (290 + top) / (b0[3] - b0[1]))
        c = xform(s.path(), (k, 0, 0, k, 0, 0))
        b = bounds(c)
        return xform(c, (1, 0, 0, 1, -(b[0] + b[2]) / 2 + P.dot_r * 0.25, top - b[3]))
    if name == "commaturned":
        # The comma turned over, above the letter (Latvian g with cedilla).
        s = Glyph(P)
        _comma_shape(s, P, 0)
        c = xform(s.path(), (-COMMA_BELOW_K, 0, 0, -COMMA_BELOW_K, 0, 0))
        b = bounds(c)
        return xform(c, (1, 0, 0, 1, -(b[0] + b[2]) / 2, -b[1]))
    if name == "caronvert":
        # Czech and Slovak d l t L: the caron is a short comma beside the stem.
        s = Glyph(P)
        _comma_shape(s, P, 0)
        c = xform(s.path(), (CARON_VERT_K, 0, 0, CARON_VERT_K, 0, 0))
        b = bounds(c)
        return xform(c, (1, 0, 0, 1, -b[0], -b[3]))
    if name == "ogonek":
        # Hangs from the baseline: down and to the left, then a turn back to
        # the right, as the pen makes it.
        rx, ry = P.ow * 0.17, 80
        pts = [(rx * 0.25, 24)] + ell_pts(0, -ry + 8, rx, ry, 95, 318)
        return stroke(pts, pen_width(sv * 0.78, sh * 0.80))
    raise KeyError(name)


COMMA_BELOW_K = 0.78   # comma below and turned comma: size relative to the comma
CARON_VERT_K = 0.80    # comma caron on d l t L: size relative to the comma
OGONEK_IN = 0.40       # ogonek: share of the stem width it starts inside the letter


# Only the marks that Spanish, French, Hanyu Pinyin, and the phonics vowels need.
TOP_MARKS = {0x300: "grave", 0x301: "acute", 0x302: "circumflex", 0x303: "tilde", 0x304: "macron",
             0x306: "breve", 0x308: "dieresis", 0x30C: "caron",
             # GF Latin Core
             0x307: "dotaccent", 0x30A: "ring", 0x30B: "hungarumlaut"}
BOTTOM_MARKS = {0x327: "cedilla", 0x326: "commaaccent", 0x328: "ogonek"}
ALL_MARKS = {**TOP_MARKS, **BOTTOM_MARKS}


def comb_name(cp):
    n = agl.UV2AGL.get(cp)
    return n if n and n.endswith("comb") else "uni%04X" % cp


# Precomposed letters: only the languages taught in school.
#   Spanish   á é í ó ú ñ ü
#   French    à â ç é è ê ë î ï ô û ù ü ÿ (œ æ are drawn whole, not composed)
#   Pinyin    ā á ǎ à ē é ě è ī í ǐ ì ō ó ǒ ò ū ú ǔ ù ü ǖ ǘ ǚ ǜ
#   Phonics   ā ē ī ō ū ă ĕ ĭ ŏ ŭ (long and short vowels; also Japanese romaji)
_LOWER_LETTERS = ("áéíóúñü" "àâçèêëîïôûùÿ" "āǎēěīǐìōǒòūǔǖǘǚǜ" "ăĕĭŏŭ")
# GF Latin Core: the other precomposed letters in the Google Fonts core set
# (Czech, Danish, German, Hungarian, Latvian, Lithuanian, Polish, Portuguese,
# Romanian, Slovak, Swedish, Turkish, Welsh, and more).
_CORE_LOWER = ("ãäåõöýąćċčďėęğġģįķĺļľńņňőŕřśşšťůűųŵŷźżžșțẁẃẅỳ")
SCHOOL_LETTERS = "".join(dict.fromkeys(_LOWER_LETTERS + _LOWER_LETTERS.upper()
                                       + _CORE_LOWER + _CORE_LOWER.upper() + "\u0130"))
# Letters whose cedilla is drawn as a comma below (Latvian), letters whose
# caron is a comma beside the stem (Czech, Slovak), and g, whose cedilla is a
# turned comma above.
COMMA_CEDILLA = set("GKLNkln")
VERT_CARON = set("dltL")


def decompose(ch):
    d = unicodedata.decomposition(ch)
    if not d or d.startswith("<"):
        return None
    parts = [int(x, 16) for x in d.split()]
    base = chr(parts[0])
    sub = decompose(base)
    if sub:
        return sub[0], sub[1] + parts[1:]
    return base, parts[1:]


def composite_specs():
    """(glyph name, code point, base character, [mark code points])"""
    out, seen = [], set()
    for ch in SCHOOL_LETTERS:
        if ch in seen:
            continue
        seen.add(ch)
        dec = decompose(ch)
        if dec is None:
            continue
        cp = ord(ch)
        out.append((agl.UV2AGL.get(cp) or "uni%04X" % cp, cp, dec[0], dec[1]))
    return out


def anchor_x(g):
    if g.ax is not None:
        return g.ax
    b = bounds(g.path())
    return (b[0] + b[2]) / 2


def ink_x(path, y0, y1, right=True):
    """Extreme ink x in a horizontal band."""
    rows = ink_rows(path, y0, y1, 4)
    xs = [r[1] if right else r[0] for r in rows.values() if r]
    return (max(xs) if right else min(xs)) if xs else None


def ogonek_x(base_name, base, P):
    """x where the ogonek leaves the letter: the middle of the stem on i and
    I, and otherwise a little inside the rightmost ink on the baseline."""
    if base_name in ("i", "I", "dotlessi"):
        return anchor_x(base) + P.sv * 0.10
    rows = ink_rows(base.path(), 0, 24, 2)
    xs = [r[1] for r in rows.values() if r]
    return max(xs) - P.sv * OGONEK_IN


def ogonek_base(base_name, P):
    """The base letter of an ogonek letter in Primary (a i u and the book-style
    a): the stem ends in a plain foot, with no exit stroke and no foot serif,
    and the ogonek hangs from it. An exit stroke and an ogonek would make a
    zigzag. The left side and the stem stay where they are, so the letter
    keeps the base advance and spacing."""
    Q = SimpleNamespace(**vars(P))
    Q.exit, Q.plain_foot = False, True
    return _draw(base_name, Q)


def top_y(g, P):
    if g.band == "c":
        return P.cap
    b = bounds(g.path())
    return P.asc if b[3] > P.xh + 150 else P.xh


# Nothing rises above this line. It is also the ascender in hhea and OS/2.
STACK_LIMIT = 1000


def make_composite(glyphs, name, base_ch, marks, P, maxw=None):
    """Base letter plus marks, drawn as one outline. Returns the glyph.
    maxw limits the ink width of the top marks (see mark_path)."""
    base_name = CHAR_NAME[base_ch]
    tops = [m for m in marks if m in TOP_MARKS]
    # Marks drawn in a local form: (kind, mark name). Every other letter
    # takes the mark's own form from TOP_MARKS and BOTTOM_MARKS.
    top_names = [TOP_MARKS[m] for m in tops]
    bot_names = [BOTTOM_MARKS[m] for m in marks if m in BOTTOM_MARKS]
    vert = False
    if base_ch in VERT_CARON and "caron" in top_names:
        top_names.remove("caron")
        tops = [m for m in tops if m != 0x30C]
        vert = True
    if base_ch in COMMA_CEDILLA:
        bot_names = ["commaaccent" if b == "cedilla" else b for b in bot_names]
    if base_ch == "g" and "cedilla" in bot_names:
        bot_names.remove("cedilla")
        top_names.insert(0, "commaturned")
        tops = [0x327] + tops
    if tops and base_name == "i":
        base_name = "dotlessi"
    if tops and base_name == "j":
        base_name = "uni0237"
    base = glyphs[base_name]
    caps = base.band == "c"
    g = Glyph(P)
    g.name = name
    g.base = base_name
    g.band = base.band
    obase = ogonek_base(base_name, P) if ("ogonek" in bot_names and base.flicked) else base
    g.parts = [obase.path()]
    g.mark_paths = []
    ax = anchor_x(base)
    bx = base.bx if base.bx is not None else ax
    gap = P.mark_gap * (0.8 if caps else 1.0)
    gap2 = P.mark_gap * 0.42
    ty = top_y(base, P)

    def put(path, x, y):
        p = xform(path, (1, 0, 0, 1, x, y))
        g.mark_paths.append(p)
        g.parts.append(p)
        return p

    mks = [mark_path(nm, P, caps, maxw) for nm in top_names]
    if caps and len(mks) > 1:
        # Stacked marks on capitals (Ǖ Ǘ Ǚ Ǜ): tighter gaps, and the marks
        # shrink as far as needed to stay under STACK_LIMIT.
        gap, gap2 = P.mark_gap * 0.55, P.mark_gap * 0.30
        hs = [bounds(m)[3] - bounds(m)[1] for m in mks]
        room = STACK_LIMIT - 4 - ty - gap - gap2 * (len(mks) - 1)
        # The control points of the top mark stay under the limit too (the
        # round end of a slanted mark has them a little above its ink): they
        # count in the glyph's yMax.
        cp = ControlBoundsPen(None)
        mks[-1].draw(cp)
        over = cp.bounds[3] - bounds(mks[-1])[3]
        k = min(1.0, room / sum(hs), (room + 3.5) / (sum(hs) + over))
        if k < 1:
            mks = [xform(m, (k, 0, 0, k, 0, 0)) for m in mks]
    cur = ty + gap
    for mk in mks:
        p = put(mk, ax, cur - bounds(mk)[1])
        cur = bounds(p)[3] + gap2
    g.stack_top = cur - gap2 if mks else None
    for nm in bot_names:
        if nm == "ogonek":
            # From a plain stem foot the ogonek starts further inside the
            # stem, so its start lies wholly within the stem and its right
            # edge leaves the foot, not the side of the stem.
            ox = ogonek_x(base_name, obase, P) - (P.sv * 0.15 if obase is not base else 0)
            put(mark_path(nm, P, caps), ox, 0)
        else:
            put(mark_path(nm, P, caps), bx, 0)
    if vert:
        # Beside the stem, top aligned with the stem top, clear of the serif.
        bp = base.path()
        top = bounds(bp)[3]
        xr = ink_x(bp, top - 120, top, right=True)
        cv = mark_path("caronvert", P, caps)
        if base_ch == "t":
            # The t is short: the comma stays clear of the crossbar end below it.
            cb = bounds(cv)
            room = top + P.o - (P.xh + P.mark_gap * 0.4)
            if cb[3] - cb[1] > room:
                kk = room / (cb[3] - cb[1])
                cv = xform(cv, (kk, 0, 0, kk, 0, 0))
        put(cv, xr + P.sv * 0.45, top + P.o)
    g.lref, g.rref, g.ls, g.rs = base.lref, base.rref, base.ls, base.rs
    g.ax, g.bx, g.tab = ax, bx, base.tab
    g.flicked, g.overhang = obase.flicked, base.overhang
    g.has_top = bool(tops)
    return g


# --------------------------------------------------------------------------
# Spacing
# --------------------------------------------------------------------------

class FlatPen(BasePen):
    """Collect outlines as polygons (curves flattened)."""
    def __init__(self):
        super().__init__(None)
        self.contours, self.cur = [], []

    def _moveTo(self, p):
        self.cur = [p]

    def _lineTo(self, p):
        self.cur.append(p)

    def _curveToOne(self, p1, p2, p3):
        p0 = self._getCurrentPoint()
        self.cur.extend(bez_pts(p0, p1, p2, p3, 10)[1:])

    def _qCurveToOne(self, p1, p2):
        p0 = self._getCurrentPoint()
        for i in range(1, 9):
            t = i / 8
            self.cur.append(((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0],
                             (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]))

    def _closePath(self):
        if self.cur:
            self.contours.append(self.cur)
        self.cur = []

    _endPath = _closePath


def ink_rows(path, y0, y1, step=4):
    """{y: (xmin, xmax) or None} for scanlines from y0 to y1."""
    pen = FlatPen()
    path.draw(pen)
    edges = []
    for c in pen.contours:
        for i in range(len(c)):
            a, b = c[i], c[(i + 1) % len(c)]
            if a[1] != b[1]:
                edges.append((a, b))
    rows = {}
    y = y0 + step / 2
    while y < y1:
        xs = []
        for a, b in edges:
            if (a[1] <= y < b[1]) or (b[1] <= y < a[1]):
                xs.append(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
        rows[y] = (min(xs), max(xs)) if xs else None
        y += step
    return rows


def side_stats(rows, D, right):
    """Extreme x, mean depth-limited white, straightness, and depth at mid band."""
    vals = [r[1] if right else r[0] for r in rows.values() if r]
    if not vals:
        return None
    ext = max(vals) if right else min(vals)
    ys = sorted(rows)
    depth = []
    for y in ys:
        r = rows[y]
        if r is None:
            depth.append(D)
        else:
            depth.append(min(D, (ext - r[1]) if right else (r[0] - ext)))
    m = sum(depth) / len(depth)
    n = len(ys)
    mid = [d for d in depth[int(n * 0.15):int(n * 0.85)]]
    inner = sorted(d for d in mid if d < D)
    straight = False
    if inner:
        med = inner[len(inner) // 2]
        straight = sum(1 for d in mid if abs(d - med) <= 5) >= 0.6 * len(mid)
    return ext, m, straight, depth[n // 2]


def optical_path(g):
    """The outline a letter is spaced by. A letter with g.space_ref set is
    spaced by that outline (e: see _e). A letter with an exit stroke is spaced
    from its stem edge plus FLICK_OPTIC of the exit's reach, not from the exit
    tip: the tip may tuck toward the next letter, as a joining stroke does.
    kern_feature() keeps the tip clear of the next letter's ink."""
    if getattr(g, "space_ref", None) is not None:
        return g.space_ref
    path = g.path()
    if not g.flicked:
        return path
    # Measurement only: a boolean clip of the overlapping contours.
    q = pathops.Path()
    path.draw(q.getPen())
    r = pathops.Path()
    rect(-5000, -5000, g.flick_xref, 5000).draw(r.getPen())
    return pathops.op(q, r, pathops.PathOp.INTERSECTION, fix_winding=True, keep_starting_points=False)


def spacing_refs(glyphs, P):
    """Tracy references: n (and H) fix the straight sides, o (and O) the round sides.
    Targets are mean white areas (per scanline) between outline and advance edge.
    n is measured by its optical outline (see optical_path)."""
    refs = {}
    for band, ref, rnd, H, sbs in (("x", "n", "o", P.xh, P.sbn), ("c", "H", "O", P.cap, P.sbn * P.cap_k)):
        D = H * P.depth
        rows = ink_rows(optical_path(glyphs[ref]), 0, H)
        l, r = side_stats(rows, D, False), side_stats(rows, D, True)
        tl = sbs - l[3] + l[1]
        tr = sbs * 0.96 - r[3] + r[1]
        # o (O) gets a fixed share of the n (H) stem white at its extremes; its
        # white area then becomes the target for every round side.
        rows = ink_rows(glyphs[rnd].path(), 0, H)
        ol, orr = side_stats(rows, D, False), side_stats(rows, D, True)
        t_round = sbs * P.round_k + (ol[1] + orr[1]) / 2
        refs[band] = dict(H=H, D=D, sl=tl, sr=tr, rl=t_round, rr=t_round, floor=sbs * 0.30)
    return refs


def layout(g, P, refs):
    """Return (path in final coordinates, advance width, x shift)."""
    path = g.path()
    if g.zero:
        return path, 0, 0
    b = bounds(path)
    if b is None:
        return path, int(g.adv), 0
    xmin, _, xmax, _ = g.center_bounds or b
    if g.tab:
        dx = round((P.figw - (xmax - xmin)) / 2 - xmin)
        return xform(path, (1, 0, 0, 1, dx, 0)), P.figw, dx
    gap = P.S * 0.22
    if g.band:
        R = refs[g.band]
        rows = ink_rows(path, 0, R["H"])
        L = side_stats(rows, R["D"], False)
        # The right side of a letter with an exit stroke is measured on its
        # optical outline, which ends in a stem, so it takes the stem target.
        Rt = side_stats(ink_rows(optical_path(g), 0, R["H"]), R["D"], True)
        sbl = max((R["sl"] if L[2] else R["rl"]) - L[1], R["floor"])
        sbr = max((R["sr"] if (Rt[2] or g.flicked) else R["rr"]) - Rt[1], R["floor"])
        dx = sbl - L[0]
        adv = Rt[0] + dx + sbr
        dx, adv = round(dx), round(adv)
    else:
        lref = xmin if g.lref is None else g.lref
        rref = xmax if g.rref is None else g.rref
        dx = round(P.side[g.ls] - lref)
        adv = round(rref + dx + P.side[g.rs])
    if not g.overhang:
        # Ink outside the measured band (descenders, ascender hooks) keeps a minimum gap.
        if xmin + dx < gap:
            shift = round(gap - (xmin + dx))
            dx += shift
            adv += shift
        # The exit tip is exempt: it may tuck toward the next letter.
        xm = bounds(optical_path(g))[2] if g.flicked else xmax
        adv = max(adv, round(xm + dx + gap))
    return xform(path, (1, 0, 0, 1, dx, 0)), adv, dx


TURN_R = 1.0       # the turn (exit strokes, foot of t): centerline radius, as rad(P, TURN_R)
TURN_LIFT = 35     # the turn: degrees it runs on past its bottom, so the tip lifts
FLICK_OPTIC = 0.66  # exit stroke: share of the reach that counts in spacing (optical_path)
FLICK_GAP = 24     # exit stroke: least gap from the exit tip to the next letter's ink

# Spaced families: the outlines of the proportional family, wider spacing.
SPACED_TRACK = 120   # units added to the advance of every spacing glyph, half on each side
SPACED_WORD = 1.45   # space, U+00A0 and U+202F: width relative to the base family
SPACED_KERN = 1.0    # multiplier on the kern values measured at the wider spacing


I_MARK_EDGE = 6   # Bold: marks on dotless i stay this far inside the advance of i


SPACES = ("space", "uni00A0", "uni202F")
SPACE_J_CAP = 200     # kern_feature: profile depth cap for the word space before j
SPACE_J_MATCH = 0.92  # kern_feature: the white before j reaches this share of the white before n


def apply_track(glyphs, lay):
    """Spaced families: add SPACED_TRACK to the advance of every spacing glyph,
    half to each sidebearing, so the outline moves right by SPACED_TRACK / 2.
    The spaces get SPACED_WORD times their width and no track. Combining marks
    (zero advance) do not change. The x shift in the layout moves with the
    outline, so the mark anchors stay on the letter."""
    half = SPACED_TRACK // 2
    out = {}
    for name, (path, adv, dx) in lay.items():
        if glyphs[name].zero or adv == 0:
            out[name] = (path, adv, dx)
        elif name in SPACES:
            out[name] = (path, round(adv * SPACED_WORD), dx)
        else:
            out[name] = (xform(path, (1, 0, 0, 1, half, 0)), adv + SPACED_TRACK, dx + half)
    return out


MARK_WIDER = 20   # a top mark that reaches this far past the top of its letter gets the neighbour check


def bpath_top(path, P):
    """Top of the letter body under a top mark: the x-height or the cap
    height, whichever the ink reaches."""
    b = bounds(path)
    return P.cap if b[3] > P.xh + 100 else P.xh


def layout_composite(g, P, base_lay):
    """Composites keep the base advance. A mark may hang past the advance edge
    by up to P.S * 0.5 (ï ī Ī ĭ keep the width of i and I). Only a mark wider
    than that widens the letter. kern_feature() keeps neighbours clear."""
    bpath, adv, dx = base_lay
    lim = -P.S * 0.5
    mb = None
    for p in g.mark_paths:
        b = bounds(p)
        mb = b if mb is None else (min(mb[0], b[0]), 0, max(mb[2], b[2]), 0)
    if mb is not None:
        if mb[0] + dx < lim:
            shift = round(lim - (mb[0] + dx))
            dx += shift
            adv += shift
        adv = max(adv, round(mb[2] + dx + lim))
        # Marks near or past an edge get checked against every neighbour, and
        # so do marks wider than the top of their letter (the heavy caron on
        # c reaches past the c terminal toward the stem of b h k).
        top = max(bpath_top(bpath, P), 0)
        lo, hi = ink_x(bpath, top - 120, top, right=False), ink_x(bpath, top - 120, top, right=True)
        wider = lo is not None and (mb[0] + dx < lo - MARK_WIDER or mb[2] + dx > hi + MARK_WIDER)
        g.overhang_marks = mb[0] + dx < P.S * 0.22 or mb[2] + dx > adv - P.S * 0.22 or wider
    return xform(g.path(), (1, 0, 0, 1, dx, 0)), adv, dx


# --------------------------------------------------------------------------
# Font assembly
# --------------------------------------------------------------------------

SPECIAL_BANDS = {"dotlessi": "x", "uni0237": "x", "ae": "x", "oe": "x", "AE": "c", "OE": "c",
                 # GF Latin Core letters
                 "eth": "x", "dcroat": "x", "hbar": "x", "lslash": "x", "oslash": "x",
                 "thorn": "x", "germandbls": "x",
                 "Eth": "c", "Dcroat": "c", "Hbar": "c", "Lslash": "c", "Oslash": "c",
                 "Thorn": "c", "uni1E9E": "c"}
CHAR_NAME = {}


def band_of(name):
    base = name.split(".")[0]
    if len(base) == 1 and base.isalpha():
        return "x" if base.islower() else "c"
    return SPECIAL_BANDS.get(base)


def build_glyphs(P):
    glyphs = {}
    CHAR_NAME.clear()
    CHAR_NAME.update({chr(u): n for n, (u, _) in GLYPHS.items() if u})
    for name, (uni, fn) in glyph_table(P).items():
        g = Glyph(P)
        g.name = name
        g.band = band_of(name)
        fn(g, P)
        glyphs[name] = g
    comps = []
    for name, cp, base_ch, marks in composite_specs():
        glyphs[name] = make_composite(glyphs, name, base_ch, marks, P)
        comps.append((name, cp))
    # The stylistic sets of this set (P.features): each letter and every
    # accented form of it is swapped for the glyph with the tag as suffix
    # (a by a.ss01, aacute by aacute.ss01). P.subs keeps the substitutions
    # for the feature text.
    P.subs = {}
    for tag, label, letters in P.features:
        subs = P.subs[tag] = []
        for letter in letters:
            alt = "%s.%s" % (letter, tag)
            subs.append((letter, alt))
            if len(letter) != 1:
                continue           # a ligature letter (ae) has no accented forms
            CHAR_NAME[letter], keep = alt, CHAR_NAME[letter]
            for name, cp, base_ch, marks in composite_specs():
                if base_ch == letter:
                    glyphs["%s.%s" % (name, tag)] = make_composite(glyphs, "%s.%s" % (name, tag), letter, marks, P)
                    subs.append((name, "%s.%s" % (name, tag)))
            CHAR_NAME[letter] = keep
    # i with ogonek before a mark above: the dot goes, as on i (soft dotted).
    glyphs["iogonek.dotless"] = make_composite(glyphs, "iogonek.dotless", "\u0131", [0x328], P)
    for cp, nm in ALL_MARKS.items():
        g = Glyph(P)
        if cp in TOP_MARKS:
            mk = mark_path(nm, P)
            g.add(xform(mk, (1, 0, 0, 1, 0, P.xh + P.mark_gap - bounds(mk)[1])))
        else:
            g.add(mark_path(nm, P))
        g.zero = True
        g.mark_cp = cp
        glyphs[comb_name(cp)] = g
    for name, cp, nm in SPACING_MARKS:
        g = Glyph(P)
        mk = mark_path(nm, P)
        y = 0 if nm in ("cedilla", "ogonek") else P.xh + P.mark_gap - bounds(mk)[1]
        g.add(xform(mk, (1, 0, 0, 1, 0, y)))
        g.ls = g.rs = "p"
        glyphs[name] = g
    sp = Glyph(P)
    sp.adv = P.space
    glyphs["space"] = sp
    nb = Glyph(P)
    nb.adv = sp.adv
    glyphs["uni00A0"] = nb
    nn = Glyph(P)
    nn.adv = round(P.space * 0.55)   # narrow no-break space (French)
    glyphs["uni202F"] = nn
    nd = Glyph(P)
    w = 420
    box = vcat([rect(40, 0, 40 + w, P.cap), VPath()])
    inner = rect(40 + 60, 60, 40 + w - 60, P.cap - 60)
    box.contours.append(_c_reverse(inner.contours[0]))
    nd.parts = [box]
    nd.lref, nd.rref, nd.ls, nd.rs = 0, 40 + w + 40, "z", "z"
    glyphs[".notdef"] = nd
    return glyphs


def unicode_map():
    cmap = {uni: name for name, (uni, _) in GLYPHS.items() if uni}
    cmap.update({cp: name for name, cp, _, _ in composite_specs()})
    cmap.update({cp: comb_name(cp) for cp in ALL_MARKS})
    cmap.update({cp: name for name, cp, _ in SPACING_MARKS})
    cmap[0x20] = "space"
    cmap[0xA0] = "uni00A0"
    cmap[0x202F] = "uni202F"
    return cmap


# --------------------------------------------------------------------------
# Kerning
# --------------------------------------------------------------------------

FIGURES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
MARK_DY = 16    # overhang guard: rows this far apart are compared
HOOK_DY = 40    # hook guard: rows this far apart are compared, so ink that only meets the hook at a middle weight is seen
PAIR_GAP = 24   # least ink gap in any kerned pair, measured with 2-unit rows and 12 units of slant (14 for the class kerns)
GAP_MARGIN = 8  # added to PAIR_GAP and FLICK_GAP in the guards, for rounding, rasterizing, and the middle weights
QUOTES = ["quotesingle", "quotedbl", "quoteleft", "quoteright", "quotedblleft", "quotedblright"]
KERN_PAIRS = [
    (["T", "V", "W", "Y"], list("acdegoqsuvwy") + ["period", "comma", "A"]),
    (["f"], list("aceo") + ["period", "comma"]),
    (["r"], ["period", "comma"]),
    (["L"], ["T", "V", "W", "Y"] + QUOTES),
    (["A"], ["T", "V", "W", "Y"] + QUOTES),
    (QUOTES, ["A"] + list("acdegoqs")),
    (["P", "F"], ["period", "comma", "A"]),
    (["J"], ["a"]),
    (["r"], list("acdegoqs")),
    (["f"], ["i"]),
    (["C"], list("aceo")),
    (["T"], ["h"]),
    (list("dblh"), ["question"]),
    (QUOTES, ["T"]),
    (["A"], list("CGOQU")),
    (list("CGOQU"), ["A"]),
    (["L"], ["O"]),
    (["F"], list("aeo") + ["comma"]),
    (["r"], list("vwy")),
    (["k"], list("oe")),
    # Pairs of the same kind as the ones above: a capital with an overhang
    # before the other x-height letters, v w y before the low punctuation,
    # and a quote mark before the other x-height letters. t is left out
    # after the quote marks: the apostrophe would come too near its top.
    (["T", "V", "W", "Y"], list("mnprxz")),
    (["F"], list("mnpruvwxyz")),
    (list("vwy"), ["period", "comma"]),
    (QUOTES, list("mnpruvwxyz")),
    # The hook of j hangs into its left sidebearing, under the letter before
    # it. Letters with descenders are measured too, so the gap guards below
    # keep their ink clear of the hook.
    (list("abcdehiklmnorstuvwxz") + list("gjpqy"), ["j"]),
]


def kern_feature(P, glyphs, lay, refs, cmap_names, track=0, scale=1.0):
    """Class kerning measured from the outlines. Each class holds a letter and
    its accented forms. Values close optical holes and never let ink come
    closer than a minimum gap.

    track: units added to every advance (Spaced families). The depth limit of
    the white area grows by the same amount, so the reference pairs n n and
    H H and every kerned pair are measured on the same terms as in the base
    family. scale multiplies each measured class kern before the gap guards
    apply, so a scaled kern still never brings ink closer than the minimum gap."""
    members = {}
    for name, g in glyphs.items():
        base = getattr(g, "base", None) or name
        key = base.split(".")[0]
        # The alternates of the stylistic sets go in the class of their letter.
        if name not in cmap_names and name.rsplit(".", 1)[-1] not in P.subs:
            continue
        members.setdefault(key, []).append(name)
    rows_cache = {}

    def rows(n):
        if n not in rows_cache:
            rows_cache[n] = ink_rows(lay[n][0], -320, 1150, 4)
        return rows_cache[n]

    def split(key):
        ms = members.get(key, [key])
        plain = [m for m in ms if not getattr(glyphs[m], "has_top", False)]
        acc = [m for m in ms if getattr(glyphs[m], "has_top", False)]
        return [x for x in (plain, acc) if x]

    fine_cache = {}

    def fine_gap(a, b, dy_max=12):
        """Least ink gap of a b at the pair's own spacing, with 2-unit rows and
        rows up to dy_max units apart compared, so a corner that slants toward
        the next letter (the T bar over the serif of h) is seen."""
        for n in (a, b):
            if n not in fine_cache:
                fine_cache[n] = ink_rows(lay[n][0], -320, 1150, 2)
        ra, rb, adv = fine_cache[a], fine_cache[b], lay[a][1]
        mg = None
        for y, r in ra.items():
            if r is None:
                continue
            for dy in range(-dy_max, dy_max + 1, 2):
                q = rb.get(y + dy)
                if q:
                    gp = adv - r[1] + q[0]
                    mg = gp if mg is None else min(mg, gp)
        return mg

    def true_gap(a, b, k, dy_max=PAIR_GAP + GAP_MARGIN):
        """Least true distance between the ink of a and of b with the kern k:
        2-unit rows, every pair of rows up to dy_max units apart. Two rows dy
        apart hold ink that is at least abs(dy) - 2 units apart in height."""
        for n in (a, b):
            if n not in fine_cache:
                fine_cache[n] = ink_rows(lay[n][0], -320, 1150, 2)
        ra, rb, adv = fine_cache[a], fine_cache[b], lay[a][1]
        best = float("inf")
        for y, r in ra.items():
            if r is None:
                continue
            for dy in range(-dy_max, dy_max + 1, 2):
                q = rb.get(y + dy)
                if q:
                    d = math.hypot(max(adv - r[1] + q[0] + k, 0.0), max(abs(dy) - 2, 0))
                    if d < best:
                        best = d
        return best

    def measure(a, b, H, Dp):
        ra, rb, adv = rows(a), rows(b), lay[a][1]
        mg = None
        white, cnt = 0.0, 0
        for y, r in ra.items():
            if r is None:
                continue
            for y2 in (y - 8, y - 4, y, y + 4, y + 8):
                q = rb.get(y2)
                if q:
                    gp = adv - r[1] + q[0]
                    mg = gp if mg is None else min(mg, gp)
        for y in ra:
            if 0 <= y <= H:
                r, q = ra[y], rb.get(y)
                white += min(Dp, adv - r[1] + q[0]) if (r and q) else Dp
                cnt += 1
        return mg, white / max(cnt, 1)

    R = refs["x"]
    Dx = 2 * P.sbn + R["D"] + track
    _, tx = measure("n", "n", P.xh, Dx)
    Dc = 2 * P.sbn * P.cap_k + refs["c"]["D"] + track
    _, tc = measure("H", "H", P.cap, Dc)
    min_gap = P.S * 0.45
    classes, rules, done = {}, [], set()
    # Tabular glyphs (figures and the currency signs on the figure width) are
    # never kerned, so columns of numbers line up (Google Fonts checks this).
    tab = {n for n, g in glyphs.items() if getattr(g, "tab", False)}

    def cname(prefix, names):
        key = tuple(names)
        if key not in classes:
            classes[key] = "@%s%d" % (prefix, len(classes))
        return classes[key]

    for lefts, rights in KERN_PAIRS:
        for lk in lefts:
            for lgrp in split(lk):
                for rk in rights:
                    for rgrp in split(rk):
                        if tab & set(lgrp) or tab & set(rgrp):
                            continue
                        caps = glyphs[lgrp[0]].band == "c" and glyphs[rgrp[0]].band != "x"
                        H, Dp, target = (P.cap, Dc, tc) if caps else (P.xh, Dx, tx)
                        if lk in QUOTES or rk in QUOTES:
                            H, Dp, target = P.cap, Dc, tc
                        mgs, whites = [], []
                        for a in lgrp:
                            for b in rgrp:
                                mg, wh = measure(a, b, H, Dp)
                                if mg is not None:
                                    mgs.append(mg)
                                whites.append(wh)
                        wh = whites[0]
                        k = -(wh - target) * 0.65
                        limit = P.sbn * (0.8 if (lk in QUOTES or rk in QUOTES) else 1.5)
                        k = max(k * scale, -limit)
                        if mgs:
                            k = max(k, min_gap - min(mgs))
                        k = min(k, 0)
                        k = int(round(k / 5.0) * 5)
                        if k <= -10:
                            # Every member pair keeps PAIR_GAP of white. Rows up
                            # to 14 units apart are compared, so the Bold T bar is
                            # seen over the top serif of h.
                            fg = [fine_gap(a, b, 14) for a in lgrp for b in rgrp]
                            fg = [x for x in fg if x is not None]
                            while k < 0 and fg and min(fg) + k < PAIR_GAP + GAP_MARGIN:
                                k += 5
                            # Ink that lies more than 14 units up or down is
                            # measured by its true distance. A pair that comes
                            # under PAIR_GAP opens until it has PAIR_GAP +
                            # GAP_MARGIN: at Regular the T bar ends under the
                            # top serif of h, 22 units below it.
                            if k < 0 and min(true_gap(a, b, k) for a in lgrp for b in rgrp) < PAIR_GAP:
                                while k < 0 and min(true_gap(a, b, k) for a in lgrp for b in rgrp) < PAIR_GAP + GAP_MARGIN:
                                    k += 5
                        key = (tuple(lgrp), tuple(rgrp))
                        if k <= -10 and key not in done:
                            done.add(key)
                            rules.append((lgrp, rgrp, k))
    # Collision guard: q keeps its tail, so it gets room before descenders.
    # y and ydieresis are always checked; their tails run under the q tail.
    guard = []
    qs = [n for n in members.get("q", ["q"])]
    for b in sorted(set(cmap_names) | {"y", "ydieresis"}):
        if b not in lay or lay[b][1] == 0 or b in tab:
            continue
        mg = min((measure(a, b, P.xh, Dx)[0] or 999) for a in qs)
        k = int(round((min_gap - mg) / 5.0 + 0.5) * 5) if mg < min_gap else 0
        # The tail also keeps PAIR_GAP + GAP_MARGIN measured like the other
        # guards (2-unit rows, rows up to 12 units apart), so its thin tip
        # stays clear of a slash or a descender at every weight.
        fg = [x for x in (fine_gap(a, b) for a in qs) if x is not None]
        if fg and min(fg) + k < PAIR_GAP + GAP_MARGIN:
            k = int(math.ceil((PAIR_GAP + GAP_MARGIN - min(fg)) / 5.0) * 5)
        if k > 0:
            guard.append((b, k))
    # Overhang guard: marks on narrow letters (ï ī Ī ĭ) may hang past the
    # advance. Neighbours that would come too close get a positive kern.
    pairs, seen = [], set()
    over = [n for n in sorted(cmap_names) if n in lay and getattr(glyphs.get(n), "overhang_marks", False)]
    for o in over:
        for b in sorted(cmap_names):
            if b not in lay or lay[b][1] == 0 or glyphs[b].zero or b in tab:
                continue
            for a, c in ((b, o), (o, b)):
                # 2-unit rows, and rows up to MARK_DY apart compared: a mark
                # corner can pass just under a serif of the next letter.
                mg = fine_gap(a, c, MARK_DY)
                if mg is not None and mg < min_gap and (a, c) not in seen:
                    seen.add((a, c))
                    pairs.append((a, c, int(round((min_gap - mg) / 5.0 + 0.5) * 5)))
    # Exit guard: the exit tip of a d h i m n u may tuck toward the next
    # letter (see optical_path), but never closer than FLICK_GAP to its ink.
    # The class kern of the pair, if any, counts toward the gap.
    ck = {}
    for lgrp, rgrp, k in rules:
        for a in lgrp:
            for c in rgrp:
                ck[(a, c)] = k
    flicked = [n for n in sorted(set(cmap_names) | {m for ms in members.values() for m in ms})
               if n in lay and getattr(glyphs.get(n), "flicked", False)]
    tip_rows = {}
    # The tip is measured like fine_gap(): 2-unit rows, and rows up to 12
    # units apart compared, because the lifted tip slants toward the next letter.
    for a in flicked:
        fine_gap(a, a)
        ra, adv = fine_cache[a], lay[a][1]
        tip_rows[a] = [(y, adv - r[1]) for y, r in ra.items() if r and -40 <= y <= P.xh * 0.3]
    for a in flicked:
        for c in sorted(cmap_names):
            if c not in lay or lay[c][1] == 0 or glyphs[c].zero or c in tab:
                continue
            fine_gap(c, c)
            rb = fine_cache[c]
            mg = None
            for y, wa in tip_rows[a]:
                for y2 in range(int(y) - 12, int(y) + 13, 2):
                    q = rb.get(y2 + (y - int(y)))
                    if q:
                        gp = wa + q[0]
                        mg = gp if mg is None else min(mg, gp)
            if mg is None:
                continue
            k0 = ck.get((a, c), 0)
            if mg + k0 < FLICK_GAP + GAP_MARGIN and (a, c) not in seen:
                seen.add((a, c))
                pairs.append((a, c, int(math.ceil((FLICK_GAP + GAP_MARGIN - mg) / 5.0) * 5)))
    # Hook guard: the hook of j hangs under the letter before it. Any letter
    # whose ink (a descender, an ogonek, a cedilla) would come closer than
    # PAIR_GAP to the hook gets a positive kern. The class kern of the pair,
    # if any, counts toward the gap.
    hooks = [n for n in sorted(glyphs) if n in lay and (n in ("j", "uni0237")
                                                        or getattr(glyphs[n], "base", None) in ("j", "uni0237"))]
    lefts = sorted(set(cmap_names) | {m for ms in members.values() for m in ms})
    for c in hooks:
        for a in lefts:
            if a not in lay or lay[a][1] == 0 or glyphs[a].zero or a in tab or (a, c) in seen:
                continue
            mg = fine_gap(a, c, HOOK_DY)
            if mg is None:
                continue
            k0 = ck.get((a, c), 0)
            if mg + k0 < PAIR_GAP + GAP_MARGIN:
                seen.add((a, c))
                pairs.append((a, c, int(math.ceil((PAIR_GAP + GAP_MARGIN - mg) / 5.0) * 5)))
    # Word space before j: the hook of j reaches left under the space, so a
    # word that starts with j sits closer to the word before it than a word
    # that starts with n. The white across the space is measured as in the
    # review's word-gap check: the mean of the two facing profiles in rows
    # every 4 units, each profile capped at SPACE_J_CAP units past its own
    # extreme, here over the whole band from the descender to the x-height,
    # where the hook is. The space (and the no-break spaces) before j gets the
    # smallest kern that brings the white from n to j within SPACE_J_MATCH of
    # the white from n to n. Measured at each master and at the Spaced width.
    def profile(n, right):
        rows = ink_rows(lay[n][0], P.desc, P.xh, 4)
        v = [((lay[n][1] - r[1]) if right else r[0]) if r else None for r in rows.values()]
        m = min(x for x in v if x is not None)
        return [min(x, m + SPACE_J_CAP) if x is not None else m + SPACE_J_CAP for x in v]
    rn, ln = profile("n", True), profile("n", False)
    for sp in SPACES:
        if sp not in lay:
            continue
        w_n = sum(a + b for a, b in zip(rn, ln)) / len(rn) + lay[sp][1]
        for c in hooks:
            lc = profile(c, False)
            w_c = sum(a + b for a, b in zip(rn, lc)) / len(rn) + lay[sp][1]
            k = max(0, int(math.ceil((SPACE_J_MATCH * w_n - w_c) / 5.0)) * 5)
            if k > 0 and (sp, c) not in seen:
                seen.add((sp, c))
                pairs.append((sp, c, k))
    L = []
    for lgrp, rgrp, k in rules:
        cname("K", lgrp)
        cname("K", rgrp)
    for key, nm in classes.items():
        L.append("%s = [%s];" % (nm, " ".join(key)))
    L.append("feature kern {")
    for lgrp, rgrp, k in rules:
        L.append("  pos %s %s %d;" % (classes[tuple(lgrp)], classes[tuple(rgrp)], k))
    # Glyph pairs go first, so they win over the class pairs.
    for a, c, k in pairs:
        L.insert(L.index("feature kern {") + 1, "  pos %s %s %d;" % (a, c, k))
    for b, k in guard:
        for a in qs:
            L.insert(L.index("feature kern {") + 1, "  pos %s %s %d;" % (a, b, k))
    if track:
        # Spaced families: a decimal point or a thousands comma between two
        # figures keeps the base family's gaps, so 3.5 and $1.25 read as one
        # number. The point moves left by the track and the next figure moves
        # left by the track again.
        L.insert(0, "@FIGURES = [zero one two three four five six seven eight nine];")
        L.append("  pos @FIGURES [period comma]' <%d 0 %d 0> @FIGURES;" % (-track, -2 * track))
    L.append("} kern;")
    # The same values as data, for the variable build's UFO kerning.
    kern_feature.data = dict(rules=rules, pairs=pairs, guard=guard, qs=qs)
    return "\n".join(L), rules, guard + pairs


def stylistic_sets_fea(P):
    """Feature text of the stylistic sets of the set of P (after
    build_glyphs(P), which fills P.subs)."""
    L = []
    for tag, label, letters in P.features:
        L.append("feature %s {" % tag)
        L.append('  featureNames { name "%s"; };' % label)
        L += ["  sub %s by %s;" % (a, b) for a, b in P.subs[tag]]
        L.append("} %s;" % tag)
    return L


def make_fea(P, glyphs, lay, anchors, marks, bases, kern):
    top = [comb_name(c) for c in TOP_MARKS]
    bot = [comb_name(c) for c in BOTTOM_MARKS]
    L = ["languagesystem DFLT dflt;", "languagesystem latn dflt;", ""]
    L.append("@TOPMARKS = [%s];" % " ".join(top))
    L.append("@BOTMARKS = [%s];" % " ".join(bot))
    L.append("lookup DOTLESS { sub i by dotlessi; sub j by uni0237; sub iogonek by iogonek.dotless; } DOTLESS;")
    L.append("feature ccmp {")
    L.append("  sub [i j iogonek]' lookup DOTLESS @TOPMARKS;")
    L.append("  sub [i j iogonek]' lookup DOTLESS @BOTMARKS @TOPMARKS;")
    L.append("} ccmp;")
    for c in TOP_MARKS:
        L.append(f"markClass {comb_name(c)} <anchor 0 {P.xh}> @TOP;")
    for c in BOTTOM_MARKS:
        cls = "@OGONEK" if c == 0x328 else "@BOTTOM"
        L.append(f"markClass {comb_name(c)} <anchor 0 0> {cls};")
    L.append("feature mark {")
    for kind in ("top", "bottom", "ogonek"):
        cls = {"top": "@TOP", "bottom": "@BOTTOM", "ogonek": "@OGONEK"}[kind]
        L.append(f"  lookup mark_{kind} {{")
        for name, an in anchors.items():
            if kind in an:
                x, y = an[kind]
                L.append(f"    pos base {name} <anchor {x} {y}> mark {cls};")
        L.append(f"  }} mark_{kind};")
    L.append("} mark;")
    L.append("feature mkmk {")
    for c in TOP_MARKS:
        n = comb_name(c)
        t = bounds(glyphs[n].path())[3]
        L.append(f"  pos mark {n} <anchor 0 {round(t + P.mark_gap * 0.42 - P.mark_gap)}> mark @TOP;")
    L.append("} mkmk;")
    if kern:
        L.append(kern)
    L += stylistic_sets_fea(P)
    L.append("table GDEF {")
    L.append(f"  GlyphClassDef [{' '.join(bases)}], , [{' '.join(marks)}], ;")
    L.append("} GDEF;")
    return "\n".join(L)


def _drop_doubles(gl):
    """Drop an on-curve point that lies within 2 units of the on-curve point
    before it (a line of 0 or 1 unit). Very short curves collapse to such pairs
    when coordinates are rounded."""
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    from array import array
    co, flags, out_c, out_f, ends = gl.coordinates, gl.flags, [], [], []
    start = 0
    for end in gl.endPtsOfContours:
        pts = [(tuple(co[i]), flags[i]) for i in range(start, end + 1)]
        keep = []
        for k, (pt, fl) in enumerate(pts):
            prev = keep[-1] if keep else pts[-1]
            if fl & 1 and prev[1] & 1 and math.hypot(prev[0][0] - pt[0], prev[0][1] - pt[1]) < 2 and len(pts) > 3:
                continue
            # A curve shorter than 2 units (on, off, on) is a sliver: keep its
            # first point only.
            if (fl & 1 and len(keep) >= 2 and not keep[-1][1] & 1 and keep[-2][1] & 1
                    and math.hypot(pt[0] - keep[-2][0][0], pt[1] - keep[-2][0][1]) < 2
                    and math.hypot(keep[-1][0][0] - keep[-2][0][0], keep[-1][0][1] - keep[-2][0][1]) < 2):
                keep.pop()
                continue
            keep.append((pt, fl))
        if len(keep) > 1 and keep[0][1] & 1 and keep[-1][1] & 1 and keep[0][0] == keep[-1][0]:
            keep.pop()
        out_c.extend(p for p, _ in keep)
        out_f.extend(f for _, f in keep)
        ends.append(len(out_c) - 1)
        start = end + 1
    gl.coordinates = GlyphCoordinates(out_c)
    gl.flags = array("B", out_f)
    gl.endPtsOfContours = ends
    return gl


def _tt_flat(pts, n=8):
    """Flatten one closed TrueType contour [(x, y, on)] into a polyline."""
    m = len(pts)
    start = next((i for i in range(m) if pts[i][2]), None)
    if start is None:     # all off-curve: start at an implied point
        a, b = pts[0], pts[1]
        seq = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, True)] + pts[1:] + pts[:1]
    else:
        seq = pts[start:] + pts[:start]
    seq = seq + [seq[0]]
    out = [seq[0][:2]]
    cur, ctrl = seq[0][:2], None
    for x, y, on in seq[1:]:
        if on:
            if ctrl is None:
                out.append((x, y))
            else:
                for k in range(1, n + 1):
                    t = k / n
                    out.append(((1 - t) ** 2 * cur[0] + 2 * t * (1 - t) * ctrl[0] + t * t * x,
                                (1 - t) ** 2 * cur[1] + 2 * t * (1 - t) * ctrl[1] + t * t * y))
            cur, ctrl = (x, y), None
        else:
            if ctrl is not None:
                mid = ((ctrl[0] + x) / 2, (ctrl[1] + y) / 2)
                for k in range(1, n + 1):
                    t = k / n
                    out.append(((1 - t) ** 2 * cur[0] + 2 * t * (1 - t) * ctrl[0] + t * t * mid[0],
                                (1 - t) ** 2 * cur[1] + 2 * t * (1 - t) * ctrl[1] + t * t * mid[1]))
                cur = mid
            ctrl = (x, y)
    return out


def _dist_poly(p, poly):
    best = 1e9
    for a, b in zip(poly, poly[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
        best = min(best, math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy))
    return best


def _turn_at(pts, i):
    """Turn in degrees at point i of a closed contour [(x, y, on)]."""
    n = len(pts)
    a, p, b = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
    din, dout = (p[0] - a[0], p[1] - a[1]), (b[0] - p[0], b[1] - p[1])
    if math.hypot(*din) < 0.5 or math.hypot(*dout) < 0.5:
        return 180.0
    return abs((math.degrees(math.atan2(dout[1], dout[0]) - math.atan2(din[1], din[0])) + 180) % 360 - 180)


def _near_flat(pts):
    """Number of straight lines of 40 units or more that run one or two units
    off the horizontal or the vertical."""
    n = 0
    for k in range(len(pts)):
        a, b = pts[k], pts[(k + 1) % len(pts)]
        if a[2] and b[2]:
            dx, dy = abs(b[0] - a[0]), abs(b[1] - a[1])
            if math.hypot(dx, dy) >= 40 and 0 < min(dx, dy) <= 2:
                n += 1
    return n


MERGE_LINE = 40.0   # drop_short: a straight line this long keeps its direction through a merge
MERGE_TILT = 1.0    # drop_short: most that a merge may move the end of such a line across the line


def _keeps_lines(pts, i, j, q):
    """True if the merged point q (it replaces the neighbours pts[i] and
    pts[j]) leaves every long straight line that ended at one of the two
    points on its line: q lies within MERGE_TILT of the line."""
    n = len(pts)
    for k, step in ((i, -1), (j, 1)):
        p, o = pts[k], pts[(k + step) % n]
        if not (p[2] and o[2]):
            continue
        dx, dy = p[0] - o[0], p[1] - o[1]
        ln = math.hypot(dx, dy)
        if ln < MERGE_LINE:
            continue
        if abs((q[0] - o[0]) * dy - (q[1] - o[1]) * dx) / ln > MERGE_TILT:
            return False
    return True


def drop_short(gl, tol=3.0, dev=1.2, merge=False):
    """Remove segments shorter than tol units (two neighbouring points of a
    contour closer than tol). Such segments come from rounding very short
    curves to whole units; they add nothing visible and give the hinting a
    stray point. A short handle (off-curve point next to its on-curve point)
    is moved out along the tangent the other side of the on-curve point
    already has, to the whole-unit position that keeps the join smoothest.
    Otherwise one of the two points is dropped. A change is kept only if the
    outline moves by less than dev units and no on-curve point turns more
    than it did before (or 3 degrees, whichever is more). merge: two
    on-curve points may also become one point half way between them."""
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    from array import array
    if gl.numberOfContours <= 0:
        return gl
    co, flags, ends = list(gl.coordinates), list(gl.flags), list(gl.endPtsOfContours)
    contours, start = [], 0
    for e in ends:
        contours.append([(co[i][0], co[i][1], bool(flags[i] & 1)) for i in range(start, e + 1)])
        start = e + 1

    def ok(old, cand, ref, lim=None, corner=40, slack=3.0):
        flat = _tt_flat(cand)
        worst = max(max(_dist_poly(q, ref) for q in flat),
                    max(_dist_poly(q, flat) for q in ref))
        if worst >= (lim or dev):
            return False
        # Compare the worst turn at smooth on-curve joins (turns under 40
        # degrees; real corners are larger) before and after.
        def worst_smooth(pts):
            ts = [_turn_at(pts, i) for i in range(len(pts)) if pts[i][2]]
            return max([t for t in ts if t < corner] or [0.0])
        return worst_smooth(cand) <= max(worst_smooth(old), slack) + 1e-9

    for pts in contours:
        tries = 0
        while len(pts) > 4 and tries < 40:
            tries += 1
            ref = _tt_flat(pts)
            done = False
            for i in range(len(pts)):
                j = (i + 1) % len(pts)
                a, b = pts[i], pts[j]
                if math.hypot(a[0] - b[0], a[1] - b[1]) >= tol:
                    continue
                cands = []
                if a[2] != b[2]:
                    k_off, k_on = (i, j) if not a[2] else (j, i)
                    on = pts[k_on]
                    other = pts[(k_on + (1 if k_on == j else -1)) % len(pts)]
                    u = _v_unit((on[0] - other[0], on[1] - other[1]))
                    best = []
                    for d in range(3, 11):
                        for ex in (-1, 0, 1):
                            for ey in (-1, 0, 1):
                                q = (round(on[0] + u[0] * d) + ex, round(on[1] + u[1] * d) + ey)
                                if math.hypot(q[0] - on[0], q[1] - on[1]) < tol:
                                    continue
                                v = _v_unit((q[0] - on[0], q[1] - on[1]))
                                ang = math.degrees(math.acos(max(-1.0, min(1.0, v[0] * u[0] + v[1] * u[1]))))
                                best.append((ang, d, q))
                    best.sort()
                    for ang, d, q in best[:6]:
                        c = list(pts)
                        c[k_off] = (q[0], q[1], False)
                        cands.append(c)
                # Dropping a point is tried first (the on-curve one, then the
                # off-curve one), then moving the handle.
                cands = [pts[:k] + pts[k + 1:] for k in
                         [k for k in (i, j) if pts[k][2]] + [k for k in (i, j) if not pts[k][2]]] + cands
                merged, merged_q = [], {}
                if merge and a[2] and b[2]:
                    # Two on-curve points become one: either point, or the
                    # point half way between them.
                    mid = (round((a[0] + b[0]) / 2), round((a[1] + b[1]) / 2), True)
                    for q, k in ((a, j), (b, i), (mid, j)):
                        c = list(pts)
                        c[i if k == j else j] = q
                        del c[k]
                        merged.append(c)
                        merged_q[id(c)] = q
                    cands = merged + cands
                for c in cands:
                    # A merge may move the outline by up to three quarters of
                    # the gap and may leave a corner of 25 degrees or more where
                    # the two points met (the crotch of Y, the tip of a comma),
                    # but it must not tilt a straight line by a unit or two,
                    # and it must not move the end of a long straight line off
                    # that line (the side of a stem, the edge of a diagonal).
                    if any(c is m for m in merged):
                        good = ok(pts, c, ref, max(dev, tol * 0.75), corner=25, slack=6.0) and \
                            _near_flat(c) <= _near_flat(pts) and _keeps_lines(pts, i, j, merged_q[id(c)])
                    else:
                        good = ok(pts, c, ref)
                    if good:
                        pts[:] = c
                        done = True
                        break
                if done:
                    break
            if not done:
                break
    out_c, out_f, new_ends = [], [], []
    for pts in contours:
        out_c.extend((x, y) for x, y, _ in pts)
        out_f.extend(1 if on else 0 for _, _, on in pts)
        new_ends.append(len(out_c) - 1)
    gl.coordinates = GlyphCoordinates(out_c)
    gl.flags = array("B", out_f)
    gl.endPtsOfContours = new_ends
    return gl


def join_movers(co, flags, bad, nb):
    """The off-curve points that may move to smooth the joins in bad (indices
    of on-curve points). At a join between two curves only the point of the
    shorter handle moves, and the longer handle stays where it is: a long
    handle belongs to a long curve, and a long curve is what letters share
    (the round of o in b d p q, the arch of n in h m r). Where the overlap
    removal cuts such a curve at a stem, the join next to the cut is then
    made smooth by the short piece beside the cut, and the shared curve stays
    the same curve in every letter. Two handles of one length both move. At
    a join between a line and a curve the one handle moves.

    A point that moves goes the least distance that makes its joins smooth
    (a turn of SMOOTH_OK degrees or less), not to the smoothest place within
    reach: the piece beside a cut is often part of a shared shape too (the
    turn of an exit stroke under the bowl of a and d), and it stays nearest
    to where the overlap removal put it."""
    movers = set()
    for i in bad:
        offs = [j for j in (nb(i, -1), nb(i, 1)) if not flags[j] & 1]
        if len(offs) == 2:
            la, lb = (math.hypot(co[j][0] - co[i][0], co[j][1] - co[i][1]) for j in offs)
            if abs(la - lb) > 1e-6:
                offs = [offs[0] if la < lb else offs[1]]
        movers.update(offs)
    return sorted(movers)


SMOOTH_OK = 0.5    # degrees: a join that turns this much or less is smooth


def hook_depth(co, flags, q, nb):
    """How far, in units, the off-curve point q lies outside its own piece of
    curve, and the same for an off-curve neighbour of q (their pieces end
    half way to q). A piece runs from A to B: the on-curve point on each side
    of its control point, or the point half way to the next off-curve point.
    The control point belongs between the two, measured along the line from A
    to B. Before A or past B, the curve leaves A the wrong way and turns
    back: a hook, a few units long, that shows as a thorn in a corner. 0
    means no hook.

    The smoothing steps never move a point to a place that makes this
    larger. A short piece beside a cut then keeps a turn of a degree or two
    at its join where it cannot be made smooth without a hook."""
    worst = 0.0
    for j in (q, nb(q, -1), nb(q, 1)):
        if flags[j] & 1:
            continue
        ia, ib = nb(j, -1), nb(j, 1)
        Q = co[j]
        A = co[ia] if flags[ia] & 1 else ((co[ia][0] + Q[0]) / 2, (co[ia][1] + Q[1]) / 2)
        Bp = co[ib] if flags[ib] & 1 else ((co[ib][0] + Q[0]) / 2, (co[ib][1] + Q[1]) / 2)
        cx, cy = Bp[0] - A[0], Bp[1] - A[1]
        ln = math.hypot(cx, cy)
        if ln < 1e-9:
            continue
        d0 = ((Q[0] - A[0]) * cx + (Q[1] - A[1]) * cy) / ln
        d1 = ((Bp[0] - Q[0]) * cx + (Bp[1] - Q[1]) * cy) / ln
        worst = max(worst, -d0, -d1)
    return worst


def smooth_joins(gl, max_turn=12.0, reach=2, passes=3, ok=None):
    """Remove the small tangent breaks that rounding to whole font units leaves
    at on-curve points where two curves (or a line and a curve) meet smoothly.
    A turn of up to max_turn degrees at such a point is not a designed corner.
    An off-curve point next to such a join moves, within `reach` units, to
    the whole-unit position that makes the worst turn at its one or two
    on-curve neighbours smallest (which point moves: see join_movers()). It
    never moves to a place that puts a hook in its curve (hook_depth()).
    Over all passes a point ends no more than `reach` units, on each axis,
    from where it started: the passes do not add up, so no point walks
    away from the curve it was drawn on.
    ok: a join that turns this many degrees or less is smooth enough and is
    left alone (default: SMOOTH_OK, and a join under 0.3 degrees is not
    touched). The static files pass a larger value: after the overlap
    removal a point may stand alone at the end of a mark, and chasing a
    turn of a degree there moves that point and bends the end.
    Implied on-curve points between two off-curve points need no fix: they
    always lie on the line between them."""
    if gl.numberOfContours <= 0:
        return gl
    smooth_ok = SMOOTH_OK if ok is None else ok   # a turn this small costs nothing
    touch = 0.3 if ok is None else ok             # a join that turns less is left alone
    _drop_doubles(gl)
    co, flags = gl.coordinates, gl.flags

    def turn(a, p, b):
        din, dout = (p[0] - a[0], p[1] - a[1]), (b[0] - p[0], b[1] - p[1])
        if math.hypot(*din) < 0.5 or math.hypot(*dout) < 0.5:
            return 180.0
        return abs((math.degrees(math.atan2(dout[1], dout[0]) - math.atan2(din[1], din[0])) + 180) % 360 - 180)

    start = 0
    for end in gl.endPtsOfContours:
        n = end - start + 1
        nb = lambda i, k: start + (i - start + k) % n
        # Smooth joins: on-curve points with at least one off-curve neighbour
        # and a small turn.
        smooth, bad = set(), set()
        for i in range(start, end + 1):
            if flags[i] & 1 and n > 2:
                ia, ib = nb(i, -1), nb(i, 1)
                if (flags[ia] & 1) and (flags[ib] & 1):
                    continue    # line meets line: a drawn corner
                t = turn(co[ia], co[i], co[ib])
                if t <= max_turn:
                    smooth.add(i)
                    if t >= touch:
                        bad.add(i)
        joins = smooth   # a move must keep every smooth neighbour smooth
        movers = join_movers(co, flags, bad, nb)
        home = {q: tuple(co[q]) for q in movers}
        for _ in range(passes):
            for q in movers:
                owners = [i for i in (nb(q, -1), nb(q, 1)) if i in joins]
                cost = lambda: max(smooth_ok, max(turn(co[nb(i, -1)], co[i], co[nb(i, 1)]) for i in owners))
                x0, y0 = co[q]
                best = (cost(), 0.0, (x0, y0))
                hook0 = hook_depth(co, flags, q, nb)
                for dx in range(-reach, reach + 1):
                    for dy in range(-reach, reach + 1):
                        if dx == dy == 0:
                            continue
                        co[q] = (x0 + dx, y0 + dy)
                        if max(abs(co[q][0] - home[q][0]), abs(co[q][1] - home[q][1])) > reach:
                            continue
                        if hook_depth(co, flags, q, nb) > hook0 + 1e-9:
                            continue
                        key = (cost(), math.hypot(dx, dy), co[q])
                        if key[:2] < best[:2]:
                            best = key
                co[q] = best[2]
        start = end + 1
    return gl


def autohint(path):
    """Hint with ttfautohint when the library is installed. Returns True on success."""
    try:
        import ttfautohint
    except ImportError:
        return False
    tmp = path + ".hinted"
    try:
        ttfautohint.ttfautohint(in_file=path, out_file=tmp)
    except Exception as e:  # keep the unhinted font
        print("ttfautohint failed:", e)
        return False
    os.replace(tmp, path)
    return True


# Variable families (sources/variable.py): every set in SETS, wght 400 to 700,
# each with a Spaced family (the same outlines, wider spacing). Their static
# Regular and Bold files are instances of the variable fonts.
VARIABLE_SETS = list(SETS)

def write_charset(ttf, html):
    """Write every encoded character of the font into the demo page, between the
    CHARSET markers, so the page always shows the full set. Spaces are left out
    (they have no ink); each combining mark is shown on a no-break space."""
    import html as _h
    import re
    cps = sorted(c for c in TTFont(ttf).getBestCmap() if not unicodedata.category(chr(c)).startswith("Z"))
    order = ["upper", "lower", "letter", "digit", "ascii", "symbol", "accent", "mark"]

    def group(c):
        cat = unicodedata.category(chr(c))
        if cat in ("Lm", "Sk"):
            return "accent"
        if c < 0x80:
            return {"Lu": "upper", "Ll": "lower", "Nd": "digit"}.get(cat, "ascii")
        return {"L": "letter", "M": "mark"}.get(cat[0], "symbol")
    spans, last = [], None
    for c in sorted(cps, key=lambda c: (order.index(group(c)), c)):
        if last is not None and group(c) != last:
            spans.append("<br>")
        last = group(c)
        # A combining mark is shown on a no-break space (U+00A0), so it has a
        # base to sit on and never joins the space or letter before it.
        txt = ("\u00a0" + chr(c)) if unicodedata.category(chr(c)) == "Mn" else chr(c)
        spans.append("<span>%s</span>" % _h.escape(txt))
    body = "".join(x if x == "<br>" else x + " " for x in spans)
    with open(html, encoding="utf-8") as f:
        page = f.read()
    new, n = re.subn(r"(<!-- CHARSET:BEGIN[^>]*-->).*?(<!-- CHARSET:END -->)",
                     lambda m: m.group(1) + body + m.group(2), page, flags=re.S)
    if n != 1:
        raise SystemExit("demo page: CHARSET markers not found")
    with open(html, "w", encoding="utf-8") as f:
        f.write(new)
    return len(cps)


if __name__ == "__main__":
    out = os.path.join(ROOT, "fonts")
    # Every set and its Spaced family: variable fonts and their static
    # Regular and Bold instances.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import variable
    report = variable.build_all(VARIABLE_SETS)
    n = write_charset(os.path.join(out, "ttf", f"{FAMILY}Infant-Regular.ttf"), os.path.join(ROOT, "demo", "index.html"))
    # The demo page loads its own copy of the web fonts it uses: the variable
    # fonts.
    import shutil
    demo_fonts = os.path.join(ROOT, "demo", "fonts")
    os.makedirs(demo_fonts, exist_ok=True)
    for fn in sorted(os.listdir(demo_fonts)):
        if fn.endswith(".woff2"):
            os.remove(os.path.join(demo_fonts, fn))
    for fn in sorted(os.listdir(os.path.join(out, "webfonts"))):
        if fn.endswith(".woff2") and "[wght]" in fn:
            shutil.copy(os.path.join(out, "webfonts", fn), demo_fonts)
    shutil.copy(os.path.join(ROOT, "OFL.txt"), demo_fonts)
    for d in ("ttf", "webfonts", "variable"):
        shutil.copy(os.path.join(ROOT, "OFL.txt"), os.path.join(out, d))
    print("demo page: wrote %d characters" % n)
    for k, v in report.items():
        print(k, v)
