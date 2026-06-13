"""Intervention: lane → sidewalk / road diet (DESIGN.md §9B #2).

Always report diversion alongside the walkability gain (§10) — a road diet
trades car capacity for pedestrian space, so the network-wide redistribution is
the headline, not a footnote.
"""

from __future__ import annotations

from pathlib import Path

from scenarios.interventions.base import Intervention, InterventionResult


class RoadDiet(Intervention):
    key = "road_diet"
    label = "Lane → sidewalk (road diet)"
    param_help = {
        "edges": "SUMO edge ids to put on a diet",
        "lanes_removed": "number of car lanes converted to sidewalk per edge",
    }

    def validate(self) -> None:
        if not self.params.get("edges"):
            raise ValueError("road_diet requires `edges`")
        n = self.params.get("lanes_removed", 1)
        if not isinstance(n, int) or n < 1:
            raise ValueError("road_diet `lanes_removed` must be a positive int")

    def apply(self, net_xml: str | Path, out_net: str | Path) -> InterventionResult:
        return self._not_implemented(
            "reduce numLanes on the target edges and add/widen a sidewalk lane "
            "(allow=pedestrian) in the plain-XML edge file; re-run netconvert. "
            "Pair with the diversion metric to show where displaced cars go."
        )
