#!/usr/bin/env python3

import shutil
import subprocess
import sys
from pathlib import Path

arm = Path(sys.argv[1]).resolve()
intel = Path(sys.argv[2]).resolve()
output = Path(sys.argv[3]).resolve()

def run(*args):
    return subprocess.check_output(
        args, text=True
    ).strip()

def inventory(root):
    return {
        p.relative_to(root)
        for p in root.rglob("*")
        if p.is_file()
        and not p.is_symlink()
        and "Mach-O" in run("file", "-b", str(p))
    }

arm_commit = (arm / "SOURCE_COMMIT.txt").read_text()
intel_commit = (intel / "SOURCE_COMMIT.txt").read_text()

if arm_commit != intel_commit:
    raise SystemExit("Architecture source commits differ")

arm_files = inventory(arm)
intel_files = inventory(intel)

if arm_files != intel_files:
    print("ARM64 only:", sorted(arm_files - intel_files))
    print("Intel only:", sorted(intel_files - arm_files))
    raise SystemExit("Architecture runtime inventories differ")

shutil.copytree(arm, output, symlinks=True)

for relative in sorted(arm_files):
    destination = output / relative
    temporary = destination.with_name(
        destination.name + ".universal"
    )

    subprocess.check_call([
        "lipo", "-create",
        str(arm / relative),
        str(intel / relative),
        "-output", str(temporary)
    ])

    temporary.chmod(destination.stat().st_mode)
    temporary.replace(destination)

    subprocess.check_call([
        "lipo", str(destination),
        "-verify_arch", "arm64", "x86_64"
    ])

print(f"PASS: Merged {len(arm_files)} Universal binaries.")
