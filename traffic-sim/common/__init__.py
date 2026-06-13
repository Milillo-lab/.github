"""Shared utilities used across the traffic-sim modules.

Holds cross-cutting helpers that don't belong to a single pipeline stage:

* :mod:`common.config` — load + validate a per-town YAML config (DESIGN.md §12).
* :mod:`common.paths`  — resolve repo-relative paths consistently.
* :mod:`common.runlog` — append-only audit log of calibration/scenario runs
  (DESIGN.md §14: every run logged with inputs, network version, GOF metrics).
"""

from common.config import TownConfig, load_config

__all__ = ["TownConfig", "load_config"]
