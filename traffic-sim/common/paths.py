"""Repo-relative path resolution.

All config paths are stored relative to the repository root so a town config is
portable. This module resolves them against a single, discoverable root.
"""

from __future__ import annotations

from pathlib import Path


def repo_root() -> Path:
    """Return the traffic-sim repo root (the directory containing this package).

    ``common/`` lives directly under the repo root, so the root is its parent.
    """
    return Path(__file__).resolve().parent.parent


def resolve(path: str | Path, *, root: Path | None = None) -> Path:
    """Resolve a possibly-relative path against the repo root.

    Absolute paths are returned unchanged.
    """
    p = Path(path)
    if p.is_absolute():
        return p
    return (root or repo_root()) / p
