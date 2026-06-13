"""Intervention: lane → sidewalk / road diet (DESIGN.md §9B #2).

A road diet removes car lanes (converting space to sidewalk), which changes
geometry, so it's a **net edit**: an edge patch sets the new ``numLanes`` and is
baked by netconvert. Always report diversion alongside the walkability gain (§10)
— the displaced cars have to go somewhere, and that redistribution is the point.
"""

from __future__ import annotations

from pathlib import Path

from scenarios.interventions.base import Intervention, InterventionResult


class RoadDiet(Intervention):
    key = "road_diet"
    label = "Lane → sidewalk (road diet)"
    param_help = {
        "target_lanes": "{edge_id: new_numLanes} after the diet",
        "add_sidewalk": "also flag a sidewalk lane (allow=pedestrian) (default True)",
    }

    def validate(self) -> None:
        target = self.params.get("target_lanes")
        if not target or not isinstance(target, dict):
            raise ValueError(
                "road_diet requires `target_lanes` as {edge_id: new_numLanes}"
            )
        for e, n in target.items():
            if not isinstance(n, int) or n < 1:
                raise ValueError(f"target_lanes[{e}] must be a positive int")

    def apply(self, net_xml, out_dir) -> InterventionResult:
        target = self.params["target_lanes"]
        add_sidewalk = self.params.get("add_sidewalk", True)
        edge_attrs = {}
        for e, n in target.items():
            attrs = {"numLanes": n}
            if add_sidewalk:
                attrs["sidewalkWidth"] = "2.0"  # netconvert adds a pedestrian lane
            edge_attrs[e] = attrs

        patch = self.write_edge_patch(
            edge_attrs, self._out_path(out_dir, "diet.edg.xml")
        )
        out_net = Path(out_dir) / f"{self.cfg.name.lower()}.road_diet.net.xml"
        return InterventionResult(
            net_patch=patch,
            netconvert_cmd=self.netconvert_patch_command(net_xml, patch, out_net),
            requires_net_edit=True,
            description=(
                f"Road diet on {len(target)} edge(s); report diversion + "
                "walkability gain together."
            ),
            params=self.params,
        )
