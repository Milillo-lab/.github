"""Parse SUMO output files into the dicts the metrics layer consumes.

SUMO writes XML outputs; these parsers turn them into plain Python so the rest
of the pipeline (diversion, congestion, calibration GOF) stays SUMO-agnostic and
testable. All parsers are stdlib-only and unit-tested against representative
fixtures.

* :func:`parse_edgedata`  — per-edge aggregated flow / speed / travel time
  (``<edgeData>`` meandata output). Feeds the diversion map and the calibration
  GOF (modelled flows).
* :func:`parse_tripinfo`  — per-trip durations / waiting / time loss
  (``--tripinfo-output``). Feeds travel-time calibration + delay KPIs.
* :func:`parse_summary`   — per-step network summary (``--summary-output``).
* :func:`edge_flows`      — convenience: edge_id -> hourly flow, for GOF/diversion.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


@dataclass
class EdgeStats:
    edge_id: str
    entered: float = 0.0      # vehicles entered in the interval
    left: float = 0.0
    speed: float | None = None       # mean speed (m/s)
    traveltime: float | None = None  # mean travel time (s)
    density: float | None = None
    interval_begin: float = 0.0
    interval_end: float = 0.0

    @property
    def duration_h(self) -> float:
        dur = self.interval_end - self.interval_begin
        return dur / 3600.0 if dur > 0 else 0.0

    @property
    def hourly_flow(self) -> float:
        """Vehicles/hour, scaled from the interval count."""
        if self.duration_h <= 0:
            return float(self.entered)
        return self.entered / self.duration_h


def _f(elem: ET.Element, attr: str) -> float | None:
    v = elem.get(attr)
    return float(v) if v is not None else None


def parse_edgedata(path: str | Path) -> list[EdgeStats]:
    """Parse a SUMO meandata edge-data file into per-edge, per-interval stats.

    Sums nothing — returns one :class:`EdgeStats` per (edge, interval). Use
    :func:`edge_flows` to collapse to a single flow-per-edge mapping.
    """
    root = ET.parse(Path(path)).getroot()
    out: list[EdgeStats] = []
    for interval in root.iter("interval"):
        b = float(interval.get("begin", 0.0))
        e = float(interval.get("end", 0.0))
        for edge in interval.iter("edge"):
            eid = edge.get("id")
            if eid is None:
                continue
            out.append(
                EdgeStats(
                    edge_id=eid,
                    entered=_f(edge, "entered") or 0.0,
                    left=_f(edge, "left") or 0.0,
                    speed=_f(edge, "speed"),
                    traveltime=_f(edge, "traveltime"),
                    density=_f(edge, "density"),
                    interval_begin=b,
                    interval_end=e,
                )
            )
    return out


def edge_flows(path: str | Path) -> dict[str, float]:
    """edge_id -> total hourly flow, summed across intervals.

    This is the modelled-flow mapping for the calibration GOF (``gof_summary``)
    and the baseline/scenario inputs to the diversion map.
    """
    flows: dict[str, float] = {}
    for s in parse_edgedata(path):
        flows[s.edge_id] = flows.get(s.edge_id, 0.0) + s.hourly_flow
    return flows


def edge_traveltimes(path: str | Path) -> dict[str, float]:
    """edge_id -> mean travel time (s), averaged across intervals where present."""
    acc: dict[str, list[float]] = {}
    for s in parse_edgedata(path):
        if s.traveltime is not None:
            acc.setdefault(s.edge_id, []).append(s.traveltime)
    return {e: sum(v) / len(v) for e, v in acc.items() if v}


@dataclass
class TripInfo:
    trip_id: str
    duration: float
    waiting_time: float
    time_loss: float
    route_length: float
    depart: float
    arrival: float


def parse_tripinfo(path: str | Path) -> list[TripInfo]:
    """Parse ``--tripinfo-output`` into per-trip records."""
    root = ET.parse(Path(path)).getroot()
    out: list[TripInfo] = []
    for t in root.iter("tripinfo"):
        out.append(
            TripInfo(
                trip_id=t.get("id", ""),
                duration=float(t.get("duration", 0.0)),
                waiting_time=float(t.get("waitingTime", 0.0)),
                time_loss=float(t.get("timeLoss", 0.0)),
                route_length=float(t.get("routeLength", 0.0)),
                depart=float(t.get("depart", 0.0)),
                arrival=float(t.get("arrival", 0.0)),
            )
        )
    return out


def tripinfo_summary(path: str | Path) -> dict[str, float]:
    """Aggregate tripinfo into network travel-time KPIs (mean duration, delay)."""
    trips = parse_tripinfo(path)
    if not trips:
        return {"n_trips": 0, "mean_duration": 0.0, "mean_time_loss": 0.0,
                "total_time_loss": 0.0}
    n = len(trips)
    total_loss = sum(t.time_loss for t in trips)
    return {
        "n_trips": n,
        "mean_duration": sum(t.duration for t in trips) / n,
        "mean_time_loss": total_loss / n,
        "total_time_loss": total_loss,
    }


def parse_summary(path: str | Path) -> list[dict[str, float]]:
    """Parse ``--summary-output`` step records (running, halting, mean speed…)."""
    root = ET.parse(Path(path)).getroot()
    out: list[dict[str, float]] = []
    for step in root.iter("step"):
        out.append({k: float(v) for k, v in step.attrib.items()})
    return out
