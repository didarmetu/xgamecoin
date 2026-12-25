#!/usr/bin/env bash
set -euo pipefail

PREFIX="${1:?Boost installation prefix required}"
VERSION="1.82.0"
ARCHIVE="boost_1_82_0.tar.bz2"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

cd "$WORK"

echo "Building Boost $VERSION"
echo "Architecture: $(uname -m)"
echo "Installation prefix: $PREFIX"

curl --fail --location --retry 3 \
  --output "$ARCHIVE" \
  "https://archives.boost.io/release/$VERSION/source/$ARCHIVE"

# Verify against the official Boost release metadata.
curl --fail --location --retry 3 \
  --output "$ARCHIVE.json" \
  "https://archives.boost.io/release/$VERSION/source/$ARCHIVE.json"

python3 - "$ARCHIVE" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

archive = Path(sys.argv[1])
metadata = json.loads(
    Path(str(archive) + ".json").read_text()
)

expected = metadata["sha256"].lower()
actual = hashlib.sha256(archive.read_bytes()).hexdigest()

if actual != expected:
    raise SystemExit("Boost SHA-256 verification failed")

print("Boost SHA-256:", actual)
PY

tar -xjf "$ARCHIVE"

cd boost_1_82_0

./bootstrap.sh \
  --prefix="$PREFIX" \
  --with-toolset=clang \
  --without-icu \
  --with-libraries=atomic,chrono,filesystem,program_options,system,thread,test

JOBS="$(sysctl -n hw.logicalcpu)"

./b2 \
  -j"$JOBS" \
  toolset=clang \
  variant=release \
  threading=multi \
  link=shared \
  runtime-link=shared \
  cxxstd=17 \
  address-model=64 \
  --layout=system \
  --prefix="$PREFIX" \
  install

test -f "$PREFIX/include/boost/version.hpp"

for library in atomic chrono filesystem program_options system thread unit_test_framework
do
    test -f "$PREFIX/lib/libboost_${library}.dylib"
    lipo "$PREFIX/lib/libboost_${library}.dylib" \
      -verify_arch "$(uname -m)"
done

echo "Boost installation completed."
