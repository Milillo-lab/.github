"""Intervention: parking removal / addition (DESIGN.md §9B #3).

Consumes the per-segment parking input (§5) and models parking as a
capacity / curb effect: removing on-street parking frees curb width (and can
add a lane or widen the sidewalk); adding it does the reverse and attracts
parking-search traffic.
"""

from __future__ import annotations

from pathlib import Path

from scenarios.interventions.base import Intervention, InterventionResult


class ParkingChange(Intervention):
    key = "parking"
    label = "Parking removal / addition"
    param_help = {
        "edges": "SUMO edge ids whose curb parking changes",
        "delta_spaces": "signed change in parking spaces (negative = removal)",
    }

    def validate(self) -> None:
        if not self.params.get("edges"):
            raise ValueError("parking requires `edges`")
        if "delta_spaces" not in self.params:
            raise ValueError("parking requires `delta_spaces` (signed int)")

    def apply(self, net_xml: str | Path, out_net: str | Path) -> InterventionResult:
        return self._not_implemented(
            "adjust parkingArea capacity / lane width on the target edges using "
            "the per-segment parking input; removal can free a lane "
            "(effective-capacity increase), addition adds parking-search demand."
        )
