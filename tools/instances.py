"""Write instances of every variable font in fonts/variable/ at 400, 500, 600,
and 700 to OUT_DIR, so tools/check_rules.py can check the fixed rules at every
weight. The Spaced families name only Regular and Bold, so the weights are
listed here, not read from the named instances.

Usage:
  python tools/instances.py OUT_DIR
Writes OUT_DIR/<Family>-W<weight>.ttf (overlaps kept, unhinted).
"""
import glob
import os
import sys

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEIGHTS = (400, 500, 600, 700)


def main(out):
    os.makedirs(out, exist_ok=True)
    for p in sorted(glob.glob(os.path.join(ROOT, "fonts", "variable", "*.ttf"))):
        fam = os.path.basename(p).split("[")[0]
        for w in WEIGHTS:
            f = instancer.instantiateVariableFont(TTFont(p), {"wght": w})
            f.save(os.path.join(out, "%s-W%d.ttf" % (fam, w)))
            print(os.path.join(out, "%s-W%d.ttf" % (fam, w)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
