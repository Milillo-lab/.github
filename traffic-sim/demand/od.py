"""OD-matrix demand via SUMO ``od2trips`` (DESIGN.md §7).

Converts ISTAT *matrici di pendolarismo* / PUMS OD matrices into SUMO trips.
This is the primary demand seed for the calibrated car baseline (Phase 1).

The matrix → TAZ mapping (which census sections map to which network edges) is
town data the analyst prepares; this adapter consumes a SUMO ``.taz.xml`` and an
OD matrix in SUMO's V/O format and runs ``od2trips``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from common.sumo import find_binary
from demand.base import DemandGenerator, DemandResult, TripTag


class ODDemand(DemandGenerator):
    name = "od"

    def __init__(self, cfg, net_xml, out_dir, *, taz_file: str | Path) -> None:
        super().__init__(cfg, net_xml, out_dir)
        self.taz_file = Path(taz_file)

    def build_cmd(
        self,
        od_matrix: Path,
        out_trips: Path,
        *,
        scale: float = 1.0,
    ) -> list[str]:
        """Assemble the ``od2trips`` argv (pure; unit-testable)."""
        return [
            find_binary("od2trips"),
            "--taz-files", str(self.taz_file),
            "--od-matrix-files", str(od_matrix),
            "-o", str(out_trips),
            "--scale", str(scale),
        ]

    def generate(
        self,
        *,
        regime: str | None = None,
        tag: TripTag | None = None,
        od_matrix: str | Path | None = None,
        scale: float = 1.0,
        **kwargs: Any,
    ) -> list[DemandResult]:
        import subprocess

        if od_matrix is None:
            od_matrix = self.cfg.data_paths.get("istat_od")
            if od_matrix is None:
                raise ValueError(
                    "No OD matrix given and config.data.istat_od is unset."
                )
        od_path = Path(od_matrix)
        tag = tag or TripTag()

        results: list[DemandResult] = []
        # od2trips emits vehicle (car) trips; other modes come from their adapters.
        for mode in [m for m in self.modes if m in ("car", "bus")]:
            out = self._route_path(mode, regime)
            cmd = self.build_cmd(od_path, out, scale=scale)
            subprocess.run(cmd, check=True)
            results.append(
                DemandResult(route_file=out, mode=mode, tag=tag, command=cmd,
                             meta={"od_matrix": str(od_path), "scale": scale})
            )
        return results
