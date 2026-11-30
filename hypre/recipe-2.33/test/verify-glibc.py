"""Check a built Linux HYPRE archive's ELF imports and Conda dependency."""

import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from conda.models.match_spec import MatchSpec
from conda_package_handling.api import extract


BASELINE = (2, 28)


def verify(archive):
    with TemporaryDirectory() as directory:
        extract(archive, dest_dir=directory)
        package = Path(directory)
        index = json.loads((package / "info/index.json").read_text())
        symbols = subprocess.check_output(
            ["readelf", "--dyn-syms", "--wide", package / "lib/libHYPRE.so"],
            text=True,
        )

    imports = re.findall(r"\bUND\s+(\S+)@GLIBC_([\d.]+)\b", symbols)
    if not imports:
        print(f"{archive}: no versioned GLIBC imports found", file=sys.stderr)
        return False

    symbol, version = max(imports, key=lambda entry: tuple(map(int, entry[1].split("."))))
    dependencies = [MatchSpec(dependency) for dependency in index["depends"]]
    glibc = [spec.get_raw_value("version") for spec in dependencies if spec.name == "__glibc"]
    baseline = ".".join(map(str, BASELINE))
    expected = f">={baseline},<3.0.a0"
    print(f"{archive}: highest import {symbol}@GLIBC_{version}, __glibc {glibc}")
    compatible = tuple(map(int, version.split("."))) <= BASELINE and glibc == [expected]
    if not compatible:
        print(f"Expected ELF imports through GLIBC_{baseline} and __glibc {expected}", file=sys.stderr)
    return compatible


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: verify-glibc.py ARCHIVE [ARCHIVE ...]")
    results = [verify(archive) for archive in sys.argv[1:]]
    sys.exit(0 if all(results) else 1)
