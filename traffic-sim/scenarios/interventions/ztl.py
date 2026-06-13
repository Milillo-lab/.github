"""Intervention: ZTL — Zona a Traffico Limitato (DESIGN.md §9B #4).

Three flavours, all expressed as rerouter overlays on the calibrated net:

* ``full_pedestrian``   — disallow all vehicles on the zone edges (permanent
  within the run).
* ``resident_delivery`` — allow only permit classes (``authority``, ``delivery``);
  everyone else reroutes.
* ``time_windowed``     — same closure, but only within ``time_window`` [start,end].

In every flavour the engine should also handle (a) **park-and-walk** demand at
the boundary and (b) **rerouting** of displaced through-traffic onto the ring —
the boundary park-and-walk route generation is delegated to the demand layer
(``extra_routes``); this class produces the access-restriction overlay.
"""

from __future__ import annotations

from scenarios.interventions import overlays
from scenarios.interventions.base import Intervention, InterventionResult

ZTL_FLAVOURS = ("full_pedestrian", "resident_delivery", "time_windowed")
# Vehicle classes permitted under the resident/delivery flavour.
PERMIT_CLASSES = "authority delivery emergency"


class ZTL(Intervention):
    key = "ztl"
    label = "ZTL (limited-traffic zone)"
    param_help = {
        "zone_edges": "SUMO edge ids inside the ZTL boundary",
        "flavour": f"one of {ZTL_FLAVOURS}",
        "time_window": "[start, end] seconds (time_windowed only)",
        "permit_classes": "space-separated vClasses for resident_delivery (optional)",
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

    def apply(self, net_xml, out_dir) -> InterventionResult:
        edges = list(self.params["zone_edges"])
        flavour = self.params["flavour"]
        begin, end = 0.0, None
        allow, disallow = None, "all"

        if flavour == "resident_delivery":
            allow = self.params.get("permit_classes", PERMIT_CLASSES)
            disallow = None
        elif flavour == "time_windowed":
            begin, end = self.params["time_window"]

        root = overlays.closing_rerouter(
            edges, begin=begin, end=end, allow=allow, disallow=disallow, rid="ztl",
        )
        add = overlays.write(root, self._out_path(out_dir, f"ztl_{flavour}.add.xml"))
        return InterventionResult(
            additional_files=[add],
            description=(
                f"ZTL ({flavour}) over {len(edges)} edge(s). "
                "Pair with boundary park-and-walk demand (extra_routes) and "
                "report ring-road diversion."
            ),
            params=self.params,
        )
