#!/bin/sh
# Build exomizer 2.0.9, the version SID-Wizard-Vessel needs (2.0.7..2.0.9; 3.x breaks the splash, 2.0.10+ isn't
# byte-identical). See docs/building.md.  Usage: tools/build-exomizer.sh [DESTDIR]   (default: ~/.local/bin)
set -e
DEST=${1:-$HOME/.local/bin}
if [ -x "$DEST/exomizer" ] && "$DEST/exomizer" -v 2>&1 | grep -q 'Exomizer v2\.0\.9'; then
  echo "exomizer 2.0.9 already in $DEST"; exit 0
fi
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
git -c advice.detachedHead=false clone -q --depth 1 --branch 2.0.9 https://bitbucket.org/magli143/exomizer.git "$TMP/exomizer"
case "$(uname)" in
  Darwin) EXTRA=-D_DARWIN_C_SOURCE ;;        # strdup & co. for the C89 sources on macOS
  *)      EXTRA=-D_XOPEN_SOURCE=500 ;;
esac
make -s -C "$TMP/exomizer/src" exomizer CFLAGS="--std=c89 -O2 $EXTRA -w" >/dev/null 2>&1
mkdir -p "$DEST"
cp "$TMP/exomizer/src/exomizer" "$DEST/"
"$DEST/exomizer" -v 2>&1 | grep 'Exomizer v'
echo "installed: $DEST/exomizer"
