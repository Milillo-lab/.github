"""Intervention: ZTL — Zona a Traffico Limitato (DESIGN.md §9B #4).

Three flavours (all supported; config sets the dashboard default):

* ``full_pedestrian``   — full pedestrianization of the zone.
* ``resident_delivery`` — access limited to resident/delivery permit holders.
* ``time_windowed``     — closure only within a time window.

In every flavour the engine must auto-handle (a) **park-and-walk** demand at the
zone boundary (cars stop at the edge, trips continue on foot) and (b)
**rerouting** of displaced through-traffic onto the ring road — that diverted
traffic is the core output (§10).
"""

from __future__ import annotations

from pathlib import Path

from scenarios.interventions.base import Intervention, InterventionResult

ZTL_FLAVOURS = ("full_pedestrian", "resident_delivery", "time_windowed")


class ZTL(Intervention):
    key = "ztl"
    label = "ZTL (limited-traffic zone)"
    param_help = {
        "zone_edges": "SUMO edge ids inside the ZTL boundary",
        "flavour": f"one of {ZTL_FLAVOURS}",
        "time_window": "[start, end] seconds (time_windowed only)",
    }

    def validate(self) -> None:
        if not self.params.get("zone_edges"):
            raise ValueError("ztl requires `zone_edges`")
        flavour = self.params.get("flavour") or self.cfg.get("ztl.default_flavour")
        if flavour not in ZTL_FLAVOURS:
            raise ValueError(f"ztl `flavour` must be one of {ZTL_FLAVOURS}")
        self.params["flavour"] = flavour
        if flavour == "time_windowed" and not self.params.get("time_window"):
            raise ValueError("time_windowed ZTL requires a `time_window` [start, end]")

    def apply(self, net_xml: str | Path, out_net: str | Path) -> InterventionResult:
        return self._not_implemented(
            "restrict allowed vehicle classes on zone edges per flavour "
            "(disallow=all for full pedestrian; permit classes for "
            "resident/delivery; time-dependent via rerouter intervals for "
            "time-windowed); inject park-and-walk demand at boundary and let "
            "displaced through-traffic reroute onto the ring."
        )
