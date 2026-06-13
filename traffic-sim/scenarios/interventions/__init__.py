"""The fixed, locked intervention catalogue (DESIGN.md §9B).

v1 deliberately ships a closed set of well-tested, parameterized transforms —
not arbitrary network edits — so the dashboard can only offer planners
interventions the analyst trusts. New entries are added here, not improvised at
runtime.
"""

from __future__ import annotations

from common.config import TownConfig
from scenarios.interventions.base import Intervention, InterventionResult
from scenarios.interventions.closure import RoadClosure
from scenarios.interventions.new_dev import NewDevelopment
from scenarios.interventions.one_way import OneWayFlip
from scenarios.interventions.parking import ParkingChange
from scenarios.interventions.road_diet import RoadDiet
from scenarios.interventions.signal import SignalChange
from scenarios.interventions.ztl import ZTL

#: The locked catalogue: key -> Intervention subclass.
CATALOGUE: dict[str, type[Intervention]] = {
    cls.key: cls
    for cls in (
        OneWayFlip,
        RoadDiet,
        ParkingChange,
        ZTL,
        SignalChange,
        RoadClosure,
        NewDevelopment,
    )
}


def list_catalogue() -> list[dict[str, str]]:
    """Return catalogue metadata for the planner dashboard (key + label)."""
    return [{"key": k, "label": c.label} for k, c in CATALOGUE.items()]


def get_intervention(key: str, cfg: TownConfig, **params) -> Intervention:
    """Instantiate a catalogue intervention by key with validated params.

    Raises ``KeyError`` for keys outside the locked catalogue — the engine never
    runs an intervention the analyst hasn't vetted.
    """
    if key not in CATALOGUE:
        raise KeyError(
            f"{key!r} is not in the locked catalogue. Available: {sorted(CATALOGUE)}"
        )
    return CATALOGUE[key](cfg, **params)


__all__ = [
    "CATALOGUE",
    "Intervention",
    "InterventionResult",
    "list_catalogue",
    "get_intervention",
]
