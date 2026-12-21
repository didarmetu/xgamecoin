#!/usr/bin/env bash
set -euo pipefail

PREFIX="${1:?Qt installation prefix required}"
VERSION="5.15.16"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

cd "$WORK"

BASE_URL="https://download.qt.io/archive/qt/5.15/$VERSION/submodules"

for module in qtbase qttools
do
    ARCHIVE="${module}-everywhere-opensource-src-${VERSION}.tar.xz"

    curl --fail --location --retry 3 \
        --output "$ARCHIVE" \
        "$BASE_URL/$ARCHIVE"

    case "$module" in
        qtbase)
            EXPECTED="b04815058c18058b6ba837206756a2c87d1391f07a0dcb0dd314f970fd041592"
            ;;
        qttools)
            EXPECTED="1cab11887faca54af59f4995ee435c9ad98d194e9e6889c846692c8b6815fc1c"
            ;;
        *)
            exit 1
            ;;
    esac

    printf '%s  %s\n' "$EXPECTED" "$ARCHIVE" |
        shasum -a 256 -c -

    tar -xf "$ARCHIVE"
done

export MACOSX_DEPLOYMENT_TARGET=12.0

JOBS="$(sysctl -n hw.logicalcpu)"

echo "Building Qt $VERSION"
echo "Architecture: $(uname -m)"
echo "Parallel jobs: $JOBS"

cd "$WORK/qtbase-everywhere-src-$VERSION"

# Modern macOS SDKs no longer provide the legacy fp.h header.
python3 - <<'PNG_PATCH'
from pathlib import Path
import re

p = Path("src/3rdparty/libpng/pngpriv.h")
s = p.read_text()

s, count = re.subn(
    r'(#\s*include\s*)<fp\.h>',
    r'\1<math.h>',
    s
)

if count != 1:
    raise SystemExit("Unexpected libpng floating-point header layout")

p.write_text(s)
print("Patched bundled libpng for modern macOS SDKs.")
PNG_PATCH


./configure \
    QMAKE_MACOSX_DEPLOYMENT_TARGET=12.0 \
    -prefix "$PREFIX" \
    -opensource \
    -confirm-license \
    -release \
    -shared \
    -nomake examples \
    -nomake tests \
    -no-dbus \
    -no-icu \
    -no-openssl \
    -no-glib \
    -no-feature-vulkan \
    -qt-zlib \
    -qt-libpng \
    -qt-libjpeg \
    -qt-freetype \
    -qt-harfbuzz \
    -qt-pcre

make -j"$JOBS"
make install

cd "$WORK/qttools-everywhere-src-$VERSION"

"$PREFIX/bin/qmake" \
    "QT_BUILD_PARTS=libs tools"

make -j"$JOBS"
make install

for tool in qmake moc uic rcc lrelease macdeployqt
do
    test -x "$PREFIX/bin/$tool"
done

for module in QtCore QtGui QtWidgets QtNetwork
do
    lipo "$PREFIX/lib/$module.framework/$module" \
        -verify_arch "$(uname -m)"
done

test -f "$PREFIX/lib/cmake/Qt5LinguistTools/Qt5LinguistToolsConfig.cmake"

"$PREFIX/bin/qmake" -v

echo "Minimal Qt installation completed."
