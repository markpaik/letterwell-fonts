#!/usr/bin/env python3
"""Variable fonts for every Letterwell set in build.SETS (wght 400 to 700):
Infant, Primary, Primary Book, and Reader, each with its Spaced family.

sources/build.py draws the glyphs. Every stroke stays its own contour, so
the wght 400 master (t = 0) and the wght 700 master (t = 1) come from the
same code and have the same contours. This module

  1. builds both masters of a family and lays them out (spacing, anchors,
     kerning measured at each master),
  2. makes each glyph's contours point-compatible (harmonize()): segments that
     one master splits and the other does not are split in both, at the same
     share of the outline length between the same two corners,
  3. writes the masters as UFO sources with a designspace (sources/masters/),
  4. compiles them with fontmake to fonts/variable/<Name>[wght].ttf and WOFF2,
     with a STAT table and the named instances Regular 400, Medium 500,
     SemiBold 600, Bold 700 (Regular and Bold only where a longer name does
     not fit, see instances_for()),
  5. cuts the static Regular and Bold files from the variable fonts.

The Spaced families are the same masters with SPACED_TRACK more advance on
every spacing glyph, and kerning measured again at the wider spacing.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402

ROOT = B.ROOT
WEIGHTS = {0.0: 400, 1.0: 700}


# --------------------------------------------------------------------------
# One master
# --------------------------------------------------------------------------

def build_master(set_name, t):
    """Glyphs of one master, laid out. Returns a dict with the glyph objects,
    the laid-out paths (lay: name -> (path, advance, dx)), and P."""
    P = B.params(set_name, t)
    glyphs = B.build_glyphs(P)
    order = [".notdef", "space", "uni00A0"] + [n for n in glyphs if n not in (".notdef", "space", "uni00A0")]
    refs = B.spacing_refs(glyphs, P)
    lay = {}
    for name in order:
        g = glyphs[name]
        if getattr(g, "base", None) is None:
            lay[name] = B.layout(g, P, refs)
    if t > 0:
        # As in static Bold: the marks on dotless i (i with dieresis, breve,
        # macron, circumflex, caron) narrow so they stay inside the advance
        # of i, I_MARK_EDGE units from each edge. The narrowing changes only
        # coordinates, so it interpolates from no narrowing at wght 400.
        _, adv_i, dx_i = lay["dotlessi"]
        ax_i = B.anchor_x(glyphs["dotlessi"]) + dx_i
        maxw = 2 * (min(ax_i, adv_i - ax_i) - B.I_MARK_EDGE)
        for name, cp, base_ch, marks in B.composite_specs():
            if base_ch == "i" and any(m in B.TOP_MARKS for m in marks):
                glyphs[name] = B.make_composite(glyphs, name, base_ch, marks, P, maxw)
    for name in order:
        g = glyphs[name]
        if getattr(g, "base", None) is not None:
            lay[name] = B.layout_composite(g, P, lay[g.base])
    return dict(P=P, glyphs=glyphs, order=order, refs=refs, lay=lay, t=t, set_name=set_name)


# --------------------------------------------------------------------------
# Structure and compatibility
# --------------------------------------------------------------------------

def contours_of(path):
    """[(start, [(kind, pts...)])] for a VPath or any drawable path. Every
    contour closes on its start point: the closing line is explicit."""
    vp = path if isinstance(path, B.VPath) else B._vp_copy(path)
    out = []
    for c in vp.contours:
        start = c[0][1]
        segs = [tuple(s) for s in c[1:]]
        if not segs or math.hypot(segs[-1][-1][0] - start[0], segs[-1][-1][1] - start[1]) > 1e-7:
            segs.append(("L", start))
        out.append((start, segs))
    return out


def signature(cs):
    return tuple(tuple(s[0] for s in segs) for _, segs in cs)


def _seg_pts(p0, s):
    return [p0] + list(s[1:])


def _tan_in(p0, s):
    pts = _seg_pts(p0, s)
    end = pts[-1]
    for q in reversed(pts[:-1]):
        if math.hypot(end[0] - q[0], end[1] - q[1]) > 1e-6:
            return B._v_unit((end[0] - q[0], end[1] - q[1]))
    return None


def _tan_out(p0, s):
    pts = _seg_pts(p0, s)
    for q in pts[1:]:
        if math.hypot(q[0] - p0[0], q[1] - p0[1]) > 1e-6:
            return B._v_unit((q[0] - p0[0], q[1] - p0[1]))
    return None


def _turn(a, b):
    if a is None or b is None:
        return 180.0
    return math.degrees(math.acos(max(-1.0, min(1.0, a[0] * b[0] + a[1] * b[1]))))


CORNER_DEG = 2.0    # a turn larger than this at an on-curve point is a corner


def corners(start, segs):
    """Indices k (0 .. len(segs) - 1) of the on-curve points that start a
    segment after a corner. Index 0 (the start point) always counts."""
    n = len(segs)
    starts = [start] + [s[-1] for s in segs[:-1]]
    out = [0]
    for k in range(1, n):
        if _turn(_tan_in(starts[k - 1], segs[k - 1]), _tan_out(starts[k], segs[k])) > CORNER_DEG:
            out.append(k)
    return out, starts


def _seg_len(p0, s, n=32):
    if s[0] == "L":
        return math.hypot(s[1][0] - p0[0], s[1][1] - p0[1])
    pts = B.bez_pts(p0, s[1], s[2], s[3], n)
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def _split_seg(p0, s, f):
    """Split a segment at share f of its length. Returns two segments."""
    if s[0] == "L":
        m = (p0[0] + (s[1][0] - p0[0]) * f, p0[1] + (s[1][1] - p0[1]) * f)
        return ("L", m), ("L", s[1])
    b = (p0, s[1], s[2], s[3])
    # parameter for the arc-length share f
    N = 200
    pts = B.bez_pts(*b, N)
    acc = [0.0]
    for a, c in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.hypot(c[0] - a[0], c[1] - a[1]))
    target = f * acc[-1]
    k = next((i for i in range(1, len(acc)) if acc[i] >= target), N)
    lo = (k - 1) / N
    seglen = acc[k] - acc[k - 1]
    tt = lo + ((target - acc[k - 1]) / seglen if seglen > 0 else 0) / N
    # de Casteljau
    P0, P1, P2, P3 = b
    lerp = lambda a, c: (a[0] + (c[0] - a[0]) * tt, a[1] + (c[1] - a[1]) * tt)
    a1, a2, a3 = lerp(P0, P1), lerp(P1, P2), lerp(P2, P3)
    b1, b2 = lerp(a1, a2), lerp(a2, a3)
    m = lerp(b1, b2)
    return ("C", a1, b1, m), ("C", b2, a3, P3)


def _as_curve(p0, s):
    if s[0] == "C":
        return s
    q = s[1]
    return ("C", (p0[0] + (q[0] - p0[0]) / 3, p0[1] + (q[1] - p0[1]) / 3),
            (p0[0] + (q[0] - p0[0]) * 2 / 3, p0[1] + (q[1] - p0[1]) * 2 / 3), q)


MATCH_EPS = 0.04    # on-curve points this close (share of the span) are the same point


def _harmonize_span(pa, sa, pb, sb):
    """Two runs of segments between matching corners (pa, pb: their start
    points). Returns the runs with the same number of segments."""
    la = [_seg_len(p, s) for p, s in zip(pa, sa)]
    lb = [_seg_len(p, s) for p, s in zip(pb, sb)]
    ta, tb = sum(la) or 1.0, sum(lb) or 1.0
    fa, acc = [], 0.0
    for x in la[:-1]:
        acc += x
        fa.append(acc / ta)
    fb, acc = [], 0.0
    for x in lb[:-1]:
        acc += x
        fb.append(acc / tb)
    # merge
    i = j = 0
    add_a, add_b = [], []          # shares at which to split a and b
    while i < len(fa) or j < len(fb):
        if i < len(fa) and j < len(fb) and abs(fa[i] - fb[j]) < MATCH_EPS:
            i += 1; j += 1
        elif j >= len(fb) or (i < len(fa) and fa[i] < fb[j]):
            add_b.append(fa[i]); i += 1
        else:
            add_a.append(fb[j]); j += 1

    def apply(p0s, segs, lens, total, adds):
        if not adds:
            return list(segs)
        out = []
        bounds_ = [0.0]
        for x in lens:
            bounds_.append(bounds_[-1] + x / total)
        for k, (p0, s) in enumerate(zip(p0s, segs)):
            lo, hi = bounds_[k], bounds_[k + 1]
            cuts = [f for f in adds if lo < f < hi]
            cur_p, cur_s, cur_lo = p0, s, lo
            for f in cuts:
                share = (f - cur_lo) / (hi - cur_lo)
                s1, s2 = _split_seg(cur_p, cur_s, share)
                out.append(s1)
                cur_p, cur_s, cur_lo = s1[-1], s2, f
            out.append(cur_s)
        return out
    na = apply(pa, sa, la, ta, add_a)
    nb = apply(pb, sb, lb, tb, add_b)
    if len(na) != len(nb):
        return None
    return na, nb


HARD_DEG = 75.0     # corners that turn more than this must match one to one
SOFT_WIN = 0.25     # softer corners match the nearest one within this share of the span
INDEX_WIN = 0.25    # same structure: points within this share of the run correspond by index


def _span_shift(pa, sa, pb, sb):
    """Two runs with the same number of segments: the largest distance, as a
    share of the run, between the k-th point of one and of the other."""
    la = [_seg_len(p, s) for p, s in zip(pa, sa)]
    lb = [_seg_len(p, s) for p, s in zip(pb, sb)]
    ta, tb = sum(la) or 1.0, sum(lb) or 1.0
    worst, xa, xb = 0.0, 0.0, 0.0
    for x, y in zip(la[:-1], lb[:-1]):
        xa += x
        xb += y
        worst = max(worst, abs(xa / ta - xb / tb))
    return worst


def _turns(start, segs):
    n = len(segs)
    starts = [start] + [s[-1] for s in segs[:-1]]
    tr = [180.0] + [_turn(_tan_in(starts[k - 1], segs[k - 1]), _tan_out(starts[k], segs[k]))
                    for k in range(1, n)]
    return tr, starts


def harmonize_contour(ca, cb):
    """Make two contours point-compatible. Hard corners (and the start point)
    must match one to one. Soft corners are matched to the nearest soft corner
    of the other contour; one that has no partner becomes an ordinary split
    point in the other contour. Returns (ca, cb) or None."""
    (sa, A), (sb, Bs) = ca, cb
    # Even with the same segment kinds, the points may sit at different places
    # along the outline (a fitted stroke splits where its own error is
    # largest). So every contour is aligned by position.
    tra, sta = _turns(sa, A)
    trb, stb = _turns(sb, Bs)
    if tuple(s[0] for s in A) == tuple(s[0] for s in Bs):
        # Same kinds: corners correspond by index, and so do the points
        # between them. Both masters come from the same drawing code, so the
        # k-th point of a run is the same point of the design in both (a stop
        # on an arc, a break of a fixed stroke), even where a terminal that
        # moves with the weight shifts its share of the run. Matching such
        # points by position would pair a quarter-turn point of one master
        # with a stop of the other and split both runs: the quarter ellipse
        # that c and e share with o would then differ from the o. Only a run
        # whose points lie far apart (more than INDEX_WIN of the run) is
        # aligned by position.
        anchors = [k for k in range(len(A)) if max(tra[k], trb[k]) > CORNER_DEG] + [len(A)]
        outa, outb = [], []
        for a0, a1 in zip(anchors, anchors[1:]):
            if _span_shift(sta[a0:a1], A[a0:a1], stb[a0:a1], Bs[a0:a1]) <= INDEX_WIN:
                outa.extend(A[a0:a1]); outb.extend(Bs[a0:a1])
                continue
            r = _harmonize_span(sta[a0:a1], A[a0:a1], stb[a0:a1], Bs[a0:a1])
            if r is None:
                return None
            outa.extend(r[0]); outb.extend(r[1])
        return _same_kinds(sa, outa, sb, outb)
    ha = [k for k in range(len(A)) if tra[k] >= HARD_DEG]
    hb = [k for k in range(len(Bs)) if trb[k] >= HARD_DEG]
    if len(ha) != len(hb):
        return None
    la = [_seg_len(p, q) for p, q in zip(sta, A)]
    lb = [_seg_len(p, q) for p, q in zip(stb, Bs)]
    anchors_a, anchors_b = [], []
    ha2, hb2 = ha + [len(A)], hb + [len(Bs)]
    for (a0, a1), (b0, b1) in zip(zip(ha2, ha2[1:]), zip(hb2, hb2[1:])):
        anchors_a.append(a0); anchors_b.append(b0)
        ta, tb = sum(la[a0:a1]) or 1.0, sum(lb[b0:b1]) or 1.0
        fa = [(sum(la[a0:k]) / ta, k) for k in range(a0 + 1, a1) if tra[k] > CORNER_DEG]
        fb = [(sum(lb[b0:k]) / tb, k) for k in range(b0 + 1, b1) if trb[k] > CORNER_DEG]
        j0 = 0
        for f, k in fa:
            best = None
            for j in range(j0, len(fb)):
                d = abs(fb[j][0] - f)
                if d < SOFT_WIN and (best is None or d < best[0]):
                    best = (d, j)
            if best is not None:
                anchors_a.append(k); anchors_b.append(fb[best[1]][1])
                j0 = best[1] + 1
    aa, ab = anchors_a + [len(A)], anchors_b + [len(Bs)]
    outa, outb = [], []
    for (a0, a1), (b0, b1) in zip(zip(aa, aa[1:]), zip(ab, ab[1:])):
        r = _harmonize_span(sta[a0:a1], A[a0:a1], stb[b0:b1], Bs[b0:b1])
        if r is None:
            return None
        outa.extend(r[0]); outb.extend(r[1])
    return _same_kinds(sa, outa, sb, outb)


def _same_kinds(sa, outa, sb, outb):
    """Same kind of segment in both: a line that meets a curve becomes a curve."""
    pa, pb = sa, sb
    fa2, fb2 = [], []
    for x, y in zip(outa, outb):
        if x[0] != y[0]:
            x, y = _as_curve(pa, x), _as_curve(pb, y)
        fa2.append(x); fb2.append(y)
        pa, pb = x[-1], y[-1]
    return (sa, fa2), (sb, fb2)


EQ_KEEP_DEG = 0.3   # equalize_joins: a join that turns less than this at every middle weight stays as drawn
EQ_MID_TS = (0.25, 0.5, 0.75)


def equalize_joins(ca, cb):
    """At every join where two curves meet smoothly in both masters, give the
    incoming and outgoing handles the same length ratio in both masters. The
    interpolated handles then stay on one line at every weight, so a smooth
    join never kinks at a middle weight. Each master keeps the sum of its two
    handle lengths and their directions.

    A join that stays smooth by itself is left exactly as drawn: where the
    tangent has nearly the same direction in both masters (a stop at a fixed
    angle of an ellipse), the interpolated handles stay in line within
    EQ_KEEP_DEG whatever their lengths. Changing them would bend the curve
    in one letter and not in another that shares it (c and e against o)."""
    (sa, A), (sb, Bs) = ca, cb
    A, Bs = [list(x) for x in A], [list(x) for x in Bs]
    n = len(A)
    for k in range(n):
        p, q = A[k - 1], A[k]          # p ends at the join, q starts there
        p2, q2 = Bs[k - 1], Bs[k]
        if not (p[0] == q[0] == p2[0] == q2[0] == "C"):
            continue
        J, J2 = p[3], p2[3]
        hin, hout = _v(J, p[2]), _v(q[1], J)
        hin2, hout2 = _v(J2, p2[2]), _v(q2[1], J2)
        L = [math.hypot(*h) for h in (hin, hout, hin2, hout2)]
        if min(L) < 1e-6:
            continue
        if _turn(B._v_unit(hin), B._v_unit(hout)) > 0.5 or _turn(B._v_unit(hin2), B._v_unit(hout2)) > 0.5:
            continue
        mid = max(_turn(B._v_unit((hin[0] + (hin2[0] - hin[0]) * t, hin[1] + (hin2[1] - hin[1]) * t)),
                        B._v_unit((hout[0] + (hout2[0] - hout[0]) * t, hout[1] + (hout2[1] - hout[1]) * t)))
                  for t in EQ_MID_TS)
        if mid < EQ_KEEP_DEG:
            continue
        r = math.sqrt((L[0] / L[1]) * (L[2] / L[3]))
        for seg_in, seg_out, Jx, la, lb, hi, ho in ((p, q, J, L[0], L[1], hin, hout), (p2, q2, J2, L[2], L[3], hin2, hout2)):
            tot = la + lb
            na, nb = tot * r / (1 + r), tot / (1 + r)
            ui, uo = B._v_unit(hi), B._v_unit(ho)
            seg_in[2] = (Jx[0] - ui[0] * na, Jx[1] - ui[1] * na)
            seg_out[1] = (Jx[0] + uo[0] * nb, Jx[1] + uo[1] * nb)
    return (sa, [tuple(x) for x in A]), (sb, [tuple(x) for x in Bs])


def _v(a, b):
    return (a[0] - b[0], a[1] - b[1])


def harmonize(pa, pb):
    """Point-compatible versions of two glyph outlines (contour lists), or
    (None, reason)."""
    ca, cb = contours_of(pa), contours_of(pb)
    if len(ca) != len(cb):
        return None, "contours %d vs %d" % (len(ca), len(cb))
    oa, ob = [], []
    for k, (x, y) in enumerate(zip(ca, cb)):
        r = harmonize_contour(x, y)
        if r is None:
            kx = [a for a in _turns(*x)[0] if a >= HARD_DEG]
            ky = [a for a in _turns(*y)[0] if a >= HARD_DEG]
            return None, "contour %d: hard corners %d vs %d (segments %d vs %d)" % (k, len(kx), len(ky), len(x[1]), len(y[1]))
        r = equalize_joins(*r)
        oa.append(r[0]); ob.append(r[1])
    return (oa, ob), None


def compat_report(m0, m1):
    """(same before, same after harmonize, failures) for two masters."""
    same0, same1, fails = 0, 0, []
    for name in m0["order"]:
        a, b = m0["lay"][name][0], m1["lay"][name][0]
        ca, cb = contours_of(a), contours_of(b)
        if signature(ca) == signature(cb):
            same0 += 1
            same1 += 1
            continue
        r, why = harmonize(a, b)
        if r is None:
            fails.append((name, why))
        else:
            same1 += 1
    return same0, same1, fails


# --------------------------------------------------------------------------
# Anchors, kerning, features
# --------------------------------------------------------------------------

def anchors_of(m, lay):
    """Mark anchors of one master at its own layout (as build_font writes them
    into the mark feature). Bases: top, bottom, ogonek. Marks: _top and top
    (mkmk), _bottom, _ogonek."""
    P, glyphs = m["P"], m["glyphs"]
    an_all = {}
    for name in m["order"]:
        g = glyphs[name]
        path, adv, dx = lay[name]
        if g.band and not g.zero:
            caps = g.band == "c"
            base = glyphs[g.base] if getattr(g, "base", None) else g
            if getattr(g, "stack_top", None):
                ty = g.stack_top + P.mark_gap * 0.42 - P.mark_gap
            else:
                ty = B.top_y(base, P) - (P.mark_gap * 0.2 if caps else 0)
            an = {"top": (round(B.anchor_x(g) + dx), round(ty))}
            bx = g.bx if g.bx is not None else B.anchor_x(g)
            an["bottom"] = (round(bx + dx), 0)
            if getattr(g, "base", None) is None:
                an["ogonek"] = (round(B.ogonek_x(name, g, P) + dx), 0)
            an_all[name] = an
    nb = int(round(lay["uni00A0"][1])) // 2
    an_all["uni00A0"] = {"top": (nb, P.xh), "bottom": (nb, 0), "ogonek": (nb, 0)}
    dc = int(round(lay["uni25CC"][1])) // 2
    an_all["uni25CC"] = {"top": (dc, P.xh), "bottom": (dc, 0), "ogonek": (dc, 0)}
    for c in B.TOP_MARKS:
        n = B.comb_name(c)
        t = B.bounds(glyphs[n].path())[3]
        an_all[n] = {"_top": (0, P.xh), "top": (0, round(t + P.mark_gap * 0.42 - P.mark_gap))}
    for c in B.BOTTOM_MARKS:
        an_all[B.comb_name(c)] = {"_ogonek" if c == 0x328 else "_bottom": (0, 0)}
    return an_all


def kerning_of(m, lay, track=0, scale=1.0):
    """Class kerning, gap guards and exit guards measured at one master.
    Returns {(left, right): value} with group names public.kern1.<first
    glyph> / public.kern2.<first glyph>, and the groups."""
    names = set(B.unicode_map().values())
    B.kern_feature(m["P"], m["glyphs"], lay, m["refs"], names, track=track, scale=scale)
    d = B.kern_feature.data
    groups, kern = {}, {}
    for lgrp, rgrp, k in d["rules"]:
        gl, gr = "public.kern1." + lgrp[0], "public.kern2." + rgrp[0]
        groups[gl], groups[gr] = list(lgrp), list(rgrp)
        kern[(gl, gr)] = k
    for a, c, k in d["pairs"]:
        kern[(a, c)] = k
    for b, k in d["guard"]:
        for a in d["qs"]:
            kern[(a, b)] = k           # the q guard wins, as in the static feature order
    return kern, groups


def features_text(spaced, P):
    """Feature text of a family. P: the parameters of one of its masters,
    after build_glyphs (the stylistic sets of the set, P.subs)."""
    top = [B.comb_name(c) for c in B.TOP_MARKS]
    bot = [B.comb_name(c) for c in B.BOTTOM_MARKS]
    L = ["languagesystem DFLT dflt;", "languagesystem latn dflt;", "",
         "@TOPMARKS = [%s];" % " ".join(top),
         "@BOTMARKS = [%s];" % " ".join(bot),
         "lookup DOTLESS { sub i by dotlessi; sub j by uni0237; sub iogonek by iogonek.dotless; } DOTLESS;",
         "feature ccmp {",
         "  sub [i j iogonek]' lookup DOTLESS @TOPMARKS;",
         "  sub [i j iogonek]' lookup DOTLESS @BOTMARKS @TOPMARKS;",
         "} ccmp;"]
    L += B.stylistic_sets_fea(P)
    # Kerning, mark and mkmk come from the UFO kerning and anchors (ufo2ft).
    L += ["feature kern {", "  # Automatic Code"]
    if spaced:
        # A decimal point or thousands comma between two figures keeps the
        # base family's gaps (see build.kern_feature).
        T = B.SPACED_TRACK
        L += ["  @FIGURES = [zero one two three four five six seven eight nine];",
              "  lookup FIGURE_SEPARATORS {",
              "    pos @FIGURES [period comma]' <%d 0 %d 0> @FIGURES;" % (-T, -2 * T),
              "  } FIGURE_SEPARATORS;"]
    L.append("} kern;")
    return "\n".join(L) + "\n"


MID_GUARD_TS = (1 / 3, 1 / 2, 2 / 3)   # middle weights (500, 550, 600) where the pair gaps are measured again


class _Drawn:
    def __init__(self, cs):
        self.cs = cs

    def draw(self, pen):
        draw_contours(pen, self.cs)


def mid_guard(o0, o1, w0, w1, k0, k1, groups, names):
    """The pair gaps at the middle weights. The kerning is measured at the two
    masters, but where ink of two letters comes near only in a band of rows
    that shifts with the weight (the lower end of C over the foot of A, the q
    tail under a slash), the gap at 500 or 600 can be smaller than at both
    ends. Every kerned pair is measured again on the interpolated outlines and
    the interpolated kern (2-unit rows, rows up to 12 units apart compared,
    as in kern_feature's fine_gap). Where the gap falls below the smaller of
    the two master gaps and below PAIR_GAP + GAP_MARGIN, the kern value at
    both masters goes up (in steps of 5) until it does not.
    o0, o1: outlines (contours) per glyph at the masters, w0, w1: advances,
    k0, k1: kerning dicts (changed in place), groups: kerning groups.
    Returns [(key, raise)]."""
    import operator
    Y0, Y1, ST, DY = -320, 1150, 2, 12
    INF = float("inf")
    cache = {}

    def rows(n, t):
        """(-right edge per row, left edge per row widened over DY rows either way)."""
        if (n, t) not in cache:
            cs = [((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t),
                   [(sa[0],) + tuple((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                                     for p, q in zip(sa[1:], sb[1:])) for sa, sb in zip(segs_a, segs_b)])
                  for (a, segs_a), (b, segs_b) in zip(o0[n], o1[n])]
            r = B.ink_rows(_Drawn(cs), Y0, Y1, ST)
            ys = sorted(r)
            NR = [(-r[y][1] if r[y] else INF) for y in ys]
            L = [(r[y][0] if r[y] else INF) for y in ys]
            k = DY // ST
            Ld = [min(L[max(0, i - k):i + k + 1]) for i in range(len(L))]
            cache[(n, t)] = (NR, Ld)
        return cache[(n, t)]

    def gap(a, b, t, k):
        NRa = rows(a, t)[0]
        Ldb = rows(b, t)[1]
        m = min(map(operator.add, NRa, Ldb))
        return w0[a] + (w1[a] - w0[a]) * t + k + m

    keys = set(k0) | set(k1)
    pairs = {}
    for key in keys:
        a, b = key
        la = groups.get(a, [a]) if a.startswith("public.kern1.") else [a]
        lb = groups.get(b, [b]) if b.startswith("public.kern2.") else [b]
        for x in la:
            for y in lb:
                if x not in names or y not in names or not o0.get(x) or not o0.get(y):
                    continue
                # A glyph pair wins over a class pair.
                eff = (x, y) if (x, y) in keys else key
                pairs.setdefault(eff, set()).add((x, y))
    limit = B.PAIR_GAP + B.GAP_MARGIN
    out = []
    for key, members in sorted(pairs.items()):
        kk0, kk1 = k0.get(key, 0), k1.get(key, 0)
        ends = min(min(gap(x, y, 0.0, kk0), gap(x, y, 1.0, kk1)) for x, y in members)
        target = min(limit, ends)
        add = 0
        while add < 200:
            mid = min(gap(x, y, t, kk0 + (kk1 - kk0) * t + add) for x, y in members for t in MID_GUARD_TS)
            if mid >= target - 0.5:
                break
            add += 5
        if add:
            k0[key], k1[key] = kk0 + add, kk1 + add
            out.append((key, add))
    return out


# --------------------------------------------------------------------------
# Spaced masters
# --------------------------------------------------------------------------

def track_contours(cs, dx):
    def sh(p):
        return (round(p[0], 2) + dx, p[1])
    return [(sh(st), [(s[0],) + tuple(sh(q) for q in s[1:]) for s in segs]) for st, segs in cs]


# --------------------------------------------------------------------------
# UFO and designspace
# --------------------------------------------------------------------------

def _r(p):
    return (round(p[0], 2), round(p[1], 2))


def draw_contours(pen, cs):
    for st, segs in cs:
        st = _r(st)
        pen.moveTo(st)
        for k, s in enumerate(segs):
            pts = [_r(q) for q in s[1:]]
            if k == len(segs) - 1:
                pts[-1] = st
            if s[0] == "L":
                pen.lineTo(pts[0])
            else:
                pen.curveTo(*pts)
        pen.closePath()


def write_ufo(path, family, style, weight, m, outlines, widths, anchors, kern, groups, fea, metrics):
    import ufoLib2
    f = ufoLib2.Font()
    i = f.info
    i.familyName, i.styleName = family, style
    i.styleMapFamilyName, i.styleMapStyleName = family, style.lower()
    i.versionMajor, i.versionMinor = int(B.VERSION.split(".")[0]), int(B.VERSION.split(".")[1])
    i.copyright = B.COPYRIGHT
    i.unitsPerEm = 1000
    i.ascender, i.descender = B.STACK_LIMIT, -300
    i.xHeight, i.capHeight = m["P"].xh, m["P"].cap
    i.openTypeHheaAscender, i.openTypeHheaDescender, i.openTypeHheaLineGap = B.STACK_LIMIT, -300, 0
    i.openTypeOS2TypoAscender, i.openTypeOS2TypoDescender, i.openTypeOS2TypoLineGap = B.STACK_LIMIT, -300, 0
    i.openTypeOS2WinAscent, i.openTypeOS2WinDescent = metrics["win_asc"], metrics["win_desc"]
    i.openTypeOS2WeightClass = weight
    i.openTypeOS2WidthClass = 5
    i.openTypeOS2Type = []
    i.openTypeOS2VendorID = "    "
    i.openTypeOS2Selection = [7]
    i.openTypeOS2Panose = [2, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    i.openTypeOS2SubscriptXSize, i.openTypeOS2SubscriptYSize = 650, 600
    i.openTypeOS2SubscriptXOffset, i.openTypeOS2SubscriptYOffset = 0, 75
    i.openTypeOS2SuperscriptXSize, i.openTypeOS2SuperscriptYSize = 650, 600
    i.openTypeOS2SuperscriptXOffset, i.openTypeOS2SuperscriptYOffset = 0, 350
    strike = round(m["P"].sb * 0.8)
    i.openTypeOS2StrikeoutSize, i.openTypeOS2StrikeoutPosition = strike, round(B._math_y(m["P"]) + strike / 2)
    i.postscriptUnderlinePosition, i.postscriptUnderlineThickness = -110, metrics["underline"]
    i.postscriptIsFixedPitch = False
    i.openTypeNameManufacturer = "The %s Project Authors" % B.FAMILY
    i.openTypeNameManufacturerURL = B.REPO_URL
    i.openTypeNameDescription = "Early-literacy serif with letterforms drawn from vertical manuscript handwriting."
    i.openTypeNameLicense = ("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
                             "This license is available with a FAQ at: https://openfontlicense.org")
    i.openTypeNameLicenseURL = "https://openfontlicense.org"
    i.openTypeGaspRangeRecords = [{"rangeMaxPPEM": 65535, "rangeGaspBehavior": [0, 1, 2, 3]}]
    cmap = B.unicode_map()
    uni = {}
    for cp, n in cmap.items():
        uni.setdefault(n, []).append(cp)
    marks = {B.comb_name(c) for c in B.ALL_MARKS}
    cats = {}
    for name in m["order"]:
        g = f.newGlyph(name)
        g.width = int(round(widths[name]))
        g.unicodes = sorted(uni.get(name, []))
        draw_contours(g.getPen(), outlines[name])
        for an, (x, y) in sorted(anchors.get(name, {}).items()):
            g.appendAnchor({"name": an, "x": x, "y": y})
        if name in marks:
            cats[name] = "mark"
        elif outlines[name] or name == "uni00A0":
            cats[name] = "base"
    f.lib["public.glyphOrder"] = list(m["order"])
    f.lib["public.openTypeCategories"] = cats
    f.lib["com.github.googlei18n.ufo2ft.useProductionNames"] = False
    for gname, members in sorted(groups.items()):
        f.groups[gname] = members
    for (a, b), v in sorted(kern.items()):
        f.kerning[(a, b)] = v
    f.features.text = fea
    if os.path.isdir(path):
        import shutil
        shutil.rmtree(path)
    f.save(path)


def write_designspace(path, family, ps_family, ufos):
    from fontTools.designspaceLib import (AxisDescriptor, AxisLabelDescriptor, DesignSpaceDocument,
                                          InstanceDescriptor, SourceDescriptor)
    ds = DesignSpaceDocument()
    a = AxisDescriptor()
    a.tag, a.name = "wght", "Weight"
    a.minimum, a.default, a.maximum = 400, 400, 700
    styles = instances_for(family)
    a.axisLabels = [AxisLabelDescriptor(name=style, userValue=w, elidable=style == "Regular",
                                        linkedUserValue=700 if style == "Regular" else None)
                    for w, style in styles]
    ds.addAxis(a)
    for fn, w, style in ufos:
        sd = SourceDescriptor()
        sd.filename, sd.familyName, sd.styleName = fn, family, style
        sd.location = {"Weight": w}
        ds.addSource(sd)
    for w, style in styles:
        inst = InstanceDescriptor()
        inst.familyName, inst.styleName = family, style
        inst.location = {"Weight": w}
        inst.postScriptFontName = "%s-%s" % (ps_family, style)
        inst.styleMapFamilyName = family if style in ("Regular", "Bold") else "%s %s" % (family, style)
        inst.styleMapStyleName = style.lower() if style in ("Regular", "Bold") else "regular"
        ds.addInstance(inst)
    ds.write(path)


INSTANCES = [(400, "Regular"), (500, "Medium"), (600, "SemiBold"), (700, "Bold")]
NAME_LIMIT = 31     # longest font name in a font menu: the limit of Microsoft Office on Windows


def instances_for(family):
    """The named styles of a family. A font menu lists Regular and Bold
    under the family name, and Medium and SemiBold under the family name plus
    the style name ("Letterwell Infant SemiBold"). Each of those menu names
    must stay within NAME_LIMIT characters. A family names Medium and
    SemiBold only if both fit: "Letterwell Primary Spaced SemiBold",
    "Letterwell Infant Spaced SemiBold", "Letterwell Reader Spaced SemiBold",
    and "Letterwell Primary Book SemiBold" do not, so the Spaced families
    and Primary Book name only Regular and Bold. Every weight from 400 to
    700 still works through the axis."""
    if len(family) > NAME_LIMIT:
        raise SystemExit("family name too long: %s (%d characters)" % (family, len(family)))
    middle = all(len("%s %s" % (family, s)) <= NAME_LIMIT for _, s in INSTANCES if s not in ("Regular", "Bold"))
    return [(w, s) for w, s in INSTANCES if middle or s in ("Regular", "Bold")]


# --------------------------------------------------------------------------
# A family: masters, UFOs, variable font, statics
# --------------------------------------------------------------------------

MASTERS = os.path.join(ROOT, "sources", "masters")
MARK_CONTOURS = {}   # set name -> {glyph: number of mark contours}, from build_family_sources()


def build_family_sources(set_name, log=print):
    """Build both masters of a set, harmonize them, and write the UFOs and
    designspaces of the base family and its Spaced family. Returns the two
    designspace paths and a compatibility report."""
    import time
    t0 = time.time()
    m0, m1 = build_master(set_name, 0.0), build_master(set_name, 1.0)
    order = m0["order"]
    report = dict(glyphs=len(order))
    same = sum(1 for n in order if signature(contours_of(m0["lay"][n][0])) == signature(contours_of(m1["lay"][n][0])))
    report["same_before"] = same
    outl = {0.0: {}, 1.0: {}}
    for n in order:
        r, why = harmonize(m0["lay"][n][0], m1["lay"][n][0])
        if r is None:
            raise SystemExit("%s %s: masters not compatible: %s" % (set_name, n, why))
        outl[0.0][n], outl[1.0][n] = r
    report["compatible"] = sum(1 for n in order if signature(outl[0.0][n]) == signature(outl[1.0][n]))
    # Mark contours of each glyph (the last ones in its contour list), for
    # joint_smooth(): every contour of a mark, the marks of an accented letter.
    mark_names = {B.comb_name(c) for c in B.ALL_MARKS} | {n for n, _, _ in B.SPACING_MARKS}
    mc = {}
    for n in order:
        g = m0["glyphs"][n]
        if n in mark_names:
            mc[n] = len(outl[0.0][n])
        elif getattr(g, "mark_paths", None):
            mc[n] = sum(len(B.vnorm(p).contours) for p in g.mark_paths)
    MARK_CONTOURS[set_name] = mc
    log("%s: masters built and harmonized (%d of %d same structure before, %d after) %.0fs"
        % (set_name, same, len(order), report["compatible"], time.time() - t0))
    ys = [q[1] for o in outl.values() for cs in o.values() for st, segs in cs for s in segs for q in s[1:]]
    if max(ys) > B.STACK_LIMIT:
        raise SystemExit("%s: ink above the ascender %d" % (set_name, B.STACK_LIMIT))
    metrics = dict(win_asc=max(B.STACK_LIMIT, math.ceil(max(ys))), win_desc=max(300, math.ceil(-min(ys))),
                   underline=round(B.params(set_name, 0.0).sh * 0.8))
    os.makedirs(MASTERS, exist_ok=True)
    out = []
    for spaced in (False, True):
        family = "%s %s%s" % (B.FAMILY, set_name, " Spaced" if spaced else "")
        ps = family.replace(" ", "")
        per = {}
        groups = {}
        for m in (m0, m1):
            lay = B.apply_track(m["glyphs"], m["lay"]) if spaced else m["lay"]
            o = outl[m["t"]]
            if spaced:
                o = {n: track_contours(o[n], lay[n][2] - m["lay"][n][2]) for n in order}
            widths = {n: lay[n][1] for n in order}
            anchors = anchors_of(m, lay)
            kern, grp = kerning_of(m, lay, track=B.SPACED_TRACK if spaced else 0,
                                   scale=B.SPACED_KERN if spaced else 1.0)
            for k, v in grp.items():
                if k in groups and groups[k] != v:
                    raise SystemExit("kerning group %s differs between masters" % k)
                groups[k] = v
            per[m["t"]] = (m, o, widths, anchors, kern)
        (_, o0, w0, _, k0), (_, o1, w1, _, k1) = per[0.0], per[1.0]
        raised = mid_guard(o0, o1, w0, w1, k0, k1, groups, set(order))
        report["mid_guard" + ("_spaced" if spaced else "")] = len(raised)
        log("%s: %d kerning pairs raised for the middle weights: %s"
            % (family, len(raised), " ".join("%s/%s+%d" % (a.split(".")[-1], b.split(".")[-1], d)
                                            for (a, b), d in raised[:40])))
        ufos = []
        for t, (m, o, widths, anchors, kern) in per.items():
            style = "Regular" if t == 0 else "Bold"
            fn = "%s-%s.ufo" % (ps, style)
            write_ufo(os.path.join(MASTERS, fn), family, style, WEIGHTS[t], m, o, widths, anchors, kern,
                      groups, features_text(spaced, m["P"]), metrics)
            ufos.append((fn, WEIGHTS[t], style))
        dsp = os.path.join(MASTERS, ps + ".designspace")
        write_designspace(dsp, family, ps, ufos)
        out.append((dsp, family, ps))
        log("%s: UFO masters and designspace written %.0fs" % (family, time.time() - t0))
    return out, report


CONVERSION_ERROR = None   # cubic to quadratic: largest error in font units (None: the fontmake default, 1 unit)


def compile_vf(dsp, ps, outdir):
    import subprocess
    os.makedirs(outdir, exist_ok=True)
    ttf = os.path.join(outdir, "%s[wght].ttf" % ps)
    cmd = [os.path.join(os.path.dirname(sys.executable), "fontmake"), "-m", dsp, "-o", "variable",
           "--output-path", ttf, "--no-production-names", "--drop-implied-oncurves"]
    if CONVERSION_ERROR is not None:
        cmd += ["--conversion-error", repr(CONVERSION_ERROR / 1000.0)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(r.stdout[-4000:] + r.stderr[-4000:])
        raise SystemExit("fontmake failed for " + dsp)
    return ttf


def _overlapping(glyphset, name):
    """True if the glyph's contours overlap (the filled area is smaller than
    the sum of the contour areas)."""
    import pathops
    from fontTools.pens.areaPen import AreaPen
    ap = AreaPen(glyphset)
    glyphset[name].draw(ap)
    raw = abs(ap.value)
    p = pathops.Path()
    glyphset[name].draw(p.getPen())
    if raw == 0:
        return False
    p.simplify(fix_winding=True, keep_starting_points=False)
    return raw - abs(p.area) > 1.0


def smooth_coords(co, flags, ends, max_turn, reach=3, passes=3):
    """build.smooth_joins() on a plain coordinate list, without dropping any
    point (a variable glyph must keep its point count): an off-curve point
    next to a smooth on-curve join that turns by less than max_turn moves,
    within reach units, to the whole-unit place that makes the join smoothest.
    Between two curves only the shorter handle moves (build.join_movers()),
    and never to a place that puts a hook in its curve (build.hook_depth())."""
    co = [tuple(p) for p in co]

    def turn(a, p, b):
        din, dout = (p[0] - a[0], p[1] - a[1]), (b[0] - p[0], b[1] - p[1])
        if math.hypot(*din) < 0.5 or math.hypot(*dout) < 0.5:
            return 180.0
        return abs((math.degrees(math.atan2(dout[1], dout[0]) - math.atan2(din[1], din[0])) + 180) % 360 - 180)
    start = 0
    for end in ends:
        n = end - start + 1
        nb = lambda i, k, start=start, n=n: start + (i - start + k) % n
        smooth, bad = set(), set()
        for i in range(start, end + 1):
            if flags[i] & 1 and n > 2:
                ia, ib = nb(i, -1), nb(i, 1)
                if (flags[ia] & 1) and (flags[ib] & 1):
                    continue
                t = turn(co[ia], co[i], co[ib])
                if t <= max_turn:
                    smooth.add(i)
                    if t >= 0.3:
                        bad.add(i)
        movers = B.join_movers(co, flags, bad, nb)
        for _ in range(passes):
            for q in movers:
                owners = [i for i in (nb(q, -1), nb(q, 1)) if i in smooth]
                if not owners:
                    continue
                cost = lambda: max(B.SMOOTH_OK, max(turn(co[nb(i, -1)], co[i], co[nb(i, 1)]) for i in owners))
                x0, y0 = co[q]
                best = (cost(), 0.0, (x0, y0))
                hook0 = B.hook_depth(co, flags, q, nb)
                for dx in range(-reach, reach + 1):
                    for dy in range(-reach, reach + 1):
                        if dx == dy == 0:
                            continue
                        co[q] = (x0 + dx, y0 + dy)
                        if B.hook_depth(co, flags, q, nb) > hook0 + 1e-9:
                            continue      # never a hook in the curve
                        key = (cost(), math.hypot(dx, dy), co[q])
                        if key[:2] < best[:2]:
                            best = key
                co[q] = best[2]
        start = end + 1
    return co


def _turn3(a, p, b):
    din, dout = (p[0] - a[0], p[1] - a[1]), (b[0] - p[0], b[1] - p[1])
    if math.hypot(*din) < 0.5 or math.hypot(*dout) < 0.5:
        return 180.0
    return abs((math.degrees(math.atan2(dout[1], dout[0]) - math.atan2(din[1], din[0])) + 180) % 360 - 180)


MID_TS = (0.0, 1 / 3, 0.5, 2 / 3, 1.0)


MARK_REACH = 3      # joint_smooth: reach on the contours of marks (small handles need more room)


def joint_smooth(c0, c1, flags, ends, max_turn, reach=2, passes=3, mark_from=None):
    """Rounding breaks at middle weights. A smooth on-curve join between two
    off-curve points stays smooth at every weight only if the two handles are
    in line and keep the same length ratio at both masters. After rounding to
    whole units they rarely do, so the join breaks by a few degrees at 500 and
    600. Each off-curve point next to such a join moves, within reach units
    and in each master separately, to the whole-unit place that makes the
    joins it touches smoothest across the axis (at 400, 500, 550, 600, 700).
    Of the two handles of a join only the shorter one moves (the shorter by
    the sum of its lengths at the two masters, see build.join_movers()), so
    a long curve that letters share stays the same curve in each of them.
    No point is added or dropped. Contours from index mark_from on (the
    marks of an accented letter, or every contour of a mark) use MARK_REACH."""
    c0, c1 = [tuple(p) for p in c0], [tuple(p) for p in c1]
    lerp = lambda i, t: (c0[i][0] + (c1[i][0] - c0[i][0]) * t, c0[i][1] + (c1[i][1] - c0[i][1]) * t)
    start = 0
    base_reach = reach
    for ci, end in enumerate(ends):
        reach = MARK_REACH if mark_from is not None and ci >= mark_from else base_reach
        n = end - start + 1
        nb = lambda i, k, start=start, n=n: start + (i - start + k) % n
        joins = []
        for i in range(start, end + 1):
            ia, ib = nb(i, -1), nb(i, 1)
            if n < 3 or not flags[i] & 1 or flags[ia] & 1 or flags[ib] & 1:
                continue
            if max(_turn3(c0[ia], c0[i], c0[ib]), _turn3(c1[ia], c1[i], c1[ib])) > max_turn:
                continue          # a designed corner
            joins.append(i)
        jset = set(joins)

        def turn_of(owners):
            return max(_turn3(lerp(nb(i, -1), t), lerp(i, t), lerp(nb(i, 1), t)) for i in owners for t in MID_TS)

        def cost(owners):       # the least move that makes the joins smooth (build.join_movers())
            return max(B.SMOOTH_OK, turn_of(owners))
        bad = [i for i in joins if turn_of([i]) >= 0.5]
        movers = set()
        for i in bad:
            ia, ib = nb(i, -1), nb(i, 1)
            la, lb = (sum(math.hypot(c[j][0] - c[i][0], c[j][1] - c[i][1]) for c in (c0, c1)) for j in (ia, ib))
            movers.update([ia, ib] if abs(la - lb) <= 1e-6 else [ia if la < lb else ib])
        movers = sorted(movers)
        for _ in range(passes):
            for q in movers:
                owners = [i for i in (nb(q, -1), nb(q, 1)) if i in jset]
                if not owners:
                    continue
                for cm in (c0, c1):
                    x0, y0 = cm[q]
                    best = (cost(owners), 0.0, (x0, y0))
                    hook0 = B.hook_depth(cm, flags, q, nb)
                    for dx in range(-reach, reach + 1):
                        for dy in range(-reach, reach + 1):
                            if dx == dy == 0:
                                continue
                            cm[q] = (x0 + dx, y0 + dy)
                            if B.hook_depth(cm, flags, q, nb) > hook0 + 1e-9:
                                continue      # never a hook in the curve
                            key = (cost(owners), math.hypot(dx, dy), cm[q])
                            if key[:2] < best[:2]:
                                best = key
                    cm[q] = best[2]
        start = end + 1
    return c0, c1


def smooth_vf(f, bold, marks=None):
    """Smooth the rounding breaks at both ends of the axis (see smooth_coords)
    and write the glyph deltas again from the two smoothed outlines.
    marks: {glyph: number of mark contours at the end of its contour list}."""
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    glyf, gvar = f["glyf"], f["gvar"]
    bglyf = bold["glyf"]
    n_glyphs = 0
    for gn in f.getGlyphOrder():
        g = glyf[gn]
        if g.numberOfContours <= 0 or len(gvar.variations.get(gn, [])) != 1:
            continue
        var = gvar.variations[gn][0]
        ends = list(g.endPtsOfContours)
        c0 = list(g.coordinates)
        c1 = list(bglyf[gn].coordinates)
        s0 = smooth_coords(c0, g.flags, ends, STATIC_SMOOTH_TURN)
        s1 = smooth_coords(c1, g.flags, ends, STATIC_SMOOTH_TURN)
        nm = (marks or {}).get(gn, 0)
        s0, s1 = joint_smooth(s0, s1, g.flags, ends, STATIC_SMOOTH_TURN,
                              mark_from=max(0, len(ends) - nm) if nm else None)
        if s0 == [tuple(p) for p in c0] and s1 == [tuple(p) for p in c1]:
            continue
        full = GlyphCoordinates(c0 + [(0, 0)] * 4)
        var.calcInferredDeltas(full, ends)          # iup adds the four phantom points itself
        phantom = [d if d is not None else (0, 0) for d in var.coordinates[len(c0):]]
        var.coordinates = ([(int(round(b[0] - a[0])), int(round(b[1] - a[1]))) for a, b in zip(s0, s1)]
                           + [(int(round(d[0])), int(round(d[1]))) for d in phantom])
        g.coordinates = GlyphCoordinates(s0)
        g.recalcBounds(glyf)
        var.optimize(GlyphCoordinates(s0 + [(0, 0)] * 4), ends, tolerance=0.5)
        adv = f["hmtx"].metrics[gn][0]
        f["hmtx"].metrics[gn] = (adv, g.xMin)
        n_glyphs += 1
    return n_glyphs


def copy_shifted(f, base):
    """Spaced variable font: every glyph takes the finished (smoothed) outline
    and deltas of the base variable font, moved right by SPACED_TRACK / 2 on
    every spacing glyph. A Spaced glyph is then a pure x shift of the base
    glyph at every weight (smoothing each font on its own could round a few
    points differently)."""
    import copy
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    glyf, bglyf = f["glyf"], base["glyf"]
    gvar, bgvar = f["gvar"], base["gvar"]
    hm, bhm = f["hmtx"].metrics, base["hmtx"].metrics
    half = B.SPACED_TRACK // 2
    n = 0
    for gn in f.getGlyphOrder():
        bg = bglyf[gn]
        if bg.numberOfContours <= 0:
            continue
        adv, badv = hm[gn][0], bhm[gn][0]
        if adv == badv + B.SPACED_TRACK:
            dx = half
        elif adv == badv:
            dx = 0
        else:
            raise SystemExit("%s: Spaced advance %d is neither base %d nor base + track" % (gn, adv, badv))
        g = copy.deepcopy(bg)
        g.coordinates = GlyphCoordinates([(x + dx, y) for x, y in bg.coordinates])
        glyf[gn] = g
        g.recalcBounds(glyf)
        gvar.variations[gn] = copy.deepcopy(bgvar.variations.get(gn, []))
        hm[gn] = (adv, g.xMin)
        n += 1
    return n


def finish_vf(path, family, ps, marks=None, outlines_from=None):
    """Tables fontmake does not write the way the static fonts had them, and
    what Google Fonts asks of an unhinted variable font.
    outlines_from (Spaced families): the finished base variable font, whose
    outlines are copied (see copy_shifted)."""
    from fontTools.ttLib import TTFont, newTable
    from fontTools.ttLib.tables import ttProgram
    from fontTools.varLib import instancer
    f = TTFont(path)
    name = f["name"]
    name.removeNames(platformID=1)
    name.setName("%s;%s-Regular" % (B.VERSION, ps), 3, 3, 1, 0x409)
    name.setName(ps, 25, 3, 1, 0x409)            # variations PostScript name prefix
    # Overlapping contours: set OVERLAP_SIMPLE on the first point, as Google
    # Fonts asks. A glyph counts if its contours overlap at either end of
    # the axis.
    if outlines_from is not None:
        copy_shifted(f, TTFont(outlines_from))
    else:
        bold = instancer.instantiateVariableFont(TTFont(path), {"wght": 700})
        smooth_vf(f, bold, marks)
    bold = instancer.instantiateVariableFont(f, {"wght": 700}, inplace=False)
    gs0, gs1 = f.getGlyphSet(), bold.getGlyphSet()
    glyf = f["glyf"]
    n_over = 0
    for gn in f.getGlyphOrder():
        g = glyf[gn]
        if g.numberOfContours > 0 and (_overlapping(gs0, gn) or _overlapping(gs1, gn)):
            g.flags[0] |= 0x40
            n_over += 1
    meta = newTable("meta")
    meta.data = {"dlng": "Latn", "slng": "Latn"}
    f["meta"] = meta
    gasp = newTable("gasp")
    gasp.version = 1
    gasp.gaspRange = {0xFFFF: 0x000F}
    f["gasp"] = gasp
    # Unhinted: smart dropout control in prep, as gftools fix-unhinted does.
    prep = newTable("prep")
    prep.program = ttProgram.Program()
    prep.program.fromAssembly(["PUSHW[]", "511", "SCANCTRL[]", "PUSHB[]", "4", "SCANTYPE[]"])
    f["prep"] = prep
    f["head"].fontRevision = float(B.VERSION)
    os2 = f["OS/2"]
    os2.recalcUnicodeRanges(f)
    os2.recalcCodePageRanges(f)
    f.save(path)
    return n_over


def drop_empty_contours(f, names):
    """Remove contours with no area (under one square unit) that the overlap
    removal can leave where two edges of a glyph coincide."""
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    glyf = f["glyf"]
    for gn in names:
        g = glyf[gn]
        if g.numberOfContours <= 0:
            continue
        co, fl, ends = list(g.coordinates), list(g.flags), list(g.endPtsOfContours)
        keep_co, keep_fl, keep_ends, start = [], [], [], 0
        for end in ends:
            pts = co[start:end + 1]
            area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) / 2
            if abs(area) >= 1.0:
                keep_co += pts
                keep_fl += fl[start:end + 1]
                keep_ends.append(len(keep_co) - 1)
            start = end + 1
        if len(keep_ends) != len(ends):
            g.coordinates = GlyphCoordinates(keep_co)
            g.flags = bytearray(keep_fl)
            g.endPtsOfContours = keep_ends
            g.numberOfContours = len(keep_ends)
            g.recalcBounds(glyf)


def imply_midpoints(f, names):
    """The overlap removal writes every on-curve point out, also the points
    that were implied half way between two off-curve points, and rounds them
    to whole units. A midpoint that lay on a half unit is then half a unit
    off its curve: a small break in the middle of a curve that the overlap
    removal did not cut. Such a point (an on-curve point that is the rounded
    midpoint of its two off-curve neighbours) is implied again, so the curve
    is the curve the variable font has, and a round that two letters share
    stays the same in both."""
    from array import array
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    glyf = f["glyf"]
    for gn in names:
        g = glyf[gn]
        if g.numberOfContours <= 0:
            continue
        co, fl, ends = list(g.coordinates), list(g.flags), list(g.endPtsOfContours)
        out_c, out_f, out_e, start, changed = [], [], [], 0, False
        for end in ends:
            n = end - start + 1
            for i in range(start, end + 1):
                a, b = start + (i - start - 1) % n, start + (i - start + 1) % n
                if (n > 3 and fl[i] & 1 and not fl[a] & 1 and not fl[b] & 1
                        and abs(co[a][0] + co[b][0] - 2 * co[i][0]) <= 1
                        and abs(co[a][1] + co[b][1] - 2 * co[i][1]) <= 1):
                    changed = True
                    continue
                out_c.append(co[i])
                out_f.append(fl[i])
            out_e.append(len(out_c) - 1)
            start = end + 1
        if changed:
            g.coordinates = GlyphCoordinates(out_c)
            g.flags = array("B", out_f)
            g.endPtsOfContours = out_e
            g.recalcBounds(glyf)


def make_static(vf_path, wght, family, style, ttf_out, outlines_from=None):
    """Static instance at wght from the variable font: overlaps removed,
    the same name, OS/2, and hinting rules as the static build.
    outlines_from (Spaced families): the unhinted base static font. Its
    outlines are used, moved right by SPACED_TRACK / 2 on every spacing glyph,
    so a Spaced static has exactly the base static's outlines; the advances,
    kerning, and names come from the Spaced variable font. Returns (hinted,
    unhinted TTFont)."""
    import copy
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    from fontTools.ttLib.removeOverlaps import removeOverlaps
    f = instancer.instantiateVariableFont(TTFont(vf_path), {"wght": wght})
    # Overlaps are removed only in the glyphs whose contours overlap (the
    # OVERLAP_SIMPLE flag that finish_vf set). The union redraws every curve
    # it touches, so the other glyphs keep the outline as interpolated.
    glyf = f["glyf"]
    over = [gn for gn in f.getGlyphOrder()
            if glyf[gn].numberOfContours > 0 and glyf[gn].flags[0] & 0x40]
    removeOverlaps(f, over)
    drop_empty_contours(f, over)
    imply_midpoints(f, over)
    for t in ("STAT", "prep"):
        if t in f:
            del f[t]
    glyf = f["glyf"]
    if outlines_from is not None:
        bg, bh = outlines_from["glyf"], outlines_from["hmtx"].metrics
        half = B.SPACED_TRACK // 2
        for gn in f.getGlyphOrder():
            g = copy.deepcopy(bg[gn])
            adv = f["hmtx"].metrics[gn][0]
            if g.numberOfContours > 0 and adv and adv == bh[gn][0] + B.SPACED_TRACK:
                g.coordinates.translate((half, 0))
            elif g.numberOfContours > 0 and adv and adv != bh[gn][0]:
                raise SystemExit("%s %s: Spaced advance %d is not base %d + track" % (family, gn, adv, bh[gn][0]))
            glyf[gn] = g
            g.recalcBounds(glyf)
    else:
        for gn in f.getGlyphOrder():
            g = glyf[gn]
            if g.numberOfContours > 0:
                g.flags[0] &= ~0x40
                if gn in over:
                    snap_baseline(g)
                # Rounding to whole units after the quadratic conversion
                # leaves small tangent breaks at joins with short handles (up
                # to about 17 degrees on the marks). Designed soft corners here
                # turn 25 degrees or more. Points nearer than STATIC_MERGE
                # units (left by the overlap removal) are merged.
                B.drop_short(B.smooth_joins(g, max_turn=STATIC_SMOOTH_TURN, reach=3, ok=STATIC_SMOOTH_OK),
                             tol=STATIC_MERGE, merge=True)
                if gn in over:
                    snap_baseline(g)
                g.recalcBounds(glyf)
    hm = f["hmtx"].metrics
    for gn in f.getGlyphOrder():
        g = glyf[gn]
        hm[gn] = (hm[gn][0], g.xMin if g.numberOfContours else 0)
    ps = family.replace(" ", "")
    name = f["name"]
    for nid in (16, 17, 25):
        name.removeNames(nameID=nid)
    # The axis and instance names go with fvar and STAT. Names that another
    # table still uses (the ss01 feature name "Book-style a") stay.
    name.removeUnusedNames(f)
    # The names that stay (the ss01 feature name) take the first free IDs from
    # 256, so a Spaced static has the same name IDs as its base static.
    renumber = {}
    for nid in sorted({r.nameID for r in name.names if r.nameID > 255}):
        renumber[nid] = 256 + len(renumber)
    if any(k != v for k, v in renumber.items()):
        for r in name.names:
            r.nameID = renumber.get(r.nameID, r.nameID)
        if "GSUB" in f:
            for fr in f["GSUB"].table.FeatureList.FeatureRecord:
                fp = fr.Feature.FeatureParams
                if fp is not None and getattr(fp, "UINameID", None) in renumber:
                    fp.UINameID = renumber[fp.UINameID]
    for nid, val in ((1, family), (2, style), (3, "%s;%s-%s" % (B.VERSION, ps, style)),
                     (4, "%s %s" % (family, style)), (6, "%s-%s" % (ps, style))):
        name.setName(val, nid, 3, 1, 0x409)
    bold = style == "Bold"
    os2 = f["OS/2"]
    os2.usWeightClass = wght
    os2.fsSelection = (0x20 if bold else 0x40) | 0x80
    f["head"].macStyle = 1 if bold else 0
    f["head"].flags |= 1 << 3          # hinted with ttfautohint: integer ppem
    os2.recalcAvgCharWidth(f)
    os.makedirs(os.path.dirname(ttf_out), exist_ok=True)
    f.save(ttf_out)
    unhinted = TTFont(ttf_out)
    unhinted.ensureDecompiled()
    return B.autohint(ttf_out), unhinted


SNAP_LINE = 20      # snap_baseline: least length of a line that is snapped level


def snap_baseline(g):
    """Overlap removal can leave a point one or two units off the baseline
    where a mark (the ogonek) crosses a foot serif. A straight line of at
    least SNAP_LINE units from a point on the baseline to a point within two
    units of it becomes level: the second point moves to y = 0."""
    from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
    co, fl, start = list(g.coordinates), g.flags, 0
    for end in g.endPtsOfContours:
        n = end - start + 1
        for i in range(start, end + 1):
            j = start + (i - start + 1) % n
            for a, b in ((i, j), (j, i)):
                if fl[a] & 1 and fl[b] & 1 and co[a][1] == 0 and 0 < abs(co[b][1]) <= 2 \
                        and abs(co[b][0] - co[a][0]) >= SNAP_LINE:
                    co[b] = (co[b][0], 0)
        start = end + 1
    g.coordinates = GlyphCoordinates(co)


def woff2(ttf, out):
    from fontTools.ttLib import TTFont
    f = TTFont(ttf)
    f.flavor = "woff2"
    f.save(out)


VARIABLE_DIR = os.path.join(ROOT, "fonts", "variable")
STATIC_SMOOTH_TURN = 18.0   # static files: joins that turn less than this are smoothed
STATIC_SMOOTH_OK = 1.5      # static files: a join that turns this much or less is left as it is
STATIC_MERGE = 4.0          # static files: points nearer than this are merged (drop_short)


def build_all(sets=tuple(B.SETS), log=print):
    """Masters, variable fonts, and static instances for the given sets.
    Returns a report dict."""
    import shutil
    report = {}
    tmp = os.path.join(ROOT, "build", "variable")
    for set_name in sets:
        res, rep = build_family_sources(set_name, log)
        report[set_name] = rep
        base_static = {}
        base_vf = None
        for dsp, family, ps in res:      # the base family comes first, then Spaced
            ttf = compile_vf(dsp, ps, tmp)
            spaced = "Spaced" in family
            n_over = finish_vf(ttf, family, ps, MARK_CONTOURS.get(set_name),
                               outlines_from=base_vf if spaced else None)
            if not spaced:
                base_vf = ttf
            os.makedirs(VARIABLE_DIR, exist_ok=True)
            dst = os.path.join(VARIABLE_DIR, os.path.basename(ttf))
            shutil.copy(ttf, dst)
            woff2(dst, dst[:-4] + ".woff2")
            shutil.copy(dst[:-4] + ".woff2", os.path.join(ROOT, "fonts", "webfonts", os.path.basename(dst[:-4]) + ".woff2"))
            report[ps] = dict(overlap_glyphs=n_over, ttf_bytes=os.path.getsize(dst),
                              woff2_bytes=os.path.getsize(dst[:-4] + ".woff2"))
            for w, style in ((400, "Regular"), (700, "Bold")):
                st = os.path.join(ROOT, "fonts", "ttf", "%s-%s.ttf" % (ps, style))
                hinted, unhinted = make_static(dst, w, family, style, st,
                                               outlines_from=base_static.get(w) if "Spaced" in family else None)
                if "Spaced" not in family:
                    base_static[w] = unhinted
                woff2(st, os.path.join(ROOT, "fonts", "webfonts", "%s-%s.woff2" % (ps, style)))
                report["%s-%s" % (ps, style)] = dict(hinted=hinted)
            log("%s: variable font %d bytes (woff2 %d), %d glyphs with overlapping contours; statics written"
                % (family, report[ps]["ttf_bytes"], report[ps]["woff2_bytes"], n_over))
    return report


if __name__ == "__main__" and sys.argv[1:2] == ["all"]:
    print(build_all(sys.argv[2:] or tuple(B.SETS)))
    sys.exit(0)

if __name__ == "__main__" and sys.argv[1:2] == ["sources"]:
    for s_ in sys.argv[2:] or list(B.SETS):
        res, rep = build_family_sources(s_)
        print(rep)
        for dsp, fam, ps in res:
            print(compile_vf(dsp, ps, os.path.join(ROOT, "build", "variable")))
    sys.exit(0)


if __name__ == "__main__":
    import time
    for s in sys.argv[1:] or list(B.SETS):
        t0 = time.time()
        m0, m1 = build_master(s, 0.0), build_master(s, 1.0)
        a, b, fails = compat_report(m0, m1)
        print(s, "glyphs", len(m0["order"]), "same structure", a, "after harmonize", b,
              "failures", len(fails), "%.0fs" % (time.time() - t0))
        for n, why in fails:
            print("   ", n, why)
