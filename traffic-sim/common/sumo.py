"""Locate SUMO binaries and Python tool scripts.

SUMO ships command-line *binaries* (``netconvert``, ``od2trips``, ``sumo``) on
PATH, and Python *tool scripts* (``routeSampler.py``, ``randomTrips.py``) under
``$SUMO_HOME/tools``. This module resolves both, with clear errors, so the
demand and calibration adapters don't each re-implement discovery.

Nothing here imports SUMO — it only finds it — so the module is safe to import
in a SUMO-less environment (errors are raised lazily, at call time).
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


class SumoNotFoundError(RuntimeError):
    """Raised when SUMO or a specific tool/binary cannot be located."""


def sumo_home() -> Path:
    home = os.environ.get("SUMO_HOME")
    if not home:
        raise SumoNotFoundError(
            "$SUMO_HOME is not set. Install Eclipse SUMO and export SUMO_HOME "
            "(https://sumo.dlr.de/docs/Installing/)."
        )
    p = Path(home)
    if not p.exists():
        raise SumoNotFoundError(f"$SUMO_HOME points to a missing directory: {p}")
    return p


def find_binary(name: str) -> str:
    """Resolve a SUMO binary on PATH (e.g. ``netconvert``, ``od2trips``)."""
    path = shutil.which(name)
    if path is None:
        raise SumoNotFoundError(
            f"`{name}` not found on PATH. Is SUMO installed and on PATH?"
        )
    return path


def find_tool(script: str) -> Path:
    """Resolve a SUMO Python tool script under ``$SUMO_HOME/tools``.

    ``script`` may be a bare name (``routeSampler.py``) or a relative path
    (``route/routeSampler.py``); both are searched.
    """
    tools = sumo_home() / "tools"
    candidate = tools / script
    if candidate.exists():
        return candidate
    # Fall back to a shallow search for the basename.
    base = Path(script).name
    for found in tools.rglob(base):
        return found
    raise SumoNotFoundError(f"SUMO tool {script!r} not found under {tools}")


def python_tool_cmd(script: str) -> list[str]:
    """Return an argv prefix to invoke a SUMO Python tool with the current Python."""
    return [sys.executable, str(find_tool(script))]
