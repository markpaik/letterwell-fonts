"""Check the fixed rules in every built font. Exits with status 1 if any check fails.

Usage:
  python tools/check_rules.py [FONT_DIR]      (default: fonts/ttf)

Rules checked in each font:
  * I has crossbars at the top and the bottom.
  * l has a top serif and a full foot serif.
  * 1 has a flag and a full base.
  * q has a tail that reaches right of its stem.
  * b d p q are not mirror or turned copies of each other.
  * No Private Use Area code points.
  * U+0061 maps to the glyph "a", and ss01 changes only forms of a.
  * The ten figures share one advance, and + - = x / < > share one advance.
  * Even fonts: one advance for every spacing glyph, and ink at least 20 units
    from each edge.
  * Every code point of GF Latin Core (tools/data/gf_latin_core.txt) is mapped.
"""
import glob
import os
import sys
import unicodedata

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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


def ss01_targets(tt):
    gsub = tt["GSUB"].table
    subs, other = {}, []
    for fr in gsub.FeatureList.FeatureRecord:
        if fr.FeatureTag != "ss01":
            continue
        for li in fr.Feature.LookupListIndex:
            lk = gsub.LookupList.Lookup[li]
            for st in lk.SubTable:
                if lk.LookupType == 7:
                    st = st.ExtSubTable
                if hasattr(st, "mapping"):
                    subs.update(st.mapping)
                else:
                    other.append(lk.LookupType)
    return subs, other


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
        rev = {}
        for c, gn in cmap.items():
            rev.setdefault(gn, c)
        subs, other = ss01_targets(tt)
        bad = [gn for gn in subs if (rev.get(gn) is None and not gn.startswith("a"))
               or (rev.get(gn) is not None and unicodedata.normalize("NFD", chr(rev[gn]))[0] != "a")]
        check("ss01 changes only forms of a", subs and not bad and not other,
              "%d substitutions, other: %s %s" % (len(subs), bad, other))
        hm = tt["hmtx"].metrics
        figs = {hm[gn][0] for gn in FIG}
        ops = {hm[gn][0] for gn in OPS}
        check("one tabular figure advance", len(figs) == 1, str(sorted(figs)))
        check("one operator advance", len(ops) == 1, str(sorted(ops)))
        if "Even" in name:
            gl = tt["glyf"]
            advs = {hm[gn][0] for gn in tt.getGlyphOrder() if hm[gn][0]}
            close = []
            for gn in tt.getGlyphOrder():
                G = gl[gn]
                if not G.numberOfContours or hm[gn][0] == 0:
                    continue
                G.recalcBounds(gl)
                if G.xMin < 20 or hm[gn][0] - G.xMax < 20:
                    close.append(gn)
            check("Even: one advance", len(advs) == 1, str(sorted(advs)))
            check("Even: ink at least 20 units from each edge", not close, str(close[:10]))
        missing = ["%04X" % c for c in core if c not in cmap]
        check("GF Latin Core coverage", not missing, "missing %s" % missing[:20])
    print("TOTAL FAILS", fails)
    return fails


if __name__ == "__main__":
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "fonts", "ttf")
    sys.exit(1 if main(d) else 0)
