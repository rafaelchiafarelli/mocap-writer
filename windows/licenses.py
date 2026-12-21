"""Copy the licences of what the program folder carries (build.sh).

    python licenses.py <folder>

One file per licence text of each installed library, and Python's own.
"""

import shutil
import sys
from importlib import metadata
from pathlib import Path

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

NAMES = ("licen", "copying", "notice", "authors")
# only used to build or to test
NOT_SHIPPED = ("pip", "pytest", "pluggy", "iniconfig", "setuptools")

for dist in metadata.distributions():
    name = dist.metadata["Name"]

    if name.lower() in NOT_SHIPPED:
        continue

    found = 0

    for f in dist.files or []:
        if ".dist-info" in f.parts[0] and any(n in f.name.lower() for n in NAMES):
            shutil.copyfile(dist.locate_file(f), out / f"{name}-{found}-{f.name}")
            found += 1

    if not found:
        (out / f"{name}.txt").write_text(
            "%s %s\n%s\n%s\n" % (
                name, dist.version,
                dist.metadata.get("License-Expression") or dist.metadata.get("License") or "",
                dist.metadata.get("Home-page") or "",
            ),
            encoding="utf-8",
        )

shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", out / "Python-LICENSE.txt")
