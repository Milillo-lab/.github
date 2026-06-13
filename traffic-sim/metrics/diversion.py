"""Traffic-diversion map (DESIGN.md §10) — the core output of the tool.

Given per-edge flows for the **baseline** and an **intervention** scenario,
compute where traffic moved: which streets gained, which lost, and the total
volume redistributed. This is reported on *every* intervention — "where does the
displaced traffic go?" is the central question the tool exists to answer.

Pure-Python and unit-tested; the flows themselves come from SUMO edge-data
output (``--edgedata-output``) parsed elsewhere.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping


@dataclass
class EdgeDelta:
    edge: str
    baseline: float
    scenario: float

    @property
    def delta(self) -> float:
        return self.scenario - self.baseline

    @property
    def pct_change(self) -> float | None:
        if self.baseline == 0:
            return None  # undefined / newly-loaded edge
        return 100.0 * self.delta / self.baseline


@dataclass
class DiversionResult:
    deltas: list[EdgeDelta]
    total_increase: float
    total_decrease: float
    n_increased: int
    n_decreased: int
    meta: dict = field(default_factory=dict)

    @property
    def net_change(self) -> float:
        return self.total_increase + self.total_decrease  # decrease is negative

    def top_gainers(self, k: int = 10) -> list[EdgeDelta]:
        return sorted(self.deltas, key=lambda d: d.delta, reverse=True)[:k]

    def top_losers(self, k: int = 10) -> list[EdgeDelta]:
        return sorted(self.deltas, key=lambda d: d.delta)[:k]

    def as_dict(self) -> dict:
        return {
            "total_increase": self.total_increase,
            "total_decrease": self.total_decrease,
            "net_change": self.net_change,
            "n_increased": self.n_increased,
            "n_decreased": self.n_decreased,
            "n_edges": len(self.deltas),
        }


def diversion_map(
    baseline: Mapping[str, float],
    scenario: Mapping[str, float],
    *,
    threshold: float = 0.0,
) -> DiversionResult:
    """Compute the per-edge diversion between two flow fields.

    Edges present in either field are included (missing = 0 flow), so newly
    loaded streets and emptied streets both show up. ``threshold`` suppresses
    noise: only abs(delta) > threshold counts toward the increased/decreased
    tallies.
    """
    edges = set(baseline) | set(scenario)
    deltas: list[EdgeDelta] = []
    total_inc = 0.0
    total_dec = 0.0
    n_inc = 0
    n_dec = 0
    for e in sorted(edges):
        d = EdgeDelta(e, float(baseline.get(e, 0.0)), float(scenario.get(e, 0.0)))
        deltas.append(d)
        if d.delta > threshold:
            total_inc += d.delta
            n_inc += 1
        elif d.delta < -threshold:
            total_dec += d.delta
            n_dec += 1
    return DiversionResult(
        deltas=deltas,
        total_increase=total_inc,
        total_decrease=total_dec,
        n_increased=n_inc,
        n_decreased=n_dec,
    )
