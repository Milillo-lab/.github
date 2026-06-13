"""Metrics / KPIs (DESIGN.md §10), at per-edge and network level.

Headline (v1):
* :mod:`metrics.congestion`  — delay, travel-time index, LOS A–F (runnable).
* :mod:`metrics.emissions`   — CO2/NOx from native SUMO output (parser scaffold).
* :mod:`metrics.walkability` — pedestrian space/delay + walkable-reach
  accessibility (accessibility core runnable).

Cross-cutting:
* :mod:`metrics.diversion`   — the traffic-diversion map computed on every
  intervention (baseline vs scenario edge flows). Runnable.
"""

from metrics.congestion import level_of_service, travel_time_index
from metrics.diversion import diversion_map

__all__ = ["level_of_service", "travel_time_index", "diversion_map"]
