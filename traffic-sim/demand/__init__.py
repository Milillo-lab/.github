"""Demand module (DESIGN.md §7) — pluggable, all four methods behind one interface.

Every generator produces a SUMO route file (``.rou.xml``) so methods are
swappable and comparable:

* :class:`~demand.activity.ActivityDemand`  — SAGA, activity-based from land use.
* :class:`~demand.od.ODDemand`              — ISTAT/PUMS OD matrices via ``od2trips``.
* :class:`~demand.counts.CountsDemand`      — ``routeSampler.py`` fit to counts.
* :class:`~demand.random_baseline.RandomDemand` — ``randomTrips.py`` (sanity only).

See :class:`demand.base.DemandGenerator` for the shared contract, including
``new_development`` support (tagging induced trips so they're separable).
"""

from demand.base import DemandGenerator, DemandResult, TripTag

__all__ = ["DemandGenerator", "DemandResult", "TripTag"]
