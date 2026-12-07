#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Build dist/sleepwatch_<version>_all.deb using only dpkg-deb (no debhelper
# needed). For the standard Debian way, install debhelper and run:
#     dpkg-buildpackage -us -uc -b
# Both use the same Makefile install step and debian/ metadata.
set -eu
cd "$(dirname "$0")"

PKG=sleepwatch
VERSION=$(sed -n '1s/^[^(]*(\([^)]*\)).*/\1/p' debian/changelog)
STAGE=build/$PKG
OUT=dist/${PKG}_${VERSION}_all.deb

rm -rf build
mkdir -p "$STAGE/DEBIAN" dist

# 1. install the files, exactly as debian/rules does
make --no-print-directory install DESTDIR="$PWD/$STAGE" PREFIX=/usr >/dev/null

# 2. Debian documentation conventions
DOC=$STAGE/usr/share/doc/$PKG
install -Dm644 debian/copyright "$DOC/copyright"
gzip -9n -c debian/changelog > "$DOC/changelog.gz"
gzip -9n "$STAGE/usr/share/man/man1/sleepwatch.1"

# 3. control file: the binary stanza of debian/control, filled in
SIZE=$(du -sk --exclude=DEBIAN "$STAGE" | cut -f1)
awk '/^Package:/{p=1} p' debian/control \
  | sed -e 's/^Depends: \${misc:Depends},$/Depends:/' \
  | awk -v v="$VERSION" -v s="$SIZE" -v m="$(sed -n 's/^Maintainer: //p' debian/control)" \
        -v h="$(sed -n 's/^Homepage: //p' debian/control)" '
      /^Package:/ {print; print "Version: " v; print "Maintainer: " m;
                   print "Installed-Size: " s; print "Section: utils";
                   print "Priority: optional"; print "Homepage: " h; next}
      {print}' > "$STAGE/DEBIAN/control"
# join the multi-line Depends/Recommends fields into single lines
python3 -I - "$STAGE/DEBIAN/control" <<'EOF'
import re, sys
p = sys.argv[1]
text = open(p).read()
# fold only the relationship fields; Description lines must stay as they are
text = re.sub(r"^(Depends|Recommends|Suggests):[^\n]*(?:\n[ \t]+[^\n]*)*",
              lambda m: m.group(1) + ": " + " ".join(m.group(0).split(":", 1)[1].split()),
              text, flags=re.M)
open(p, "w").write(text)
EOF

# 4. checksums and permissions
(cd "$STAGE" && find usr -type f -print0 | sort -z | xargs -0 md5sum) > "$STAGE/DEBIAN/md5sums"
find "$STAGE" -type d -exec chmod 755 {} +
find "$STAGE/usr" -type f -exec chmod 644 {} +
chmod 755 "$STAGE/usr/bin/sleepwatch"
chmod 644 "$STAGE/DEBIAN/control" "$STAGE/DEBIAN/md5sums"

# 5. build
dpkg-deb --root-owner-group -Zxz --build "$STAGE" "$OUT" >/dev/null
echo "Built $OUT"
if command -v lintian >/dev/null; then
    echo "Checking with lintian..."
    lintian --info "$OUT" || true
fi
