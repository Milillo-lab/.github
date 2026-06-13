"""Intervention: one-way flip (DESIGN.md §9B #1)."""

from __future__ import annotations

from pathlib import Path

from scenarios.interventions.base import Intervention, InterventionResult


class OneWayFlip(Intervention):
    key = "one_way"
    label = "One-way flip"
    param_help = {
        "edges": "list of SUMO edge ids to convert/flip (a street or coordinated set)",
        "direction": "'reverse' to flip existing one-way, or target heading",
    }

    def validate(self) -> None:
        edges = self.params.get("edges")
        if not edges or not isinstance(edges, list):
            raise ValueError("one_way requires a non-empty `edges` list")

    def apply(self, net_xml: str | Path, out_net: str | Path) -> InterventionResult:
        return self._not_implemented(
            "in the plain-XML edge file, remove the reverse edge (or add it and "
            "delete the forward one), fix affected connections, then re-run "
            "netconvert. Coordinated sets flip together to keep the grid routable."
        )
