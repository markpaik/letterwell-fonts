"""Draw the README and documentation images from the built fonts.

Usage:
  python tools/readme_images.py [--compare-font PATH]

Writes documentation/images/*.png, documentation/specimen.png, and the images
the article uses into documentation/article/. The article goes to Google
Fonts with Letterwell Infant and Letterwell Primary, so its specimen shows
those two families and their Spaced families only.

The "letters children confuse" images set each group in Letterwell Infant and
in a common free sans for contrast. The sans is DejaVu Sans (Bitstream Vera
license), found at --compare-font or in the usual install folders. If no copy
is found, the images show Letterwell alone.

Colors: ink #282955, labels #505074, guide lines #D0D0DA, accent #1851A4,
background white.
"""
import argparse
import glob
import os
import shutil

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TTF = os.path.join(ROOT, "fonts", "ttf")
OUT = os.path.join(ROOT, "documentation", "images")
INK, LABEL, GUIDE, ACCENT, BG = "#282955", "#505074", "#D0D0DA", "#1851A4", "#FFFFFF"
COMPARE_NAME = "DejaVu Sans"
COMPARE_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/Library/Fonts/DejaVuSans.ttf",
    os.path.expanduser("~/Library/Fonts/DejaVuSans.ttf"),
    "/Applications/LibreOffice.app/Contents/Resources/fonts/truetype/DejaVuSans.ttf",
]
SCALE = 2   # draw at twice the size the README shows, for sharp screens


def font(name, size):
    return ImageFont.truetype(os.path.join(TTF, name + ".ttf"), size * SCALE)


def find_compare(path):
    if path:
        return path
    for p in COMPARE_PATHS:
        if os.path.exists(p):
            return p
    hits = glob.glob("/usr/share/fonts/**/DejaVuSans.ttf", recursive=True)
    return hits[0] if hits else None


def xh_of(path, size):
    """x-height in pixels of the font file at path, drawn at size (points)."""
    from fontTools.ttLib import TTFont
    f = TTFont(path)
    xh = getattr(f["OS/2"], "sxHeight", 0)
    if not xh:   # older fonts: measure the x
        gs = f.getGlyphSet()
        from fontTools.pens.boundsPen import BoundsPen
        bp = BoundsPen(gs)
        gs[f.getBestCmap()[ord("x")]].draw(bp)
        xh = bp.bounds[3]
    return round(xh / f["head"].unitsPerEm * size * SCALE)


def guides(d, x0, x1, base, xh_px):
    """Baseline and x-height lines, as on handwriting paper."""
    d.line([(x0, base), (x1, base)], fill=GUIDE, width=SCALE)
    d.line([(x0, base - xh_px), (x1, base - xh_px)], fill=GUIDE, width=SCALE)


def row(d, x, base, text, f, fill=INK, features=None):
    d.text((x, base), text, font=f, fill=fill, anchor="ls", features=features)


