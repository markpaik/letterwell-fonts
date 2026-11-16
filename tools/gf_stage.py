"""Stage the two Google Fonts families in the layout of the google/fonts
repository, so fontbakery can run every check that needs METADATA.pb, the
description, and the article.

Only Letterwell Infant and Letterwell Primary go to Google Fonts. The Even
and Spaced families stay in this repository.

Usage:
  python tools/gf_stage.py OUT_DIR
Writes OUT_DIR/ofl/letterwellinfant/ and OUT_DIR/ofl/letterwellprimary/, each
with the variable font (<Name>[wght].ttf, wght 400 to 700, from
fonts/variable/), OFL.txt, METADATA.pb with its axes block, and article/
(ARTICLE.en_us.html and its images). Google Fonts takes the variable font only;
the static Regular and Bold files stay in this repository.
"""
import os
import shutil
import sys

from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_URL = "https://github.com/markpaik/letterwell-fonts"
DESIGNER = "The Letterwell Project Authors"
DATE_ADDED = "2026-11-15"
FAMILIES = ["Infant", "Primary"]


def metadata(family, fn, f):
    """METADATA.pb text for one family. fn: the variable font file name, f:
    the TTFont. The fonts entry describes the default instance (Regular 400);
    the axes block gives the weight range."""
    name = f["name"]
    axes = {a.axisTag: a for a in f["fvar"].axes}
    w = axes["wght"]
    L = ['name: "%s"' % family,
         'designer: "%s"' % DESIGNER,
         'license: "OFL"',
         'category: "SERIF"',
         'date_added: "%s"' % DATE_ADDED,
         "fonts {",
         '  name: "%s"' % family,
         '  style: "normal"',
         "  weight: %d" % f["OS/2"].usWeightClass,
         '  filename: "%s"' % fn,
         '  post_script_name: "%s"' % name.getDebugName(6),
         '  full_name: "%s"' % name.getDebugName(4),
         '  copyright: "%s"' % name.getDebugName(0),
         "}",
         'subsets: "latin"',
         'subsets: "latin-ext"',
         'subsets: "menu"',
         "axes {",
         '  tag: "wght"',
         "  min_value: %.1f" % w.minValue,
         "  max_value: %.1f" % w.maxValue,
         "}",
         "source {",
         '  repository_url: "%s"' % REPO_URL,
         "}",
         ""]
    return "\n".join(L)


def main(out):
    for fam in FAMILIES:
        family = "Letterwell " + fam
        d = os.path.join(out, "ofl", family.replace(" ", "").lower())
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)
        fn = "Letterwell%s[wght].ttf" % fam
        shutil.copy(os.path.join(ROOT, "fonts", "variable", fn), d)
        font = TTFont(os.path.join(d, fn))
        shutil.copy(os.path.join(ROOT, "OFL.txt"), d)
        # Google Fonts takes either a description or an article, not both. The
        # article is the longer text with images, so it goes; the description
        # stays in documentation/ for the repository.
        shutil.copytree(os.path.join(ROOT, "documentation", "article"), os.path.join(d, "article"))
        with open(os.path.join(d, "METADATA.pb"), "w", encoding="utf-8") as f:
            f.write(metadata(family, fn, font))
        print(d)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
