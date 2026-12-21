#!/usr/bin/env python3

import os
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()

def run(*args):
    return subprocess.check_output(
        args, text=True
    ).strip()

def macho(path):
    return (
        path.is_file()
        and not path.is_symlink()
        and "Mach-O" in run("file", "-b", str(path))
    )

def dependencies(path):
    lines = run("otool", "-L", str(path)).splitlines()
    return [
        line.strip().split(" (compatibility version")[0]
        for line in lines[1:]
        if " (compatibility version" in line
    ]

def rpaths(path):
    lines = run("otool", "-l", str(path)).splitlines()
    result = []

    for i, line in enumerate(lines):
        if line.strip() == "cmd LC_RPATH":
            for entry in lines[i + 1:i + 5]:
                entry = entry.strip()
                if entry.startswith("path "):
                    result.append(
                        entry[5:].split(" (offset")[0]
                    )
                    break

    return result

def system_library(path):
    return path.startswith((
        "/usr/lib/",
        "/System/Library/"
    ))

def change(*args):
    subprocess.check_call(
        ["install_name_tool", *map(str, args)]
    )

app = root / "XGamecoin.app"
frameworks = app / "Contents/Frameworks"
cli_lib = root / "lib"

binaries = sorted(
    p for p in root.rglob("*") if macho(p)
)

for binary in binaries:
    inside_app = app in binary.parents
    libdir = frameworks if inside_app else cli_lib

    binary.chmod(binary.stat().st_mode | 0o200)

    # Normalize dynamic library identities.
    if binary.suffix == ".dylib":
        change("-id", "@rpath/" + binary.name, binary)

    identities = run("otool", "-D", str(binary)).splitlines()[1:]

    for dep in dependencies(binary):
        if dep in identities:
            continue

        if system_library(dep):
            continue

        if ".framework/" in dep:
            framework = dep.split(".framework/")[0]
            framework = framework.split("/")[-1] + ".framework"
            suffix = dep.split(".framework/", 1)[1]
            target = frameworks / framework / suffix
        else:
            target = libdir / Path(dep).name

        if not target.is_file():
            raise SystemExit(
                f"Missing dependency: {binary}: {dep}"
            )

        relative = os.path.relpath(
            target, binary.parent
        )

        replacement = "@loader_path/" + relative

        if dep != replacement:
            change("-change", dep, replacement, binary)

    # All bundled references now use loader-relative paths.
    for rpath in rpaths(binary):
        change("-delete_rpath", rpath, binary)

# Audit normalized dependencies.
for binary in binaries:
    identities = run("otool", "-D", str(binary)).splitlines()[1:]

    for dep in dependencies(binary):
        if dep in identities:
            continue

        if system_library(dep):
            continue

        if dep.startswith("@loader_path/"):
            target = binary.parent / dep[len("@loader_path/"):]

            if not target.resolve().is_file():
                raise SystemExit(
                    f"Unresolved dependency: {binary}: {dep}"
                )

            if root not in target.resolve().parents:
                raise SystemExit(
                    f"Dependency escapes package: {dep}"
                )

        elif dep.startswith("@rpath/"):
            # A dylib's own install identity is not a load dependency.
            ids = run("otool", "-D", str(binary)).splitlines()[1:]
            if dep not in ids:
                raise SystemExit(
                    f"Unresolved rpath: {binary}: {dep}"
                )
        else:
            raise SystemExit(
                f"External dependency: {binary}: {dep}"
            )

print(f"PASS: Audited {len(binaries)} Mach-O files.")
