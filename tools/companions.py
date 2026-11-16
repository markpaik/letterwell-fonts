"""Subset the companion fonts for scripts Letterwell does not draw, and write the
@font-face rules that join them to the Letterwell families.

Letterwell draws Latin only. Han, kana, kanji, and Arabic text comes from three
OFL fonts:

  Han     LXGW WenKai GB Medium        github.com/lxgw/LxgwWenkaiGB (release v1.530)
          renamed "Letterwell Han Companion" (see RENAME below)
  Kana    Klee One SemiBold            github.com/google/fonts ofl/kleeone
  Kanji   Klee One SemiBold            (same file; Japanese text only, see below)
  Arabic  Noto Naskh Arabic (variable) github.com/google/fonts ofl/notonaskharabic

Weights: each companion is the heaviest weight its family has (LXGW WenKai GB
Medium, Klee One SemiBold, Noto Naskh Arabic at the requested wght). Next to
Letterwell Regular the regular companion weights read too light, so the same
heavy file serves both 400 and 700.

Two kinds of face:
  * Kana and Arabic are small. They go inside each Letterwell family under
    unicode-range, so font-family: "Letterwell Infant" alone covers them.
  * Han and kanji are large. They are cut into unicode-range slices of about
    150 KB, so a browser loads only the slices a page uses. They are their own
    families, "Letterwell Han Companion" and "Letterwell Kanji Companion", declared
    once. Kanji and Han share code points, so unicode-range cannot choose
    between them. The stylesheet chooses by language instead: the .letterwell
    class puts the Han companion after the Letterwell family, and :lang(ja) puts
    the kanji companion (Klee One) first. Inside .letterwell, every element with
    a lang attribute gets the list for its own language, so the nearest lang
    wins: Chinese inside Japanese gets the Han companion, and Japanese inside
    Chinese gets the kanji companion.

Slices: characters are ordered by frequency (tools/data/*_rank.txt, written by
tools/freq_from_css.py from Google Fonts' own slice order). The first
TOP_HAN / TOP_KANJI characters fill the first slices in that order, so common
text needs one or two slices. The rest of the font follows in code point order
("span" slices). Every slice declares exactly the code points in its own cmap,
read from the woff2 file after subsetting, so a character the slice does not
draw (an emoji, Hangul) never loads it, and a character the subsetter kept
(for example U+FF1C) is never left out of the range.

size-adjust (measured): LXGW WenKai GB and Klee One have x-height 468, Letterwell
480, so they scale by 480 / 468 = 102.6%. Noto Naskh Arabic scales by 1.10, so
its alef (671 units) reaches 738, between Letterwell's cap height and ascender.

Line height: ascent-override, descent-override, and line-gap-override make each
companion's line box the same as Letterwell's (ascender 1000, descender 300), so
a line with Han, kana, or Arabic is no taller than a Latin line. The browser
multiplies the overrides by size-adjust, so ascent = 1000 / 1.026 = 97.5%.

Usage (the source fonts are downloads, so run with -I):
  python -I tools/companions.py LXGW_MEDIUM.ttf KLEE_SEMIBOLD.ttf NASKH.ttf \\
      LXGW_OFL.txt KLEE_OFL.txt NASKH_OFL.txt
Writes:
  fonts/webfonts/companions/  (and a copy in demo/fonts/companions/)
  fonts/css/letterwell.css
  demo/index.html between the FONT-FACES markers

  python tools/companions.py --css-only
Writes only fonts/css/letterwell.css and the demo font block, from the companion
files already in fonts/webfonts/companions/. No font file changes.

  python tools/companions.py --rename-only
Applies RENAME to the Han slices already in fonts/webfonts/companions/han and
demo/fonts/companions/han. Only the name table changes.
"""
import os
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LETTERWELL_XH = 480
LETTERWELL_ASC, LETTERWELL_DESC = 1000, 300

RANGES = {
    "kana": "U+3040-30FF, U+31F0-31FF",
    "arabic": "U+0600-06FF, U+0750-077F, U+08A0-08FF, U+FB50-FDFF, U+FE70-FEFF",
}
# Everything the Han and kanji companions cover: CJK punctuation and symbols,
# ideographs, compatibility and fullwidth forms. Kana stays with the kana face.
CJK = ((0x2E80, 0x2FDF), (0x3000, 0x303F), (0x31C0, 0x31EF), (0x3200, 0x33FF), (0x3400, 0x4DBF),
       (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0xFE10, 0xFE1F), (0xFE30, 0xFE6F), (0xFF00, 0xFFEF),
       (0x20000, 0x3FFFF))
