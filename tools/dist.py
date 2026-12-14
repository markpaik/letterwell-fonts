"""Stage the release files and build the manual-install ZIP.

  python3 -I tools/dist.py version
      Print the font version (head.fontRevision of the Infant Regular static
      file), for example 1.200.

  python3 -I tools/dist.py stage [COMPANIONS_DIR]
      Write build/dist/Letterwell-<version>/ with the static TTFs, the variable
      TTFs, the companion fonts (from tools/fetch_companions.py, default
      build/companions), every license file, and INSTALL.txt. Also write the
      combined license text that the installers show:
        build/dist/license.txt          UTF-8, for the macOS installer
        build/dist/license-windows.txt  UTF-8 with BOM and CRLF, for Inno Setup

  python3 -I tools/dist.py zip
      Zip the staged folder to dist/Letterwell-<version>.zip.

The files are copied, never changed. `make dist` runs all three steps. The
script uses only the Python standard library.
"""
import glob
import os
import shutil
import struct
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build", "dist")
DIST = os.path.join(ROOT, "dist")

# The Letterwell families: the file name stem of each.
FAMILIES = ["LetterwellInfant", "LetterwellPrimary", "LetterwellPrimaryBook", "LetterwellReader",
            "LetterwellInfantSpaced", "LetterwellPrimarySpaced", "LetterwellPrimaryBookSpaced",
            "LetterwellReaderSpaced"]

# Companion folders, in the order the license text lists them.
COMPANIONS = ["LXGW WenKai GB", "Klee One", "Noto Naskh Arabic"]


def version():
    # Read head.fontRevision (a 16.16 fixed-point number) with the standard
    # library, so this script needs no packages.
    with open(os.path.join(ROOT, "fonts", "ttf", "LetterwellInfant-Regular.ttf"), "rb") as f:
        data = f.read()
    (num_tables,) = struct.unpack(">H", data[4:6])
    for i in range(num_tables):
        tag, _, offset, _ = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
        if tag == b"head":
            (revision,) = struct.unpack(">i", data[offset + 4:offset + 8])
            return f"{revision / 65536:.3f}"
    sys.exit("no head table in LetterwellInfant-Regular.ttf")


def stage_dir():
    return os.path.join(BUILD, f"Letterwell-{version()}")


def copy(src, dst_dir):
    os.makedirs(dst_dir, exist_ok=True)
    shutil.copy2(src, os.path.join(dst_dir, os.path.basename(src)))


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read().replace("\r\n", "\n").strip() + "\n"


def stage(companions):
    out = stage_dir()
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)

    static = sorted(glob.glob(os.path.join(ROOT, "fonts", "ttf", "*.ttf")))
    variable = sorted(glob.glob(os.path.join(ROOT, "fonts", "variable", "*.ttf")))
    # Eight families (Infant, Primary, Primary Book, Reader, and the Spaced
    # family of each): a static Regular and Bold and one variable font each.
    missing = [n for fam in FAMILIES for n in (f"ttf/{fam}-Regular.ttf", f"ttf/{fam}-Bold.ttf", f"variable/{fam}[wght].ttf")
               if not os.path.exists(os.path.join(ROOT, "fonts", n))]
    if missing or len(static) != 2 * len(FAMILIES) or len(variable) != len(FAMILIES):
        sys.exit(f"expected {2 * len(FAMILIES)} static and {len(FAMILIES)} variable TTFs, found {len(static)} and "
                 f"{len(variable)}; missing: {missing}")
    for p in static:
        copy(p, os.path.join(out, "static"))
    for p in variable:
        copy(p, os.path.join(out, "variable"))
    copy(os.path.join(ROOT, "OFL.txt"), out)
    copy(os.path.join(ROOT, "OFL.txt"), os.path.join(out, "static"))
    copy(os.path.join(ROOT, "OFL.txt"), os.path.join(out, "variable"))
    copy(os.path.join(ROOT, "installer", "INSTALL.txt"), out)

    for name in COMPANIONS:
        src = os.path.join(companions, name)
        files = sorted(glob.glob(os.path.join(src, "*")))
        if not any(p.endswith(".ttf") for p in files) or not os.path.exists(os.path.join(src, "OFL.txt")):
            sys.exit(f"missing companion fonts in {src}. Run tools/fetch_companions.py first.")
        for p in files:
            copy(p, os.path.join(out, "companions", name))

    parts = ["Letterwell\n\n" + read(os.path.join(ROOT, "OFL.txt"))]
    for name in COMPANIONS:
        parts.append(f"{name} (included unmodified)\n\n" + read(os.path.join(companions, name, "OFL.txt")))
    text = ("\n" + "=" * 72 + "\n\n").join(parts)
    with open(os.path.join(BUILD, "license.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    with open(os.path.join(BUILD, "license-windows.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(text)
    print(f"staged {out}")


def make_zip():
    src = stage_dir()
    if not os.path.isdir(src):
        sys.exit(f"{src} not found. Run `tools/dist.py stage` first.")
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, f"Letterwell-{version()}.zip")
    base = os.path.dirname(src)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for dirpath, dirnames, filenames in os.walk(src):
            dirnames.sort()
            for fn in sorted(filenames):
                if fn == ".DS_Store":
                    continue
                p = os.path.join(dirpath, fn)
                z.write(p, os.path.relpath(p, base))
    print(f"wrote {out} ({os.path.getsize(out)} bytes)")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "version":
        print(version())
    elif cmd == "stage":
        stage(os.path.abspath(sys.argv[2]) if len(sys.argv) > 2
              else os.path.join(ROOT, "build", "companions"))
    elif cmd == "zip":
        make_zip()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
