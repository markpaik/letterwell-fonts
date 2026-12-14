"""Check the fixed rules in every built font. Exits with status 1 if any check fails.

Usage:
  python tools/check_rules.py [FONT_DIR]      (default: fonts/ttf)

Rules checked in each font, whatever its family:
  * I has crossbars at the top and the bottom.
  * l has a top serif and a full foot serif.
  * 1 has a flag and a full base.
  * q has a tail that reaches right of its stem.
  * b d p q are not mirror or turned copies of each other.
  * No Private Use Area code points.
  * U+0061 maps to the glyph "a" and U+0067 to the glyph "g".
  * The ten figures share one advance, and + - = x / < > share one advance.
  * Every code point of GF Latin Core (tools/data/gf_latin_core.txt) is mapped.

Rules checked by family (EXPECT, read from the file name):
  * The default a and the default g have the form of the family: single-story
    in Infant and Primary, a two-story a in Primary Book, a two-story a and g
    in Reader. The a in ae has the form of the default a.
  * The font has exactly the stylistic sets of its family, each one swaps
    only forms of its own letters, and the swapped letters have the form the
    set promises: ss01 gives the two-story a (Infant, Primary), ss02 the
    two-story g (Primary Book), ss03 the single-story a (Primary Book) or the
    single-story a and g (Reader). Primary Book and Reader have no ss01.
  * GSUB holds ccmp and those stylistic sets and nothing else, and no glyph
    that a stylistic set swaps in has a code point.
  * The two-story g, where a family has one: the lower loop is closed, both
    counters are at least G_COUNTER units wide and tall, the link is as
    thick as a stem, and the ear is as thick as the bar of t.
  * No font of a removed family (Even) is in the folder.
"""
import glob
import os
import sys
import unicodedata

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# What each family must have. a, g: the form of the default letter (1:
# single-story, 2: two-story). sets: the stylistic sets, and for each one the
# letters it swaps with the form it gives them. The key is the family part of
# the file name. The Spaced families follow their base family.
EXPECT = {
    "Infant": dict(a=1, g=1, sets={"ss01": {"a": 2}}),
    "Primary": dict(a=1, g=1, sets={"ss01": {"a": 2}}),
    "PrimaryBook": dict(a=2, g=1, sets={"ss02": {"g": 2}, "ss03": {"a": 1, "ae": 1}}),
    "Reader": dict(a=2, g=2, sets={"ss03": {"a": 1, "g": 1, "ae": 1}}),
}
REMOVED = ("Even",)      # families that no longer exist
FORM = {1: "single-story", 2: "two-story"}
G_COUNTER = 100          # two-story g: least width and height of each counter, font units
G_FULL = 0.9             # two-story g: least thickness of the link (in stems) and of the ear (in bars of t)
FIG = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
OPS = ["plus", "minus", "equal", "multiply", "divide", "less", "greater"]
OX, BY = 400, 1100
fails = 0


def check(name, ok, detail=""):
    global fails
    if not ok:
        fails += 1
    print("  %s  %s  %s" % ("PASS" if ok else "FAIL", name, detail))


def bitmap(f, ch):
    im = Image.new("L", (1800, 1500), 0)
    ImageDraw.Draw(im).text((OX, BY), ch, font=f, fill=255, anchor="ls")
    return im


def span(im, u):
    """Ink extent, in font units from the origin, on the row at height u."""
    y = BY - u
    px = im.load()
    xs = [x for x in range(im.width) if px[x, y] > 127]
    return (xs[0] - OX, xs[-1] + 1 - OX) if xs else None


def iou(a, b):
    a, b = a.crop(a.getbbox()), b.crop(b.getbbox())
    w, h = max(a.width, b.width), max(a.height, b.height)
    A, B = Image.new("L", (w, h), 0), Image.new("L", (w, h), 0)
    A.paste(a, (0, 0))
    B.paste(b, (0, 0))
    inter = ImageChops.multiply(A, B).point(lambda v: 255 if v > 127 else 0).histogram()[255]
    union = ImageChops.lighter(A, B).point(lambda v: 255 if v > 127 else 0).histogram()[255]
    return inter / union


def points(tt, gn, fx=1, fy=1):
    """The outline points of a glyph, moved so the bounding box starts at 0,
    after an optional mirror (fx = -1) or flip (fy = -1)."""
    gl = tt["glyf"]
    co = gl[gn].getCoordinates(gl)[0]
    pts = [(x * fx, y * fy) for x, y in co]
    x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
    return sorted((x - x0, y - y0) for x, y in pts)


