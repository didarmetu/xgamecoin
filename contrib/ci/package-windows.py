#!/usr/bin/env python3

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

build = Path(sys.argv[1]).resolve()
package = Path(sys.argv[2]).resolve()
prefix = Path(
    subprocess.check_output(
        ["cygpath", "-m", "/ucrt64"],
        text=True
    ).strip()
)

runtime = prefix / "bin"

package.mkdir(parents=True, exist_ok=False)

def run(*args):
    return subprocess.check_output(
        args,
        text=True,
        stderr=subprocess.STDOUT
    ).strip()

# Copy compiled applications.
for name in ("xgamecoind.exe", "xgamecoin-qt.exe"):
    shutil.copy2(build / name, package / name)

# Deploy Qt libraries and plugins.
deploy = shutil.which("windeployqt")

if not deploy:
    deploy = shutil.which("windeployqt-qt5")

if not deploy:
    raise RuntimeError("windeployqt not found")

subprocess.check_call([
    deploy,
    "--release",
    "--no-angle",
    "--no-translations",
    str(package / "xgamecoin-qt.exe")
])

# Verify the Windows Qt platform plugin.
if not (package / "platforms/qwindows.dll").is_file():
    raise RuntimeError("Missing Qt Windows platform plugin")

# Locate UCRT64 runtime DLLs.
available = {
    p.name.lower(): p
    for p in runtime.iterdir()
    if p.is_file() and p.suffix.lower() == ".dll"
}

system_root = Path(
    run("cygpath", "-m", os.environ["SYSTEMROOT"])
)

system32 = system_root / "System32"

system_dlls = {
    p.name.lower()
    for p in system32.iterdir()
    if p.suffix.lower() == ".dll"
}

def system_library(name):
    name = name.lower()

    return (
        name.startswith(("api-ms-win-", "ext-ms-win-"))
        or name in system_dlls
    )

def imports(binary):
    output = run("objdump", "-p", str(binary))

    return re.findall(
        r"DLL Name:\s*(\S+)",
        output,
        re.IGNORECASE
    )

def verify_architecture(binary):
    output = run("objdump", "-f", str(binary))

    if "pei-x86-64" not in output:
        raise RuntimeError(
            f"Incorrect architecture: {binary}"
        )

# Recursively collect runtime DLLs.
queue = [
    p for p in package.rglob("*")
    if p.is_file()
    and p.suffix.lower() in (".exe", ".dll")
]

processed = set()

while queue:
    binary = queue.pop(0)

    if binary in processed:
        continue

    processed.add(binary)
    verify_architecture(binary)

    for name in imports(binary):
        key = name.lower()

        if key == "msys-2.0.dll":
            raise RuntimeError(
                f"Unexpected MSYS runtime: {binary}"
            )

        if system_library(key):
            continue

        destination = package / name

        if destination.is_file():
            continue

        source = available.get(key)

        if source is None:
            raise RuntimeError(
                f"Missing DLL: {binary}: {name}"
            )

        shutil.copy2(source, destination)
        queue.append(destination)

        print(f"Bundled: {name}")

# Configure portable Qt plugin discovery.
(package / "qt.conf").write_text(
    "[Paths]\n"
    "Prefix=.\n"
    "Plugins=.\n"
)

# Audit all packaged executables and DLLs.
report = []

packaged_dlls = {
    p.name.lower()
    for p in package.iterdir()
    if p.suffix.lower() == ".dll"
}

for binary in sorted(processed):
    verify_architecture(binary)

    report.append(
        f"===== {binary.relative_to(package)} ====="
    )

    for name in imports(binary):
        report.append(name)

        if (
            not system_library(name)
            and name.lower() not in packaged_dlls
        ):
            raise RuntimeError(
                f"Unresolved DLL: {binary}: {name}"
            )

    report.append("")

(package / "runtime-libraries.txt").write_text(
    "\n".join(report)
)

# Collect available dependency licenses.
licenses = package / "licenses"
licenses.mkdir(exist_ok=True)

license_root = prefix / "share/licenses"

if license_root.is_dir():
    for directory in license_root.iterdir():
        if directory.is_dir():
            shutil.copytree(
                directory,
                licenses / directory.name,
                dirs_exist_ok=True
            )

# Include source revision and project license.
(package / "SOURCE_COMMIT.txt").write_text(
    run("git", "rev-parse", "HEAD") + "\n"
)

shutil.copy2("COPYING", package / "COPYING")

(package / "README.txt").write_text(
    "XGameCoin 1.1.0 for Windows 11 x86_64\n"
    "====================================\n\n"
    "Extract the entire ZIP archive before running.\n\n"
    "Graphical wallet: xgamecoin-qt.exe\n"
    "Daemon: xgamecoind.exe\n\n"
    "Keep the DLLs and plugin directories together.\n"
    "MSYS2 and Qt development tools are not required.\n\n"
    "Back up your existing wallet before upgrading.\n"
)

print(f"PASS: Audited {len(processed)} PE binaries.")
print("Windows standalone package created.")
