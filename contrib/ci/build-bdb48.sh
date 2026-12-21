#!/usr/bin/env bash
set -euo pipefail

PREFIX="${1:?Berkeley DB installation prefix required}"
WORK="$(mktemp -d)"

cd "$WORK"

curl --fail --location --retry 3 \
  --output db-4.8.30.NC.tar.gz \
  https://download.oracle.com/berkeley-db/db-4.8.30.NC.tar.gz

python3 - <<'CHECKSUM'
import hashlib
from pathlib import Path

archive = Path("db-4.8.30.NC.tar.gz")
expected = "12edc0df75bf9abd7f82f821795bcee50f42cb2e5f76a6a281b85732798364ef"
actual = hashlib.sha256(archive.read_bytes()).hexdigest()

if actual != expected:
    raise SystemExit("Berkeley DB SHA-256 verification failed")

print(f"{archive}: SHA-256 OK")
CHECKSUM

tar -xzf db-4.8.30.NC.tar.gz
cd db-4.8.30.NC

# Oracle source archives contain read-only files.
chmod -R u+rwX .

python3 - <<'PY'
from pathlib import Path

p = Path("dbinc/atomic.h")
p.write_text(p.read_text().replace(
    "__atomic_compare_exchange",
    "__atomic_compare_exchange_db"
))

for name in [
    "dbinc/atomic.h",
    "mp/mp_region.c",
    "mp/mp_mvcc.c",
    "mp/mp_fget.c",
    "mutex/mut_method.c",
    "mutex/mut_tas.c"
]:
    p = Path(name)
    p.write_text(p.read_text().replace(
        "atomic_init", "atomic_init_db"
    ))
PY

cd build_unix

# Enable native MinGW support for Windows builds.
BDB_PLATFORM_FLAGS=()

COMPILER_TARGET="$("${CC:-gcc}" -dumpmachine)"

case "$COMPILER_TARGET" in
    *mingw*)
        BDB_PLATFORM_FLAGS+=(--enable-mingw)
        ;;
esac

echo "Berkeley DB platform: $(uname -s)"
echo "Compiler target: $COMPILER_TARGET"
echo "Berkeley DB platform flags: ${BDB_PLATFORM_FLAGS[*]}"

CFLAGS="-O2 -Wno-error=implicit-function-declaration" \
CXXFLAGS="-O2" \
../dist/configure \
  --prefix="$PREFIX" \
  --enable-cxx \
  --disable-shared \
  --enable-static \
  --with-pic \
  --disable-replication \
  "${BDB_PLATFORM_FLAGS[@]}"

JOBS="$(getconf _NPROCESSORS_ONLN)"

make -j"$JOBS"
make install

test -f "$PREFIX/include/db_cxx.h"
test -f "$PREFIX/lib/libdb_cxx-4.8.a"

echo "Berkeley DB 4.8 build completed."
