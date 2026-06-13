"""Intervention: one-way flip (DESIGN.md §9B #1).

Flipping a street's direction is a topology change, so it's a **net edit**. The
patch reverses each target edge's ``from``/``to`` endpoints; netconvert rebuilds
the connections. For a coordinated set, all edges flip together so the grid
stays routable (the analyst supplies the full set).

``edge_endpoints`` ({edge: [from_node, to_node]}) is required because reversing
an edge needs its endpoints, which live in the net — read them once from the
cleaned net (``network.centrality.load_graph_from_sumo_net`` or sumolib) and pass
them in.
"""

from __future__ import annotations

from pathlib import Path

from scenarios.interventions.base import Intervention, InterventionResult


class OneWayFlip(Intervention):
    key = "one_way"
    label = "One-way flip"
    param_help = {
        "edges": "SUMO edge ids to flip (a street or coordinated set)",
        "edge_endpoints": "{edge_id: [from_node, to_node]} read from the net",
    }

    def validate(self) -> None:
        edges = self.params.get("edges")
        if not edges or not isinstance(edges, list):
            raise ValueError("one_way requires a non-empty `edges` list")
        endpoints = self.params.get("edge_endpoints")
        if not endpoints or any(e not in endpoints for e in edges):
            raise ValueError(
                "one_way requires `edge_endpoints` {edge: [from, to]} for every edge"
            )

    def apply(self, net_xml, out_dir) -> InterventionResult:
        edges = self.params["edges"]
        endpoints = self.params["edge_endpoints"]
        # Reverse each edge by swapping from/to.
        edge_attrs = {
            e: {"from": endpoints[e][1], "to": endpoints[e][0]} for e in edges
        }
        patch = self.write_edge_patch(
            edge_attrs, self._out_path(out_dir, "oneway.edg.xml")
        )
        out_net = Path(out_dir) / f"{self.cfg.name.lower()}.one_way.net.xml"
        return InterventionResult(
            net_patch=patch,
            netconvert_cmd=self.netconvert_patch_command(net_xml, patch, out_net),
            requires_net_edit=True,
            description=f"Flipped direction of {len(edges)} edge(s).",
            params=self.params,
        )