def wider(top, mid, bot):
    """top and bot each reach more than 20 units past mid on both sides."""
    return (top and bot and mid and top[0] < mid[0] - 20 and top[1] > mid[1] + 20
            and bot[0] < mid[0] - 20 and bot[1] > mid[1] + 20)


def expected(file_name):
    """The EXPECT entry of a font file: the longest family name that fits."""
    stem = file_name[len("Letterwell"):] if file_name.startswith("Letterwell") else ""
    hits = [k for k in EXPECT if stem.startswith(k)]
    return (max(hits, key=len), EXPECT[max(hits, key=len)]) if hits else (None, None)


def feature_subs(tt):
    """{feature tag: {glyph: glyph}} for the single substitutions of GSUB, and
    the list of (tag, lookup type) of every other lookup."""
    gsub = tt["GSUB"].table
    subs, other = {}, []
    for fr in gsub.FeatureList.FeatureRecord:
        m = subs.setdefault(fr.FeatureTag, {})
        for li in fr.Feature.LookupListIndex:
            lk = gsub.LookupList.Lookup[li]
            for st in lk.SubTable:
                if lk.LookupType == 7:
                    st = st.ExtSubTable
                if hasattr(st, "mapping"):
                    m.update(st.mapping)
                else:
                    other.append((fr.FeatureTag, lk.LookupType))
    return subs, other


def outline(tt, gn):
    """The outline of a glyph as closed polylines, overlaps merged."""
    import pathops
    gs = tt.getGlyphSet()
    p = pathops.Path()
    gs[gn].draw(p.getPen(glyphSet=gs))
    p.simplify(fix_winding=True, keep_starting_points=False)
    out, cur = [], None
    for verb, pts in p.segments:
        if verb == "moveTo":
            cur = [pts[0]]
            out.append(cur)
        elif verb == "lineTo":
            cur.append(pts[0])
        elif verb == "qCurveTo":
            offs, end = list(pts[:-1]), pts[-1]
            if end is None:      # a closed contour with no on-curve point
                end = ((offs[-1][0] + offs[0][0]) / 2, (offs[-1][1] + offs[0][1]) / 2)
                cur = [end]
                out.append(cur)
            for i, o in enumerate(offs):
                nxt = end if i == len(offs) - 1 else ((o[0] + offs[i + 1][0]) / 2, (o[1] + offs[i + 1][1]) / 2)
                a = cur[-1]
                cur += [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * o[0] + t * t * nxt[0],
                         (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * o[1] + t * t * nxt[1]) for t in (k / 12 for k in range(1, 13))]
        elif verb == "curveTo":
            a, (b, c, e) = cur[-1], pts
            cur += [((1 - t) ** 3 * a[0] + 3 * (1 - t) ** 2 * t * b[0] + 3 * (1 - t) * t * t * c[0] + t ** 3 * e[0],
                     (1 - t) ** 3 * a[1] + 3 * (1 - t) ** 2 * t * b[1] + 3 * (1 - t) * t * t * c[1] + t ** 3 * e[1])
                    for t in (k / 12 for k in range(1, 13))]
    return [c for c in out if len(c) > 2]


def _area(c):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1])) / 2


def counters(polys):
    """The counters of an outline (the contours that run against the largest
    one), as (width, height, x0, y0, x1, y1), largest area first."""
    if not polys:
        return []
    way = _area(max(polys, key=lambda c: abs(_area(c)))) > 0
    out = []
    for c in sorted(polys, key=lambda c: -abs(_area(c))):
        if (_area(c) > 0) != way and abs(_area(c)) >= 2000:
            xs, ys = [p[0] for p in c], [p[1] for p in c]
            out.append((max(xs) - min(xs), max(ys) - min(ys), min(xs), min(ys), max(xs), max(ys)))
    return out


def runs(polys, y=None, x=None):
    """The ink runs on the row at height y (or the column at x): [(from, to)]."""
    k = 1 if x is None else 0
    v = (y if x is None else x) + 0.25
    hits = []
    for c in polys:
        for a, b in zip(c, c[1:] + c[:1]):
            if (a[k] > v) != (b[k] > v):
                hits.append(a[1 - k] + (v - a[k]) * (b[1 - k] - a[1 - k]) / (b[k] - a[k]))
    hits.sort()
    return list(zip(hits[0::2], hits[1::2]))


