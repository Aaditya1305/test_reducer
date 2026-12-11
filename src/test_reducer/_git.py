"""Minimal git helpers (no dependency; every function degrades to None/empty outside a repo)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import List, Optional


def _git(root: Path, *args: str) -> Optional[str]:
    try:
        out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout if out.returncode == 0 else None


def head(root: Path) -> Optional[str]:
    out = _git(root, "rev-parse", "--short", "HEAD")
    return out.strip() if out else None


def toplevel(root: Path) -> Optional[Path]:
    out = _git(root, "rev-parse", "--show-toplevel")
    return Path(out.strip()) if out else None


def changed_files(root: Path, ref: str) -> Optional[List[Path]]:
    """Files changed since ``ref`` (merge-base), plus uncommitted and untracked ones."""
    top = toplevel(root)
    if top is None:
        return None
    base = _git(root, "merge-base", ref, "HEAD")
    if base is None:
        return None
    names = set()
    for args in (("diff", "--name-only", base.strip()), ("ls-files", "--others", "--exclude-standard")):
        out = _git(top, *args)
        if out is None:
            return None
        names.update(line for line in out.splitlines() if line)
    return sorted(top / n for n in names)


def dirty_files(root: Path) -> Optional[List[Path]]:
    """Files with uncommitted changes (None outside a git work tree)."""
    top = toplevel(root)
    if top is None:
        return None
    out = _git(top, "status", "--porcelain")
    if out is None:
        return None
    return [top / line[3:].split(" -> ")[-1] for line in out.splitlines() if line.strip()]
