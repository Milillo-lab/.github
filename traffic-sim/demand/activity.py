"""Activity-based demand via SAGA (DESIGN.md §7).

SAGA (Scenario Generator for Activity-based mobility) builds a multimodal,
activity-based scenario from OSM land use + population. Best for synthetic
realism and **new-development** modelling: future land use becomes new activity
locations, and induced trips are tagged so they stay separable (§7).

SAGA is an external repo the analyst clones alongside SUMO; this adapter
orchestrates its entry point and normalises the output to our
:class:`DemandResult` contract. It is a scaffold: the SAGA invocation specifics
are filled in once the analyst pins a SAGA version.
"""

from __future__ import annotations

from typing import Any

from demand.base import DemandGenerator, DemandResult, TripTag


class ActivityDemand(DemandGenerator):
    name = "activity"

    def generate(
        self,
        *,
        regime: str | None = None,
        tag: TripTag | None = None,
        new_development: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> list[DemandResult]:
        """Generate activity-based, multimodal demand.

        ``new_development`` (optional): a description of future land use / road
        geometry. When present, the induced trips it generates are tagged
        ``TripTag(kind="induced", source=...)`` so the metrics layer can isolate
        their contribution (DESIGN.md §7, intervention #7).
        """
        raise NotImplementedError(
            "ActivityDemand wraps SAGA, an external scenario generator. "
            "Pin a SAGA version, point this adapter at its CLI, and map its "
            "multimodal output onto DemandResult (one per mode). "
            "New-development land use enters here as induced, tagged trips. "
            "See DESIGN.md §7 and docs/ROADMAP.md (Phase 1 / Phase 3 / Phase 4)."
        )
