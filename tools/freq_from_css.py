"""Write a character frequency order from a Google Fonts CJK stylesheet.

Google Fonts serves its Chinese and Japanese fonts in about 100 numbered
unicode-range slices. A higher slice number holds more frequent characters
(the last slices hold the most common few hundred). This script lists the
CJK characters of a stylesheet from the most to the least frequent: by slice
number, highest first, then by code point. tools/companions.py uses the list
to put the most frequent characters into the first slices.

Usage (the stylesheet is a download, so run with -I):
  python -I tools/freq_from_css.py notosanssc.css tools/data/han_rank.txt
  python -I tools/freq_from_css.py notosansjp.css tools/data/kanji_rank.txt
"""
import re
import sys

CJK = ((0x2E80, 0x2FDF), (0x3000, 0x303F), (0x31C0, 0x31EF), (0x3200, 0x33FF), (0x3400, 0x4DBF),
       (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0xFE10, 0xFE1F), (0xFE30, 0xFE6F), (0xFF00, 0xFFEF),
       (0x20000, 0x3FFFF))


def main(css_path, out_path):
    css = open(css_path, encoding="utf-8").read()
    slices = []
    for body in re.findall(r"@font-face\s*\{(.*?)\}", css, re.S):
        num = re.search(r"\.(\d+)\.woff2", body)
        rng = re.search(r"unicode-range:\s*([^;]+);", body)
        if not (num and rng):
            continue
        cps = []
        for part in rng.group(1).split(","):
            lo, _, hi = part.strip()[2:].partition("-")
            cps.extend(range(int(lo, 16), int(hi or lo, 16) + 1))
        slices.append((int(num.group(1)), sorted(cps)))
    order, seen = [], set()
    for _, cps in sorted(slices, reverse=True):
        for c in cps:
            if c not in seen and any(lo <= c <= hi for lo, hi in CJK):
                seen.add(c)
                order.append(chr(c))
    with open(out_path, "w", encoding="utf-8") as f:
        for i in range(0, len(order), 64):
            f.write("".join(order[i:i + 64]) + "\n")
    print("%s: %d slices, %d CJK characters" % (out_path, len(slices), len(order)))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
