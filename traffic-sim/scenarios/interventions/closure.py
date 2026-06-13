"""Intervention: road closure (DESIGN.md §9B #6).

Default is a **temporary/operational closure** expressed as a rerouter overlay —
the edges stay in the net but are closed to traffic over an interval, and
approaching vehicles reroute. Set ``permanent=True`` to instead bake the edges
out of the net (a net edit). The resulting diversion is the headline output.
"""

from __future__ import annotations

from pathlib import Path

from scenarios.interventions import overlays
from scenarios.interventions.base import Intervention, InterventionResult


class RoadClosure(Intervention):
    key = "closure"
    label = "Road closure"
    param_help = {
        "edges": "SUMO edge ids to close",
        "begin": "closure start time (s); default 0",
        "end": "closure end time (s); default whole run",
        "permanent": "True to remove edges from the net (net edit) instead of an overlay",
    }

    def validate(self) -> None:
        if not self.params.get("edges"):
            raise ValueError("closure requires `edges`")

    def apply(self, net_xml, out_dir) -> InterventionResult:
        edges = list(self.params["edges"])
        if self.params.get("permanent"):
            # Permanent: drop the edges via a netconvert patch (remove="true").
            patch = self.write_edge_patch(
                {e: {"remove": "true"} for e in edges},
                self._out_path(out_dir, "remove.edg.xml"),
            )
            out_net = Path(out_dir) / f"{self.cfg.name.lower()}.closure.net.xml"
            return InterventionResult(
                net_patch=patch,
                netconvert_cmd=self.netconvert_patch_command(net_xml, patch, out_net),
                requires_net_edit=True,
                description=f"Permanent closure of {len(edges)} edge(s).",
                params=self.params,
            )
        root = overlays.closing_rerouter(
            edges,
            begin=self.params.get("begin", 0.0),
            end=self.params.get("end"),
            disallow="all",
            rid="closure",
        )
        add = overlays.write(root, self._out_path(out_dir, "closure.add.xml"))
        return InterventionResult(
            additional_files=[add],
            description=f"Temporary closure of {len(edges)} edge(s) via rerouter.",
            params=self.params,
        )
