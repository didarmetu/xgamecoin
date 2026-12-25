#!/usr/bin/env bash
set -euo pipefail

BUILD="${1:?Build directory required}"
STAGE="${2:?Staging directory required}"
QT="${3:?Qt SDK required}"
BOOST="${4:?Boost SDK required}"

ARCH="$(uname -m)"
OPENSSL="$(brew --prefix openssl@3)"
QR="$(brew --prefix qrencode)"

APP="$STAGE/XGamecoin.app"
FRAMEWORKS="$APP/Contents/Frameworks"

mkdir -p "$STAGE/bin" "$STAGE/lib"

ditto "$BUILD/XGamecoin-Qt.app" "$APP"
cp "$BUILD/xgamecoind" "$STAGE/bin/"

mkdir -p "$FRAMEWORKS"

# Bundle Qt frameworks and platform plugins.
"$QT/bin/macdeployqt" "$APP" \
    -always-overwrite \
    -verbose=2

# Bundle non-Qt runtime libraries.
for LIB in system filesystem program_options thread chrono atomic
do
    SOURCE="$BOOST/lib/libboost_${LIB}.dylib"

    test -f "$SOURCE"

    cp -L "$SOURCE" "$FRAMEWORKS/"
    cp -L "$SOURCE" "$STAGE/lib/"
done

for LIB in libssl.3.dylib libcrypto.3.dylib
do
    cp -L "$OPENSSL/lib/$LIB" "$FRAMEWORKS/"
    cp -L "$OPENSSL/lib/$LIB" "$STAGE/lib/"
done

cp -L "$QR/lib/libqrencode.4.dylib" "$FRAMEWORKS/"

chmod -R u+w "$STAGE"

# Record the exact source revision.
git rev-parse HEAD > "$STAGE/SOURCE_COMMIT.txt"

if [ -f COPYING ]; then
    cp COPYING "$STAGE/"
fi

# Record dependency versions.
{
    "$QT/bin/qmake" -v
    grep BOOST_LIB_VERSION "$BOOST/include/boost/version.hpp"
    brew list --versions openssl@3 qrencode
} > "$STAGE/DEPENDENCY_VERSIONS.txt"

echo "Native package staged for $ARCH"
