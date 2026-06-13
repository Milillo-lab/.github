"""Congestion KPIs (DESIGN.md §10): delay, travel-time index, level-of-service.

* **Travel-time index (TTI)** = actual travel time / free-flow travel time.
  TTI = 1.0 means free flow; 1.5 means trips take 50% longer than uncongested.
* **Level of service (LOS A–F)** is graded here from the volume-to-capacity
  (v/c) ratio using the standard HCM-style bands. v/c is the simplest robust
  proxy available from SUMO edge-data (volume) + edge capacity.

Pure-Python, unit-tested. SUMO supplies the volumes and travel times; this
module turns them into the planner-facing grades.
"""

from __future__ import annotations

# HCM-style LOS bands on the volume/capacity ratio. (Upper bound inclusive.)
_LOS_VC_BANDS: list[tuple[float, str]] = [
    (0.60, "A"),
    (0.70, "B"),
    (0.80, "C"),
    (0.90, "D"),
    (1.00, "E"),
]


def travel_time_index(actual_tt: float, free_flow_tt: float) -> float:
    """Return TTI = actual / free-flow travel time (>= 1.0 in congestion)."""
    if free_flow_tt <= 0:
        raise ValueError("free_flow_tt must be positive")
    if actual_tt < 0:
        raise ValueError("actual_tt must be non-negative")
    return actual_tt / free_flow_tt


def delay(actual_tt: float, free_flow_tt: float) -> float:
    """Return absolute delay (actual - free-flow travel time), floored at 0."""
    return max(0.0, actual_tt - free_flow_tt)


def level_of_service(volume: float, capacity: float) -> str:
    """Grade an edge A–F from its volume/capacity ratio.

    ``capacity`` is the edge's hourly capacity (veh/h). v/c > 1.0 (oversaturated)
    is LOS F.
    """
    if capacity <= 0:
        raise ValueError("capacity must be positive")
    vc = volume / capacity
    for upper, grade in _LOS_VC_BANDS:
        if vc <= upper:
            return grade
    return "F"


def network_summary(
    edge_tt: dict[str, float],
    edge_free_flow: dict[str, float],
) -> dict[str, float]:
    """Aggregate network-level congestion KPIs from per-edge travel times."""
    common = [e for e in edge_tt if e in edge_free_flow and edge_free_flow[e] > 0]
    if not common:
        return {"mean_tti": 0.0, "total_delay": 0.0, "n_edges": 0}
    ttis = [edge_tt[e] / edge_free_flow[e] for e in common]
    total_delay = sum(delay(edge_tt[e], edge_free_flow[e]) for e in common)
    return {
        "mean_tti": sum(ttis) / len(ttis),
        "total_delay": total_delay,
        "n_edges": len(common),
    }