def form_of(tt, gn, letter):
    """1 (single-story) or 2 (two-story) for a glyph that draws a, g, or ae.
    The bowl of a single-story a is as tall as the x-height, and the bowl of
    the two-story a is a little over half of it: a counter taller than 0.6
    of the x-height is the single-story bowl. A two-story g has two counters
    (the bowl and the closed loop), a single-story g has one."""
    cs = counters(outline(tt, gn))
    if letter == "g":
        return 2 if len(cs) >= 2 else 1
    xh = tt["OS/2"].sxHeight
    return 1 if any(h > 0.6 * xh for _, h, *_ in cs) else 2


def base_letter(tt, gn, rev):
    """The letter a glyph is a form of: "a" for aacute and a.ss01, "ae" for ae."""
    cp = rev.get(gn)
    if cp is None:
        return None
    if cp == 0xE6:
        return "ae"
    return unicodedata.normalize("NFD", chr(cp))[0]


def check_two_story_g(tt, gn, cmap):
    """The two-story g: a closed loop, open counters, a full-weight link and ear."""
    ps = outline(tt, gn)
    cs = counters(ps)
    check("two-story g (%s): bowl and closed loop" % gn, len(cs) == 2, "%d counters" % len(cs))
    if len(cs) != 2:
        return
    small = min(min(w, h) for w, h, *_ in cs)
    check("two-story g (%s): open counters" % gn, small >= G_COUNTER,
          "smallest counter side %.0f units (least %d)" % (small, G_COUNTER))
    up, lo = sorted(cs, key=lambda c: -c[3])
    # The link: the one ink run on the row half way between the two counters.
    stem = runs(outline(tt, cmap[ord("l")]), y=350)
    stem = stem[0][1] - stem[0][0]
    link = runs(ps, y=(up[3] + lo[5]) / 2)
    lw = min(b - a for a, b in link) if link else 0
    check("two-story g (%s): full-weight link" % gn, len(link) == 1 and lw >= G_FULL * stem,
          "link %.0f units, stem %.0f" % (lw, stem))
    # The ear: the ink run in the column 10 units inside the right edge, at
    # the x-height. The bar of t, measured the same way at its left end.
    tps = outline(tt, cmap[ord("t")])
    bar = [b - a for a, b in runs(tps, x=min(p[0] for c in tps for p in c) + 10)
           if b > tt["OS/2"].sxHeight - 20][0]
    xr = max(p[0] for c in ps for p in c)
    ear = [b - a for a, b in runs(ps, x=xr - 10) if b > tt["OS/2"].sxHeight - 20]
    check("two-story g (%s): full-weight ear" % gn, len(ear) == 1 and ear[0] >= G_FULL * bar,
          "ear %s units, bar of t %.0f" % (["%.0f" % e for e in ear], bar))


