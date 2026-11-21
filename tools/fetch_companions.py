"""Download the full companion fonts for the desktop installers and the release ZIP.

The web stylesheet uses subsets of three companion fonts (see tools/companions.py).
Desktop apps need the full fonts. This script downloads each one, unmodified, from
its official source at a pinned version, and checks every file against a pinned
SHA-256 before it writes anything.

  LXGW WenKai GB Medium    github.com/lxgw/LxgwWenkaiGB, release v1.530
  Klee One SemiBold        github.com/google/fonts, ofl/kleeone at a pinned commit
  Noto Naskh Arabic        github.com/notofonts/arabic, release NotoNaskhArabic-v2.021
                           (hinted static Regular and Bold from the release ZIP)

Each font keeps its own file name and its own font names, and goes in its own folder
next to its own OFL.txt. The files are byte-for-byte the upstream files, so they are
the "Original Version" in OFL terms, and the Reserved Font Name rule (OFL condition 3,
which covers Modified Versions only) does not apply. Do not rename, subset, or convert
these files.

The binaries are not committed. Run this before `make dist`:

  python3 -I tools/fetch_companions.py [OUT_DIR]

OUT_DIR defaults to build/companions. Downloads are cached in OUT_DIR/.cache, so a
second run does not download again. The script uses only the Python standard library.
"""
import hashlib
import io
import os
import shutil
import sys
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LXGW_TAG = "v1.530"
GF_COMMIT = "130fcfb0ff422fec96b335616b2ca99f91914792"
NASKH_TAG = "NotoNaskhArabic-v2.021"

# Each download: (cache name, URL, SHA-256 of the downloaded file).
DOWNLOADS = {
    "LXGWWenKaiGB-Medium.ttf": (
        f"https://github.com/lxgw/LxgwWenkaiGB/releases/download/{LXGW_TAG}/LXGWWenKaiGB-Medium.ttf",
        "6d30174e433f33c582f6dc2e221aea0d53ca70f2f6ee12929bb60577bb24cc73"),
    "LXGWWenKaiGB-OFL.txt": (
        f"https://raw.githubusercontent.com/lxgw/LxgwWenkaiGB/{LXGW_TAG}/OFL.txt",
        "a8aa32c38a3402ba4e40fb6d39c913300dd4a0336290dce5c14e3a2f9308d092"),
    "KleeOne-SemiBold.ttf": (
        f"https://raw.githubusercontent.com/google/fonts/{GF_COMMIT}/ofl/kleeone/KleeOne-SemiBold.ttf",
        "b031ec426c23ca1143ef1f7d58bee7a79efe119ed654152f121c922202b303fd"),
    "KleeOne-OFL.txt": (
        f"https://raw.githubusercontent.com/google/fonts/{GF_COMMIT}/ofl/kleeone/OFL.txt",
        "e376b0df8e8a2345a9533db6f0a5333a1107975569ad9d1973a7ee557161ca38"),
    f"{NASKH_TAG}.zip": (
        f"https://github.com/notofonts/arabic/releases/download/{NASKH_TAG}/{NASKH_TAG}.zip",
        "6c050ab9bd087d69b733c505a7576e60c528c2f33cd7b91005a5bd7da4514032"),
}

# Files taken out of a downloaded ZIP: (ZIP cache name, member path, SHA-256).
MEMBERS = {
    "NotoNaskhArabic-Regular.ttf": (
        f"{NASKH_TAG}.zip", "NotoNaskhArabic/hinted/ttf/NotoNaskhArabic-Regular.ttf",
        "6f0a92031367b2f5a2078fe9d24f3433122b61a0bad57c423aad8f3c39aa2e6e"),
    "NotoNaskhArabic-Bold.ttf": (
        f"{NASKH_TAG}.zip", "NotoNaskhArabic/hinted/ttf/NotoNaskhArabic-Bold.ttf",
        "04017b0ccdd1156dcde3bc386734c1b03165261762f16a025c8afc9088ae76e9"),
    "NotoNaskhArabic-OFL.txt": (
        f"{NASKH_TAG}.zip", "OFL.txt",
        "a7a5a25eb188bf1cd96982030d53e23c33485c69b1044a562254226857ee13af"),
}

# Output layout: folder name -> [(output file name, source)]. A source is a key of
# DOWNLOADS or MEMBERS.
LAYOUT = {
    "LXGW WenKai GB": [
        ("LXGWWenKaiGB-Medium.ttf", "LXGWWenKaiGB-Medium.ttf"),
        ("OFL.txt", "LXGWWenKaiGB-OFL.txt"),
    ],
    "Klee One": [
        ("KleeOne-SemiBold.ttf", "KleeOne-SemiBold.ttf"),
        ("OFL.txt", "KleeOne-OFL.txt"),
    ],
    "Noto Naskh Arabic": [
        ("NotoNaskhArabic-Regular.ttf", "NotoNaskhArabic-Regular.ttf"),
        ("NotoNaskhArabic-Bold.ttf", "NotoNaskhArabic-Bold.ttf"),
        ("OFL.txt", "NotoNaskhArabic-OFL.txt"),
    ],
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def check(name, data, want):
    got = sha256(data)
    if got != want:
        sys.exit(f"SHA-256 mismatch for {name}\n  want {want}\n  got  {got}")


def fetch(cache, name):
    url, want = DOWNLOADS[name]
    path = os.path.join(cache, name)
    if os.path.exists(path):
        with open(path, "rb") as f:
            data = f.read()
        if sha256(data) == want:
            return data
        os.remove(path)
    print(f"download {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "letterwell-fetch-companions"})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = r.read()
    check(name, data, want)
    with open(path + ".part", "wb") as f:
        f.write(data)
    os.replace(path + ".part", path)
    return data


def source(cache, name):
    if name in DOWNLOADS:
        return fetch(cache, name)
    zname, member, want = MEMBERS[name]
    with zipfile.ZipFile(io.BytesIO(fetch(cache, zname))) as z:
        data = z.read(member)
    check(f"{zname}:{member}", data, want)
    return data


def main():
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1
                          else os.path.join(ROOT, "build", "companions"))
    cache = os.path.join(out, ".cache")
    os.makedirs(cache, exist_ok=True)
    for folder, files in LAYOUT.items():
        d = os.path.join(out, folder)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        for fname, src in files:
            data = source(cache, src)
            with open(os.path.join(d, fname), "wb") as f:
                f.write(data)
            print(f"ok  {sha256(data)}  {folder}/{fname}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
