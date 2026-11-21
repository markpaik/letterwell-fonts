"""Write a clean pkg payload for the fonts: a gzip-compressed cpio archive (odc format).

  python3 -I installer/macos/payload.py FONTS_DIR PAYLOAD_OUT

pkgbuild copies extended attributes into its payload as AppleDouble "._" files.
On recent macOS every file a terminal writes carries com.apple.provenance, which
cannot be removed, so a pkgbuild payload lists a "._" file next to every font.
This script writes the payload from the file contents alone. It also sets the
owners and modes that macOS itself uses for these folders, so installing the pkg
does not change them:

  ./Library          0755  root:wheel
  ./Library/Fonts    1775  root:admin
  each font          0644  root:wheel

build_pkg.sh puts this payload into the component package that pkgbuild made.
"""
import gzip
import os
import sys

DIRS = [(".", 0o040755, 0, 0), ("./Library", 0o040755, 0, 0), ("./Library/Fonts", 0o041775, 0, 80)]
FILE_MODE, FILE_UID, FILE_GID = 0o100644, 0, 0
MTIME = 0


def header(name, mode, uid, gid, nlink, size, ino):
    name_b = name.encode("utf-8") + b"\0"
    h = "070707%06o%06o%06o%06o%06o%06o%06o%011o%06o%011o" % (
        0, ino, mode, uid, gid, nlink, 0, MTIME, len(name_b), size)
    return h.encode("ascii") + name_b


def main():
    fonts_dir, out = sys.argv[1], sys.argv[2]
    names = sorted(n for n in os.listdir(fonts_dir) if n.endswith(".ttf"))
    with gzip.GzipFile(out, "wb", compresslevel=9, mtime=0) as z:
        ino = 1
        for path, mode, uid, gid in DIRS:
            z.write(header(path, mode, uid, gid, 2, 0, ino))
            ino += 1
        for n in names:
            with open(os.path.join(fonts_dir, n), "rb") as f:
                data = f.read()
            z.write(header(f"./Library/Fonts/{n}", FILE_MODE, FILE_UID, FILE_GID, 1, len(data), ino))
            z.write(data)
            ino += 1
        z.write(header("TRAILER!!!", 0, 0, 0, 1, 0, 0))
    print(f"payload: {len(names)} fonts")


if __name__ == "__main__":
    main()
