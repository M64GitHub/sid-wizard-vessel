#!/bin/sh
# Pack a release: dist/sid-wizard-vessel-live-VERSION.zip with the editor .prg files, the disks and a plain-text
# README. Run after a successful build (cd sources && make).  Usage: tools/package.sh VERSION   (e.g. 1.1.0)
set -e
cd "$(dirname "$0")/.."
VERSION=${1:?usage: tools/package.sh VERSION}
NAME=sid-wizard-vessel-live-$VERSION
rm -rf "dist/$NAME" "dist/$NAME.zip"
mkdir -p "dist/$NAME"
cp application/SID-Wizard-Vessel-1.8.prg application/SID-Wizard-Vessel-1.8-KERNALload.prg \
   application/SID-Wizard-Vessel-1.8-disk1.d64 application/SID-Wizard-Vessel-1.8-disk2.d64 \
   application/SID-Wizard-Vessel-instruments.d64 "dist/$NAME/"
sed "s/@VERSION@/$VERSION/g" docs/release-readme.txt > "dist/$NAME/README.txt"
(cd dist && zip -q -r "$NAME.zip" "$NAME")
ls -l "dist/$NAME.zip"