TOP_HAN = 3500      # most frequent Chinese characters, in frequency order
TOP_KANJI = 3000    # most frequent Japanese characters, in frequency order
SLICE_BYTES = 150_000

# Name records rewritten in the Han companion (every platform and language).
# LXGW's Reserved Font Names may not appear in a modified font's name. ID 0
# (copyright), 9 (designer), 11 and 12 (URLs), 13 and 14 (license) are kept as
# they are. ID 8 (manufacturer) names the party that modified the font.
RENAME = {1: "Letterwell Han Companion", 3: "1.530;{tag}",
          4: "Letterwell Han Companion Medium", 6: "LetterwellHanCompanion-Medium",
          8: "The Letterwell Project Authors (modified from LXGW WenKai GB)",
          16: "Letterwell Han Companion"}

OUTS = [os.path.join(ROOT, "fonts", "webfonts", "companions"),
        os.path.join(ROOT, "demo", "fonts", "companions")]


def in_ranges(c, spec):
    for part in spec.split(","):
        lo, _, hi = part.strip()[2:].partition("-")
        if int(lo, 16) <= c <= int(hi or lo, 16):
            return True
    return False


def is_cjk(c):
    return any(lo <= c <= hi for lo, hi in CJK)


def ranges(cps):
    """Compact unicode-range text for a set of code points."""
    cps = sorted(cps)
    out, i = [], 0
    while i < len(cps):
        j = i
        while j + 1 < len(cps) and cps[j + 1] == cps[j] + 1:
            j += 1
        out.append("U+%X" % cps[i] if i == j else "U+%X-%X" % (cps[i], cps[j]))
        i = j + 1
    return ", ".join(out)


def xheight(path):
    f = TTFont(path, lazy=True)
    return f["OS/2"].sxHeight * 1000 / f["head"].unitsPerEm


def glyph_bytes(path, cps):
    """Outline bytes per character (from loca), used to size the slices."""
    f = TTFont(path, lazy=True)
    cmap, loca, order = f.getBestCmap(), f["loca"], f.getGlyphOrder()
    gid = {n: i for i, n in enumerate(order)}
    return {c: loca[gid[cmap[c]] + 1] - loca[gid[cmap[c]]] for c in cps}


def _subset(job):
    src, dst, cps, rename = job
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = opts.layout_features + ["vert", "vrt2", "palt", "locl"]
    opts.hinting = False
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    f = subset.load_font(src, opts)
    s = subset.Subsetter(opts)
    s.populate(unicodes=cps)
    s.subset(f)
    if rename:
        tag = os.path.basename(dst)[:-6]
        name = f["name"]
        for rec in list(name.names):
            if rec.nameID in RENAME:
                name.setName(RENAME[rec.nameID].format(tag=tag), rec.nameID,
                             rec.platformID, rec.platEncID, rec.langID)
    subset.save_font(f, dst, opts)
    return dst, os.path.getsize(dst), len(cps)


def rename_only():
    """Apply RENAME to the Han slices already in fonts/webfonts/companions/han
    and demo/fonts/companions/han. Only the name table changes; the glyphs,
    cmap and every other table are written back as they were read."""
    n = 0
    d = os.path.join(OUTS[0], "han")
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".woff2"):
            continue
        path = os.path.join(d, fn)
        f = TTFont(path)
        name = f["name"]
        for rec in list(name.names):
            if rec.nameID in RENAME:
                name.setName(RENAME[rec.nameID].format(tag=fn[:-6]), rec.nameID,
                             rec.platformID, rec.platEncID, rec.langID)
        f.save(path)
        # The demo gets a byte-identical copy, so the repository stores one.
        shutil.copy(path, os.path.join(OUTS[1], "han", fn))
        n += 1
    print("renamed %d Han slices" % n)


