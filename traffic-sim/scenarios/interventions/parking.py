"""Intervention: parking removal / addition (DESIGN.md §9B #3).

Consumes the per-segment parking input (§5) and models parking as a curb /
capacity effect via ``<parkingArea>`` additional elements: the new roadside
capacity per affected lane is the existing count plus the signed delta. Removing
parking (negative delta) frees curb width; adding it (positive delta) attracts
parking-search traffic. Expressed as an overlay.
"""

from __future__ import annotations

from scenarios.interventions import overlays
from scenarios.interventions.base import Intervention, InterventionResult


class ParkingChange(Intervention):
    key = "parking"
    label = "Parking removal / addition"
    param_help = {
        "edges": "SUMO edge ids whose curb parking changes",
        "delta_spaces": "signed change in spaces (negative = removal)",
        "existing_spaces": "optional {edge: current_count}; defaults to 0",
        "lane_index": "lane index to attach the parkingArea to (default 0)",
    }

    def validate(self) -> None:
        if not self.params.get("edges"):
            raise ValueError("parking requires `edges`")
        if "delta_spaces" not in self.params:
            raise ValueError("parking requires `delta_spaces` (signed int)")

    def apply(self, net_xml, out_dir) -> InterventionResult:
        edges = list(self.params["edges"])
        delta = int(self.params["delta_spaces"])
        existing = self.params.get("existing_spaces", {}) or {}
        lane_index = int(self.params.get("lane_index", 0))

        specs = []
        for e in edges:
            new_capacity = int(existing.get(e, 0)) + delta
            specs.append((f"pa_{e}", f"{e}_{lane_index}", new_capacity))

        root = overlays.parking_areas(specs)
        add = overlays.write(root, self._out_path(out_dir, "parking.add.xml"))
        return InterventionResult(
            additional_files=[add],
            description=(
                f"Parking change ({delta:+d} spaces) on {len(edges)} edge(s)."
            ),
            params=self.params,
        )
