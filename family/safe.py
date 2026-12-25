"""Where a family's files may be written: only in a folder git ignores, and readable only by the person running the tool."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path


class UnsafeFolder(ValueError):
    pass


def check(folder) -> Path:
    """the folder, if git ignores it. A family's page, locked or not, is never written where it could be committed or
    where nothing says it is private"""
    p = Path(folder).resolve()
    near = next(x for x in (p, *p.parents) if x.exists())
    probe = p / "page.html"
    r = subprocess.run(["git", "check-ignore", "-q", str(probe)], cwd=near if near.is_dir() else near.parent, capture_output=True)
    if r.returncode != 0:
        raise UnsafeFolder(f"{folder} is not a private folder: git does not ignore it. Move the family's folder under clients/ and run this again. Nothing was written.")
    return p


def write(path, data) -> Path:
    """write text or bytes so that only this user can read them"""
    path = Path(path)
    check(path.parent)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data.encode("utf-8") if isinstance(data, str) else data)
    os.chmod(path, 0o600)
    return path
