#!/bin/sh
# Build the unsigned macOS installer: dist/Letterwell-<version>-macOS.pkg
#
#   installer/macos/build_pkg.sh [STAGE_DIR]
#
# STAGE_DIR is the folder that `python3 -I tools/dist.py stage` writes, by default
# build/dist/Letterwell-<version>. The pkg installs the static Letterwell TTFs and
# the companion fonts to /Library/Fonts for every user. It does not install the
# variable fonts, because the same family installed twice shows each style twice.
#
# The installer shows a welcome screen, the license screen (Letterwell OFL and the
# three companion licenses), and a readme screen. It needs pkgbuild and
# productbuild, which come with the Xcode command line tools.
set -eu

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
PYTHON=${PYTHON:-python3}
VERSION=${VERSION:-$("$PYTHON" -I "$ROOT/tools/dist.py" version)}
STAGE=${1:-"$ROOT/build/dist/Letterwell-$VERSION"}
IDENTIFIER=io.github.markpaik.letterwell-fonts
WORK="$ROOT/build/pkg"
OUT="$ROOT/dist/Letterwell-$VERSION-macOS.pkg"

if [ ! -d "$STAGE/static" ] || [ ! -d "$STAGE/companions" ]; then
  echo "error: $STAGE has no static/ or companions/ folder. Run 'make dist-stage' first." >&2
  exit 1
fi
LICENSE="$(dirname "$STAGE")/license.txt"
if [ ! -f "$LICENSE" ]; then
  echo "error: $LICENSE not found. Run 'make dist-stage' first." >&2
  exit 1
fi

rm -rf "$WORK"
mkdir -p "$WORK/root/Library/Fonts" "$WORK/resources" "$ROOT/dist"

# The payload: every static TTF and every companion TTF, flat in /Library/Fonts.
cp "$STAGE"/static/*.ttf "$WORK/root/Library/Fonts/"
cp "$STAGE"/companions/*/*.ttf "$WORK/root/Library/Fonts/"
chmod 644 "$WORK"/root/Library/Fonts/*.ttf
COUNT=$(ls "$WORK"/root/Library/Fonts/*.ttf | wc -l | tr -d ' ')
echo "payload: $COUNT fonts"

cp "$ROOT/installer/macos/resources/welcome.html" "$WORK/resources/"
cp "$ROOT/installer/macos/resources/readme.html" "$WORK/resources/"
cp "$LICENSE" "$WORK/resources/license.txt"

pkgbuild \
  --root "$WORK/root" \
  --install-location / \
  --identifier "$IDENTIFIER" \
  --version "$VERSION" \
  --ownership recommended \
  "$WORK/component.pkg"

# Replace the pkgbuild payload and bill of materials with clean ones (see
# payload.py): no "._" files, and the folder owners and modes that macOS uses.
pkgutil --expand "$WORK/component.pkg" "$WORK/component"
"$PYTHON" -I "$ROOT/installer/macos/payload.py" "$WORK/root/Library/Fonts" "$WORK/component/Payload"
mkbom "$WORK/root" "$WORK/raw.bom"
lsbom "$WORK/raw.bom" | awk -F '\t' 'BEGIN { OFS = "\t" }
  $1 ~ /(^|\/)\._/ { next }
  $1 == "./Library/Fonts" { print $1, "41775", "0/80"; next }
  NF == 3 { print $1, "40755", "0/0"; next }
  { $2 = "100644"; $3 = "0/0"; print }' > "$WORK/bom.txt"
mkbom -i "$WORK/bom.txt" "$WORK/component/Bom"
KBYTES=$(du -sk "$WORK/root" | cut -f1)
sed -i '' \
  -e "s/numberOfFiles=\"[0-9]*\"/numberOfFiles=\"$((COUNT + 3))\"/" \
  -e "s/installKBytes=\"[0-9]*\"/installKBytes=\"$KBYTES\"/" \
  "$WORK/component/PackageInfo"
pkgutil --flatten "$WORK/component" "$WORK/Letterwell-fonts.pkg"

cat > "$WORK/distribution.xml" <<EOF
<?xml version="1.0" encoding="utf-8"?>
<installer-gui-script minSpecVersion="2">
    <title>Letterwell $VERSION</title>
    <welcome file="welcome.html" mime-type="text/html"/>
    <license file="license.txt" mime-type="text/plain"/>
    <readme file="readme.html" mime-type="text/html"/>
    <options customize="never" require-scripts="false" hostArchitectures="x86_64,arm64"/>
    <domains enable_anywhere="false" enable_currentUserHome="false" enable_localSystem="true"/>
    <choices-outline>
        <line choice="default">
            <line choice="$IDENTIFIER"/>
        </line>
    </choices-outline>
    <choice id="default"/>
    <choice id="$IDENTIFIER" visible="false">
        <pkg-ref id="$IDENTIFIER"/>
    </choice>
    <pkg-ref id="$IDENTIFIER" version="$VERSION" onConclusion="none">Letterwell-fonts.pkg</pkg-ref>
</installer-gui-script>
EOF

rm -f "$OUT"
productbuild \
  --distribution "$WORK/distribution.xml" \
  --resources "$WORK/resources" \
  --package-path "$WORK" \
  "$OUT"

echo "wrote $OUT"
