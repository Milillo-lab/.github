"""Calibration module (DESIGN.md §8) — two tiers, with an audit trail.

* :mod:`calibration.gof`  — GEH statistic + goodness-of-fit summaries (runnable).
* :mod:`calibration.loop` — coarse demand scaling then an optimizer (SPSA /
  evolutionary) minimising flow GOF on counted links (scaffold). Every run is
  logged via :mod:`common.runlog` for defensibility (§14).
"""

from calibration.gof import geh, gof_summary

__all__ = ["geh", "gof_summary"]