def plan_slices(path, rank_file, top):
    """[(file key, code points)]: span slices s00.., then frequent slices f00..
    The unicode-range of each slice is written later from its real cmap."""
    cmap = TTFont(path, lazy=True).getBestCmap()
    have = sorted(c for c in cmap if is_cjk(c))
    rank = [ord(ch) for ch in open(rank_file, encoding="utf-8").read() if ch.strip()]
    hs = set(have)
    top_cps = [c for c in rank if c in hs][:top]
    rest = [c for c in have if c not in set(top_cps)]
    size = glyph_bytes(path, have)
    budget = SLICE_BYTES / 0.55      # woff2 is about 55 percent of the glyf bytes here
    def pack(seq):
        out, cur, acc = [], [], 0
        for c in seq:
            if cur and acc + size[c] > budget:
                out.append(cur)
                cur, acc = [], 0
            cur.append(c)
            acc += size[c]
        if cur:
            out.append(cur)
        return out
    freq = pack(top_cps)
    span = pack(rest)
    return ([("s%02d" % i, cps) for i, cps in enumerate(span)]
            + [("f%02d" % i, cps) for i, cps in enumerate(freq)])


def main(lxgw, klee, naskh, lic_lxgw, lic_klee, lic_naskh):
    for o in OUTS:
        if os.path.isdir(o):
            shutil.rmtree(o)
        os.makedirs(os.path.join(o, "han"))
        os.makedirs(os.path.join(o, "kanji"))
    out = OUTS[0]
    print("measured: LXGW x-height %.0f, Klee x-height %.0f" % (xheight(lxgw), xheight(klee)))

    kana = [c for c in TTFont(klee, lazy=True).getBestCmap() if in_ranges(c, RANGES["kana"])]
    arab = [c for c in TTFont(naskh, lazy=True).getBestCmap() if in_ranges(c, RANGES["arabic"])]
    han_plan = plan_slices(lxgw, os.path.join(ROOT, "tools", "data", "han_rank.txt"), TOP_HAN)
    kanji_plan = plan_slices(klee, os.path.join(ROOT, "tools", "data", "kanji_rank.txt"), TOP_KANJI)

    jobs = [(klee, os.path.join(out, "KleeOne-SemiBold-kana.woff2"), kana, False),
            (naskh, os.path.join(out, "NotoNaskhArabic-arabic.woff2"), arab, False)]
    jobs += [(lxgw, os.path.join(out, "han", "LetterwellHanCompanion-Medium.%s.woff2" % k), cps, True)
             for k, cps in han_plan]
    jobs += [(klee, os.path.join(out, "kanji", "KleeOne-SemiBold-kanji.%s.woff2" % k), cps, False)
             for k, cps in kanji_plan]
    sizes = {}
    with ProcessPoolExecutor(max_workers=min(12, os.cpu_count() or 4)) as ex:
        for dst, n, cnt in ex.map(_subset, jobs):
            sizes[os.path.relpath(dst, out)] = (n, cnt)
    for rel, (n, cnt) in sorted(sizes.items()):
        print("%-52s %6d chars %8d bytes" % (rel, cnt, n))
    for kind in ("han", "kanji"):
        tot = [v[0] for k, v in sizes.items() if k.startswith(kind + "/")]
        print("%s: %d slices, %d bytes in all, largest %d, smallest %d"
              % (kind, len(tot), sum(tot), max(tot), min(tot)))
    shutil.copy(lic_lxgw, os.path.join(out, "LetterwellHanCompanion-OFL.txt"))
    shutil.copy(lic_klee, os.path.join(out, "KleeOne-OFL.txt"))
    shutil.copy(lic_naskh, os.path.join(out, "NotoNaskhArabic-OFL.txt"))
    for name in os.listdir(out):
        src = os.path.join(out, name)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(OUTS[1], name), dirs_exist_ok=True)
        else:
            shutil.copy(src, OUTS[1])

    write_css()


SLICE_RE = re.compile(r"\.([sf])(\d+)\.woff2$")


def slices_on_disk(sub, stem):
    """[(file name, unicode-range text)] for the slices in companions/<sub>/, in
    declaration order: span slices first, frequent slices last with f00 last.
    The browser checks the last matching face first, so frequent slices win
    where a span slice and a frequent slice both hold a character."""
    d = os.path.join(OUTS[0], sub)
    found = []
    for name in os.listdir(d):
        m = SLICE_RE.search(name)
        if name.startswith(stem + ".") and m:
            found.append((m.group(1), int(m.group(2)), name))
    found.sort(key=lambda t: (t[0] == "f", t[1] if t[0] == "s" else -t[1]))
    out = []
    for _, _, name in found:
        cmap = TTFont(os.path.join(d, name), lazy=True).getBestCmap()
        out.append((name, ranges(cmap)))
    return out