def save(im, name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    im.save(path, optimize=True)
    print(path)
    return path


README_FAMILIES = [
    ("LetterwellInfant-Regular", "Letterwell Infant", "PreK and kindergarten"),
    ("LetterwellPrimary-Regular", "Letterwell Primary", "Grades 1 and 2: exit strokes"),
    ("LetterwellPrimaryBook-Regular", "Letterwell Primary Book", "Grades 1 and 2: the two-story a (preview)"),
    ("LetterwellReader-Regular", "Letterwell Reader", "Grades 3 to 5: the two-story a and g (preview)")]
ARTICLE_FAMILIES = [
    ("LetterwellInfant-Regular", "Letterwell Infant", "PreK and kindergarten"),
    ("LetterwellPrimary-Regular", "Letterwell Primary", "Grades 1 and 2"),
    ("LetterwellInfantSpaced-Regular", "Letterwell Infant Spaced", "More room between letters"),
    ("LetterwellPrimarySpaced-Regular", "Letterwell Primary Spaced", "More room between letters")]


def specimen(fams):
    """Four families, each with its name and a classroom sentence. Returns
    the image."""
    W = 1600
    sample = "Sam has a big red map. I l 1  b d p q  6 + 3 = 9"
    # One size for every row and for both specimens: the widest row (Spaced)
    # fits the page.
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    widest = max(probe.textlength(sample, font=font(fn, 46)) / SCALE for fn, *_ in [
        ("LetterwellPrimarySpaced-Regular",), ("LetterwellInfantSpaced-Regular",)])
    size = int(46 * min(1.0, (W - 80) / widest))
    head = 130
    rh = 132
    H = head + rh * len(fams) + 30
    im = Image.new("RGB", (W * SCALE, H * SCALE), BG)
    d = ImageDraw.Draw(im)
    s = SCALE
    row(d, 40 * s, 78 * s, "Letterwell", font("LetterwellPrimary-Bold", 60))
    row(d, 370 * s, 78 * s, "an open-source typeface for early readers", font("LetterwellInfant-Regular", 28), LABEL)
    lab = font("LetterwellInfant-Regular", 19)
    for i, (fn, title, note) in enumerate(fams):
        y = head + i * rh
        row(d, 40 * s, (y + 24) * s, title, font("LetterwellInfant-Regular", 20), ACCENT)
        row(d, 420 * s, (y + 24) * s, note, lab, LABEL)
        f = font(fn, size)
        base = (y + 92) * s
        guides(d, 40 * s, (W - 40) * s, base, round(size * 0.48 * s))
        row(d, 40 * s, base, sample, f)
    return im


GROUPS = [
    ("bdpq", "b d p q", "b d p q"),
    ("Il1", "I l 1", "I l 1"),
    ("gq9", "g q 9", "g q 9"),
    ("O0o", "O 0 o", "O 0 o"),
    ("aoe", "a o e", "a o e"),
    ("nhu", "n h u", "n h u"),
    ("tf", "t f", "t f"),
    ("ij", "i j", "i j"),
    ("69", "6 9", "6 9"),
    ("reversals", "bad dab", "bad dab  pig dig"),
]


def confusion(key, title, text, compare):
    """One group of easily confused characters: Letterwell Infant on top,
    the comparison sans below, on the same guide lines."""
    size = 112
    s = SCALE
    lab = font("LetterwellInfant-Regular", 20)
    lw = os.path.join(TTF, "LetterwellInfant-Regular.ttf")
    rows = [("Letterwell Infant", font("LetterwellInfant-Regular", size), xh_of(lw, size), None)]
    if key == "aoe":
        # The trade-off: the book-style a (ss01) differs more from o.
        rows.append(("Letterwell Infant with the book-style a (ss01)", font("LetterwellInfant-Regular", size),
                     xh_of(lw, size), ["ss01"]))
    if compare:
        rows.append((COMPARE_NAME + " (a common default sans)", ImageFont.truetype(compare, size * s),
                     xh_of(compare, size), None))
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    W = int(max(max(probe.textlength(text, font=f) for _, f, _, _ in rows) / s + 120,
                probe.textlength(rows[-1][0], font=lab) / s + 80, 560))
    rh = 196
    H = 20 + rh * len(rows)
    im = Image.new("RGB", (W * s, H * s), BG)
    d = ImageDraw.Draw(im)
    for i, (name, f, xh, feats) in enumerate(rows):
        y = 20 + i * rh
        row(d, 40 * s, (y + 26) * s, name, lab, ACCENT if name.startswith("Letterwell") else LABEL)
        base = (y + 160) * s
        guides(d, 40 * s, (W - 40) * s, base, xh)
        row(d, 60 * s, base, text, f, features=feats)
    return save(im, "confuse_%s.png" % key)


def features():
    """ss01: the same letter a, drawn single-story by default and book-style
    with ss01. The stored character is U+0061 in both lines."""
    s, size = SCALE, 80
    W, H = 1000, 300
    im = Image.new("RGB", (W * s, H * s), BG)
    d = ImageDraw.Draw(im)
    lab = font("LetterwellInfant-Regular", 20)
    f = font("LetterwellInfant-Regular", size)
    for i, (label, feats) in enumerate((("Default: single-story a (U+0061)", None),
                                        ("With ss01: book-style a (still U+0061)", ["ss01"]))):
        y = 20 + i * 140
        row(d, 40 * s, (y + 24) * s, label, lab, ACCENT if i == 0 else LABEL)
        base = (y + 118) * s
        guides(d, 40 * s, (W - 40) * s, base, round(size * 0.48 * s))
        row(d, 40 * s, base, "a cat and a hat", f, features=feats)
    return save(im, "ss01.png")


def labelled_rows(name, rows, size=76, W=1000, rh=140):
    """An image of rows, each a label over one line of text on guide lines.
    rows: (font file stem, label, text, OpenType features or None)."""
    s = SCALE
    H = 20 + rh * len(rows)
    im = Image.new("RGB", (W * s, H * s), BG)
    d = ImageDraw.Draw(im)
    lab = font("LetterwellInfant-Regular", 20)
    for i, (fn, label, text, feats) in enumerate(rows):
        y = 20 + i * rh
        row(d, 40 * s, (y + 24) * s, label, lab, ACCENT)
        base = (y + rh - max(22, round(size * 0.30))) * s     # room for the descenders
        guides(d, 40 * s, (W - 40) * s, base, round(size * 0.48 * s))
        row(d, 40 * s, base, text, font(fn, size), features=feats)
    return save(im, name)


def gradual_release():
    """The four families in the order a school releases them: the same words,
    with the a and the g that each family draws."""
    text = "a big gray dog"
    return labelled_rows("gradual_release.png", [
        ("LetterwellInfant-Regular", "1. Infant: the a and g that children write, foot serifs, open spacing", text, None),
        ("LetterwellPrimary-Regular", "2. Primary: the same a and g, with exit strokes that lead toward cursive", text, None),
        ("LetterwellPrimaryBook-Regular", "3. Primary Book: the two-story a of printed books, the same g and exit strokes", text, None),
        ("LetterwellReader-Regular", "4. Reader: the two-story a and g of printed books, foot serifs, tighter spacing", text, None)])


def stylistic_sets():
    """The stylistic sets of Primary Book and Reader. The stored characters
    are the same in every line."""
    text = "a gray bag"
    return labelled_rows("stylistic_sets.png", [
        ("LetterwellPrimaryBook-Regular", "Primary Book, default: two-story a, single-story g", text, None),
        ("LetterwellPrimaryBook-Regular", "Primary Book with ss02: the book-style g", text, ["ss02"]),
        ("LetterwellPrimaryBook-Regular", "Primary Book with ss03: the single-story a", text, ["ss03"]),
        ("LetterwellReader-Regular", "Reader, default: two-story a and g", text, None),
        ("LetterwellReader-Regular", "Reader with ss03: the single-story a and g", text, ["ss03"])])


def joins():
    """The joins of 1.100 in Bold, where they show most: the arch leaves the
    stem at a plain corner, and a bowl gets thinner where it enters its stem."""
    return labelled_rows("joins.png", [
        ("LetterwellPrimary-Bold", "Arches and the cup of u: one thickness, a plain corner at the stem", "n h m r u", None),
        ("LetterwellPrimary-Bold", "Bowls: the bowl gets thinner where it enters the stem", "a b d g p q", None)],
        size=120, rh=220)


def families():
    """The same words in Infant and Infant Spaced."""
    s, size = SCALE, 72
    W = 1000
    sets = [("LetterwellInfant-Regular", "Infant: measured spacing"),
            ("LetterwellInfantSpaced-Regular", "Infant Spaced: more room between letters and words")]
    H = 20 + 130 * len(sets)
    im = Image.new("RGB", (W * s, H * s), BG)
    d = ImageDraw.Draw(im)
    lab = font("LetterwellInfant-Regular", 20)
    for i, (fn, label) in enumerate(sets):
        y = 20 + i * 130
        row(d, 40 * s, (y + 24) * s, label, lab, ACCENT)
        base = (y + 108) * s
        guides(d, 40 * s, (W - 40) * s, base, round(size * 0.48 * s))
        row(d, 40 * s, base, "little bud and pod", font(fn, size))
    return save(im, "families.png")


def primary():
    """Infant and Primary side by side: the Primary exit strokes."""
    s, size = SCALE, 80
    W = 1000
    sets = [("LetterwellInfant-Regular", "Infant: foot serifs"),
            ("LetterwellPrimary-Regular", "Primary: exit strokes that lead toward cursive")]
    H = 20 + 140 * len(sets)
    im = Image.new("RGB", (W * s, H * s), BG)
    d = ImageDraw.Draw(im)
    lab = font("LetterwellInfant-Regular", 20)
    for i, (fn, label) in enumerate(sets):
        y = 20 + i * 140
        row(d, 40 * s, (y + 24) * s, label, lab, ACCENT)
        base = (y + 118) * s
        guides(d, 40 * s, (W - 40) * s, base, round(size * 0.48 * s))
        row(d, 40 * s, base, "a d h i m n u", font(fn, size))
    return save(im, "primary_exits.png")


def math_signs():
    s, size = SCALE, 80
    W, H = 1000, 170
    im = Image.new("RGB", (W * s, H * s), BG)
    d = ImageDraw.Draw(im)
    row(d, 40 * s, 44 * s, "Figures share one width, and every math sign shares another", font("LetterwellInfant-Regular", 20), ACCENT)
    base = 140 * s
    guides(d, 40 * s, (W - 40) * s, base, round(size * 0.48 * s))
    row(d, 40 * s, base, "10 − 4 = 6   3 × 2 > 5", font("LetterwellInfant-Regular", size))
    return save(im, "math.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare-font")
    a = ap.parse_args()
    compare = find_compare(a.compare_font)
    if not compare:
        print("No copy of DejaVu Sans found: the confusion images show Letterwell only.")
    path = save(specimen(README_FAMILIES), "specimen.png")
    shutil.copy(path, os.path.join(ROOT, "documentation", "specimen.png"))
    for key, title, text in GROUPS:
        confusion(key, title, text, compare)
    features()
    families()
    primary()
    math_signs()
    gradual_release()
    stylistic_sets()
    joins()
    art = os.path.join(ROOT, "documentation", "article")
    os.makedirs(art, exist_ok=True)
    # Google Fonts allows article images up to 2048 x 1024 pixels. The
    # article's specimen shows the families that go to Google Fonts.
    images = [(name, Image.open(os.path.join(OUT, name)))
              for name in ("confuse_bdpq.png", "confuse_Il1.png", "primary_exits.png")]
    images.append(("specimen.png", specimen(ARTICLE_FAMILIES)))
    for name, im in images:
        im.thumbnail((2048, 1024), Image.LANCZOS)
        im.save(os.path.join(art, name), optimize=True)
        print(os.path.join(art, name))


if __name__ == "__main__":
    main()
