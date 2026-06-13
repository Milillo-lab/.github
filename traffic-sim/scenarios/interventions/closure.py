"""Intervention: road closure (DESIGN.md §9B #6)."""

from __future__ import annotations

from pathlib import Path

from scenarios.interventions.base import Intervention, InterventionResult


class RoadClosure(Intervention):
    key = "closure"
    label = "Road closure"
    param_help = {
        "edges": "SUMO edge ids to close",
        "permanent": "True to remove from net; False to close via rerouter (temporary)",
    }

    def validate(self) -> None:
        if not self.params.get("edges"):
            raise ValueError("closure requires `edges`")

    def apply(self, net_xml: str | Path, out_net: str | Path) -> InterventionResult:
        return self._not_implemented(
            "for a permanent closure, delete the edges and repair connections, "
            "then re-run netconvert; for a temporary/regime closure, keep the "
            "edges and disallow all vehicle classes via a rerouter so traffic "
            "reroutes. Report the resulting diversion."
        )
