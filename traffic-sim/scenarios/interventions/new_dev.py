"""Intervention: new development — add roads + induced demand (DESIGN.md §9B #7).

The only catalogue entry that touches **both** axes: it adds network geometry
*and* generates induced trips. The induced demand is produced through the
activity-based generator (:mod:`demand.activity`) and **tagged**
``TripTag(kind="induced", source=...)`` so its network-wide contribution stays
separable in the outputs (§7).
"""

from __future__ import annotations

from pathlib import Path

from scenarios.interventions.base import Intervention, InterventionResult


class NewDevelopment(Intervention):
    key = "new_dev"
    label = "New development (roads + induced demand)"
    param_help = {
        "new_edges": "geometry of new roads (plain-XML edge/node fragments or file)",
        "land_use": "future land-use description driving trip generation",
        "trip_rates": "trip-generation rates applied to the new development",
    }

    def validate(self) -> None:
        if not (self.params.get("new_edges") or self.params.get("land_use")):
            raise ValueError(
                "new_dev requires `new_edges` (new roads) and/or `land_use` "
                "(to generate induced demand)"
            )

    def apply(self, net_xml: str | Path, out_net: str | Path) -> InterventionResult:
        return self._not_implemented(
            "merge the new road geometry into the net (netconvert with extra "
            "node/edge files), then call ActivityDemand with the future land use "
            "to produce induced, tagged trips added on top of the baseline."
        )