def main(font_dir):
    core = [int(x, 16) for x in open(os.path.join(ROOT, "tools", "data", "gf_latin_core.txt"))
            if x.strip() and not x.startswith("#")]
    paths = sorted(glob.glob(os.path.join(font_dir, "*.ttf")))
    if not paths:
        raise SystemExit("no fonts in " + font_dir)
    for p in paths:
        name = os.path.basename(p)
        print("==", name)
        tt = TTFont(p)
        f = ImageFont.truetype(p, 1000)
        I = bitmap(f, "I")
        check("I crossbars", wider(span(I, 690), span(I, 350), span(I, 10)))
        l = bitmap(f, "l")
        t, m, b = span(l, 745), span(l, 350), span(l, 10)
        check("l top serif and full foot", t and m and b and t[0] < m[0] - 20 and b[0] < m[0] - 20 and b[1] > m[1] + 20,
              "top %s stem %s foot %s" % (t, m, b))
        one = bitmap(f, "1")
        t, m, b = span(one, 600), span(one, 300), span(one, 10)
        check("1 flag and full base", t and m and b and t[0] < m[0] - 20 and b[0] < m[0] - 20 and b[1] > m[1] + 20,
              "flag %s stem %s base %s" % (t, m, b))
        q = bitmap(f, "q")
        stem, tail = span(q, 100), span(q, -200)
        check("q tail", stem and tail and tail[1] > stem[1] + 20, "stem %s tail %s" % (stem, tail))
        g = {c: bitmap(f, c) for c in "bdpq"}
        pairs = {"d=mirror(b)": iou(g["d"], ImageOps.mirror(g["b"])), "q=mirror(p)": iou(g["q"], ImageOps.mirror(g["p"])),
                 "p=flip(b)": iou(g["p"], ImageOps.flip(g["b"])), "q=flip(d)": iou(g["q"], ImageOps.flip(g["d"])),
                 "p=turn(d)": iou(g["p"], g["d"].rotate(180)), "q=turn(b)": iou(g["q"], g["b"].rotate(180))}
        # A mirror copy has exactly the outline points of the mirrored letter.
        nm = {c: tt.getBestCmap()[ord(c)] for c in "bdpq"}
        copies = [k for k, (x, fx, fy, y) in {
            "d=mirror(b)": ("d", -1, 1, "b"), "q=mirror(p)": ("q", -1, 1, "p"),
            "p=flip(b)": ("p", 1, -1, "b"), "q=flip(d)": ("q", 1, -1, "d"),
            "p=turn(d)": ("p", -1, -1, "d"), "q=turn(b)": ("q", -1, -1, "b")}.items()
            if points(tt, nm[x]) == points(tt, nm[y], fx, fy)]
        check("b d p q are not mirror copies", not copies,
              "copies %s; ink overlap " % copies + " ".join("%s %.2f" % kv for kv in pairs.items()))
        cmap = tt.getBestCmap()
        pua = [hex(c) for c in cmap if 0xE000 <= c <= 0xF8FF or c >= 0xF0000]
        check("no Private Use Area", not pua, str(pua))
        check("U+0061 is the glyph a", cmap.get(0x61) == "a", str(cmap.get(0x61)))
        check("U+0067 is the glyph g", cmap.get(0x67) == "g", str(cmap.get(0x67)))
        rev = {}
        for c, gn in cmap.items():
            rev.setdefault(gn, c)
        fam, exp = expected(name)
        check("family is known", exp is not None and not any(r in name for r in REMOVED), str(fam))
        if exp is None:
            continue
        # The default forms.
        for letter in ("a", "g"):
            got = form_of(tt, cmap[ord(letter)], letter)
            check("default %s is %s" % (letter, FORM[exp[letter]]), got == exp[letter], "found %s" % FORM[got])
        got = form_of(tt, cmap[0xE6], "ae")
        check("the a in ae is %s" % FORM[exp["a"]], got == exp["a"], "found %s" % FORM[got])
        # The stylistic sets.
        subs, other = feature_subs(tt)
        tags = sorted(t for t in subs if t != "ccmp")
        check("GSUB has ccmp and the stylistic sets %s only" % sorted(exp["sets"]),
              tags == sorted(exp["sets"]) and not [o for o in other if o[0] != "ccmp"],
              "found %s, other lookups %s" % (tags, [o for o in other if o[0] != "ccmp"]))
        for tag, letters in sorted(exp["sets"].items()):
            m = subs.get(tag, {})
            by_letter, bad = {}, []
            for src, dst in m.items():
                letter = base_letter(tt, src, rev)
                if letter not in letters or rev.get(dst) is not None or not dst.endswith("." + tag):
                    bad.append((src, dst))
                    continue
                by_letter.setdefault(letter, []).append(dst)
            wrong = [dst for letter, dsts in by_letter.items() for dst in dsts
                     if form_of(tt, dst, letter) != letters[letter]]
            want = " and the ".join("%s %s" % (FORM[f], ", ".join(sorted(k for k, v in letters.items() if v == f)))
                                    for f in sorted(set(letters.values())))
            check("%s gives the %s and changes nothing else" % (tag, want),
                  sorted(by_letter) == sorted(letters) and not bad and not wrong,
                  "%d substitutions, letters %s, not allowed %s, wrong form %s"
                  % (len(m), sorted(by_letter), bad[:5], wrong[:5]))
        # The two-story g, as the default g or behind ss02.
        g2 = [gn for gn in ([cmap[0x67]] if exp["g"] == 2 else [])
              + [dst for src, dst in subs.get("ss02", {}).items() if src == "g"]]
        for gn in g2:
            check_two_story_g(tt, gn, cmap)
        hm = tt["hmtx"].metrics
        figs = {hm[gn][0] for gn in FIG}
        ops = {hm[gn][0] for gn in OPS}
        check("one tabular figure advance", len(figs) == 1, str(sorted(figs)))
        check("one operator advance", len(ops) == 1, str(sorted(ops)))
        missing = ["%04X" % c for c in core if c not in cmap]
        check("GF Latin Core coverage", not missing, "missing %s" % missing[:20])
    print("TOTAL FAILS", fails)
    return fails


if __name__ == "__main__":
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "fonts", "ttf")
    sys.exit(1 if main(d) else 0)