def write_css():
    """Write fonts/css/letterwell.css and the demo font block from the companion
    files in fonts/webfonts/companions/. Ranges and size-adjust come from the
    files themselves (the subsetter keeps OS/2, so the x-height is the source's)."""
    out = OUTS[0]
    size = {"cjk": LETTERWELL_XH / xheight(os.path.join(out, "han", "LetterwellHanCompanion-Medium.f00.woff2")),
            "klee": LETTERWELL_XH / xheight(os.path.join(out, "KleeOne-SemiBold-kana.woff2")),
            "naskh": 1.10}
    han = slices_on_disk("han", "LetterwellHanCompanion-Medium")
    kanji = slices_on_disk("kanji", "KleeOne-SemiBold-kanji")

    def metrics(k):
        s = size[k]
        return ("size-adjust: %.1f%%; ascent-override: %.1f%%; descent-override: %.1f%%; line-gap-override: 0%%;"
                % (s * 100, LETTERWELL_ASC / s / 10, LETTERWELL_DESC / s / 10))

    def faces(prefix):
        c = prefix + "companions/"
        L = []
        # Infant, Primary, and their Spaced families are variable fonts (wght 400
        # to 700): one face covers every weight from 400 to 700. The file names
        # carry [wght], written %5Bwght%5D in the URL. The Even families have
        # one static weight.
        sets = [("Letterwell Infant", [("LetterwellInfant%5Bwght%5D", "400 700")]),
                ("Letterwell Primary", [("LetterwellPrimary%5Bwght%5D", "400 700")]),
                ("Letterwell Infant Even", [("LetterwellInfantEven-Regular", "400 700")]),
                ("Letterwell Primary Even", [("LetterwellPrimaryEven-Regular", "400 700")]),
                # Spaced families: wider spacing in the Letterwell letters only. The
                # companion faces are the same files, with no extra spacing.
                ("Letterwell Infant Spaced", [("LetterwellInfantSpaced%5Bwght%5D", "400 700")]),
                ("Letterwell Primary Spaced", [("LetterwellPrimarySpaced%5Bwght%5D", "400 700")])]
        for fam, files in sets:
            L.append("/* %s: Letterwell for Latin, Klee One for kana, Noto Naskh Arabic for Arabic. */" % fam)
            # Each companion face repeats the exact font-weight of the Letterwell
            # face it serves. Chrome groups faces by weight descriptor before it
            # reads unicode-range, so a companion with another weight range than
            # its Letterwell face could win the match and leave Latin to the
            # fallback.
            for f, w in files:
                L.append('@font-face { font-family: "%s"; src: url("%s%s.woff2") format("woff2"); '
                         'font-weight: %s; font-display: swap; }' % (fam, prefix, f, w))
                for file, rng, k in (("KleeOne-SemiBold-kana", "kana", "klee"),
                                     ("NotoNaskhArabic-arabic", "arabic", "naskh")):
                    L.append('@font-face { font-family: "%s"; src: url("%s%s.woff2") format("woff2"); '
                             'font-weight: %s; unicode-range: %s; %s font-display: swap; }'
                             % (fam, c, file, w, RANGES[rng], metrics(k)))
        for fam, sub, plan, k in (("Letterwell Han Companion", "han", han, "cjk"),
                                  ("Letterwell Kanji Companion", "kanji", kanji, "klee")):
            L.append("/* %s: %d slices. Each unicode-range is the slice's own cmap. Span slices"
                     " first, frequent slices last, so the browser checks the frequent slices first. */"
                     % (fam, len(plan)))
            for name, rng in plan:
                L.append('@font-face { font-family: "%s"; src: url("%s%s/%s") format("woff2"); '
                         'font-weight: 100 900; unicode-range: %s; %s font-display: swap; }'
                         % (fam, c, sub, name, rng, metrics(k)))
        L.append(USAGE)
        return "\n".join(L)

    css_dir = os.path.join(ROOT, "fonts", "css")
    os.makedirs(css_dir, exist_ok=True)
    with open(os.path.join(css_dir, "letterwell.css"), "w", encoding="utf-8") as f:
        f.write(HEAD + faces("../webfonts/") + "\n")
    page_path = os.path.join(ROOT, "demo", "index.html")
    page = open(page_path, encoding="utf-8").read()
    block = faces("fonts/")
    new, n = re.subn(r"(/\* FONT-FACES:BEGIN[^*]*\*/\n).*?(/\* FONT-FACES:END \*/)",
                     lambda m: m.group(1) + block + "\n" + m.group(2), page, flags=re.S)
    if n != 1:
        raise SystemExit("demo page: FONT-FACES markers not found")
    with open(page_path, "w", encoding="utf-8") as f:
        f.write(new)
    print("size-adjust:", {k: "%.1f%%" % (v * 100) for k, v in size.items()})
    print("letterwell.css: %d bytes" % os.path.getsize(os.path.join(css_dir, "letterwell.css")))


