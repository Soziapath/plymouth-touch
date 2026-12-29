"""Rebase only the package's self reference. Dependency paths stay pinned."""
import os
from pathlib import Path
import sys

old, new = map(Path, sys.argv[1:])
before = os.fsencode(old)
after = os.fsencode(new)
if len(before) != len(after):
    raise ValueError("Plymouth store path length changed")
for path in new.rglob("*"):
    if path.is_symlink():
        if os.path.isabs(os.readlink(path)):
            raise ValueError(f"Unexpected absolute symlink {path}")
    elif path.is_file():
        data = path.read_bytes()
        if before in data:
            path.write_bytes(data.replace(before, after))
