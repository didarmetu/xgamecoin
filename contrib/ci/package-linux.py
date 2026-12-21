#!/usr/bin/env python3

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

build = Path(sys.argv[1]).resolve()
package = Path(sys.argv[2]).resolve()

bin_dir = package / "bin"
lib_dir = package / "lib"
plugin_dir = package / "plugins"

for directory in (bin_dir, lib_dir, plugin_dir):
    directory.mkdir(parents=True, exist_ok=True)

env = os.environ.copy()
env.pop("LD_LIBRARY_PATH", None)
env.pop("LD_PRELOAD", None)

def run(*args):
    return subprocess.check_output(
        args, text=True, env=env,
        stderr=subprocess.STDOUT
    ).strip()

def native_library(name):
    # Graphics libraries must match the host graphics drivers.
    if name.startswith((
        "libGL.so.",
        "libGLX.so.",
        "libEGL.so.",
        "libGLdispatch.so.",
        "libOpenGL.so.",
        "libGLX_mesa.so.",
        "libEGL_mesa.so.",
        "libdrm.so.",
        "libgbm.so.",
        "libX11.so.",
        "libX11-xcb.so.",
        "libXext.so.",
        "libXau.so.",
        "libXdmcp.so.",
        "libxcb.so.",
        "libbsd.so.",
        "libmd.so."
    )):
        return True

    return bool(re.match(
        r"^(ld-linux.*|lib(c|m|pthread|dl|rt|resolv|util|"
        r"anl|BrokenLocale|nss_.*)\.so(\..*)?)$",
        name
    ))

def dependencies(binary):
    output = run("ldd", str(binary))

    if "not found" in output:
        raise RuntimeError(
            f"Missing dependency for {binary}\n{output}"
        )

    for line in output.splitlines():
        match = re.match(
            r"\s*(\S+)\s+=>\s+(/\S+)", line
        )

        if match:
            yield match.group(1), Path(match.group(2))

# Copy the compiled executables.
for name in ("xgamecoind", "xgamecoin-qt"):
    shutil.copy2(build / name, bin_dir / name)

# Locate the installed Qt plugin directory.
qt_plugins = Path(
    run("qmake", "-query", "QT_INSTALL_PLUGINS")
)

# Include desktop and headless platform plugins.
for category in (
    "platforms",
    "imageformats",
    "xcbglintegrations",
    "platformthemes"
):
    source = qt_plugins / category

    if source.is_dir():
        shutil.copytree(
            source,
            plugin_dir / category,
            dirs_exist_ok=True
        )

for name in ("libqxcb.so", "libqoffscreen.so"):
    if not (plugin_dir / "platforms" / name).is_file():
        raise RuntimeError(f"Missing Qt plugin: {name}")

# Collect transitive dependencies.
queue = list(bin_dir.iterdir())

queue.extend(
    p for p in plugin_dir.rglob("*.so")
    if p.is_file()
)

processed = set()
sources = {}

while queue:
    binary = queue.pop(0)

    if binary in processed:
        continue

    processed.add(binary)

    for name, source in dependencies(binary):
        if native_library(name):
            continue

        destination = lib_dir / name

        if destination.exists():
            if sources.get(name) != source.resolve():
                raise RuntimeError(
                    f"Conflicting runtime library: {name}"
                )
            continue

        shutil.copy2(source.resolve(), destination)
        sources[name] = source.resolve()
        queue.append(destination)

        print(f"Bundled: {name} <- {source}")

# Configure relative runtime paths.
for binary in processed:
    relative = os.path.relpath(lib_dir, binary.parent)

    rpath = "$ORIGIN"

    if relative != ".":
        rpath += "/" + relative

    subprocess.check_call([
        "patchelf",
        "--set-rpath",
        rpath,
        str(binary)
    ])

# Configure portable Qt plugin discovery.
(bin_dir / "qt.conf").write_text(
    "[Paths]\n"
    "Prefix=..\n"
    "Plugins=plugins\n"
)

# Create convenient top-level launchers.
for name in ("xgamecoind", "xgamecoin-qt"):
    launcher = package / name

    launcher.write_text(
        "#!/usr/bin/env bash\n"
        "set -e\n"
        'ROOT="$(cd "$(dirname "$0")" && pwd)"\n'
        f'exec "$ROOT/bin/{name}" "$@"\n'
    )

    launcher.chmod(0o755)

# Include dependency copyright notices.
license_dir = package / "licenses"
license_dir.mkdir(exist_ok=True)

for name, source in sorted(sources.items()):
    for candidate in (source, Path("/usr/lib/x86_64-linux-gnu") / name):
        result = subprocess.run(
            ["dpkg-query", "-S", str(candidate)],
            capture_output=True, text=True
        )

        if result.returncode != 0:
            continue

        owner = result.stdout.split(": ", 1)[0]
        owner = owner.split(":")[0]

        copyright_file = (
            Path("/usr/share/doc") / owner / "copyright"
        )

        if copyright_file.is_file():
            shutil.copy2(
                copyright_file,
                license_dir / (owner + ".txt")
            )
            break

# Record source revision.
(package / "SOURCE_COMMIT.txt").write_text(
    run("git", "rev-parse", "HEAD") + "\n"
)

shutil.copy2("COPYING", package / "COPYING")

# Audit every packaged ELF object.
report = []

for binary in sorted(processed):
    output = run("ldd", str(binary))

    report.append(
        f"===== {binary.relative_to(package)} =====\n"
        + output + "\n"
    )

    if "not found" in output:
        raise RuntimeError(f"Unresolved library: {binary}")

    for name, source in dependencies(binary):
        if native_library(name):
            continue

        if package not in source.resolve().parents:
            raise RuntimeError(
                f"External runtime dependency: "
                f"{binary}: {name}: {source}"
            )

(package / "runtime-libraries.txt").write_text(
    "\n".join(report)
)

(package / "README.txt").write_text(
    "XGameCoin 1.1.0 for Ubuntu x86_64\n"
    "=================================\n\n"
    "Extract the complete archive before running.\n\n"
    "Graphical wallet: ./xgamecoin-qt\n"
    "Daemon:           ./xgamecoind\n\n"
    "Keep the bin, lib and plugins directories together.\n"
    "A compatible Ubuntu desktop and graphics drivers "
    "are required for the graphical wallet.\n\n"
    "Back up your existing wallet before upgrading.\n"
)

print(f"PASS: Packaged {len(sources)} runtime libraries.")
print(f"PASS: Audited {len(processed)} ELF objects.")