HEAD = """/* Letterwell web fonts. Generated by tools/companions.py. Do not edit by hand.

   Letterwell draws Latin. Letterwell Infant, Primary, Infant Spaced, and
   Primary Spaced are variable fonts: any font-weight from 400 to 700 works
   (font-weight: 500, 600, or font-variation-settings: "wght" 550). The Even
   families have one weight.

   Companion fonts draw the other scripts:
     kana    Klee One SemiBold, inside each Letterwell family (unicode-range)
     Arabic  Noto Naskh Arabic, inside each Letterwell family (unicode-range)
     Han     "Letterwell Han Companion" (LXGW WenKai GB Medium, renamed), sliced
     kanji   "Letterwell Kanji Companion" (Klee One SemiBold), sliced
   Each companion is scaled with size-adjust to Letterwell's x-height, and its
   line box is set to Letterwell's (ascender 1000, descender 300), so mixed lines
   keep the same height. All fonts: SIL Open Font License 1.1
   (../webfonts/OFL.txt and ../webfonts/companions/*-OFL.txt).

   Use: without class="letterwell" or an explicit font stack, Chinese characters
   and kanji come from a system font. Put class="letterwell" on an element and
   choose the family with the --letterwell custom property, for example
     <div class="letterwell" style="--letterwell: 'Letterwell Primary'">...</div>
   or set font-family yourself:
     Chinese   "Letterwell Infant", "Letterwell Han Companion", serif
     Japanese  "Letterwell Infant", "Letterwell Kanji Companion", "Letterwell Han Companion", serif
   font-family: "Letterwell Infant" alone covers Latin, kana, and Arabic.

   Japanese kanji: kanji and Han characters share code points, so
   unicode-range cannot send them to different fonts. The lang attribute does.
   The nearest lang wins. A .letterwell element in Japanese (lang="ja" on it or
   on an ancestor, including <html lang="ja">) puts the kanji companion (Klee
   One, the same hand as the kana) before the Han companion. Inside .letterwell,
   any element with a lang attribute gets the list for its own language:
   lang="zh" inside Japanese goes back to the Han companion, and lang="ja"
   inside Chinese goes to the kanji companion. Mark Japanese text with
   lang="ja". */
"""

USAGE = """/* Family lists. --letterwell names the Letterwell family (default Letterwell Infant).
   Chinese and any text not in Japanese: Letterwell, then the Han companion.
   Japanese: Letterwell (Latin and kana), then the kanji companion, then the Han
   companion for any character Klee One does not have.
   The first two rules set the list on .letterwell from its own language. The
   last two reset it on any element inside .letterwell that has a lang
   attribute, so the nearest lang wins. :where() keeps their specificity at
   one class, so a page's own font-family rules can still override them. */
.letterwell { font-family: var(--letterwell, "Letterwell Infant"), "Letterwell Han Companion", serif; }
.letterwell:lang(ja) { font-family: var(--letterwell, "Letterwell Infant"), "Letterwell Kanji Companion", "Letterwell Han Companion", serif; }
.letterwell :where([lang]:not(:lang(ja))) { font-family: var(--letterwell, "Letterwell Infant"), "Letterwell Han Companion", serif; }
.letterwell :where([lang]:lang(ja)) { font-family: var(--letterwell, "Letterwell Infant"), "Letterwell Kanji Companion", "Letterwell Han Companion", serif; }"""


if __name__ == "__main__":
    if sys.argv[1:] == ["--css-only"]:
        write_css()
    elif sys.argv[1:] == ["--rename-only"]:
        rename_only()
    elif len(sys.argv) == 7:
        main(*sys.argv[1:])
    else:
        raise SystemExit(__doc__)
