"""Counts-anchored demand via SUMO ``routeSampler.py`` (DESIGN.md §7, §8).

Fits a route set to observed link counts (PUMS corridor counts + analyst manual
peak-hour counts). Doubles as the **calibration target** for the loose and
tight tiers — the same counts both seed and grade the model.

Consumes:
* a candidate route set (``.rou.xml`` / route-alternatives), typically the OD or
  activity output, and
* edge/turn counts in SUMO's count-data XML format.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from common.sumo import python_tool_cmd
from demand.base import DemandGenerator, DemandResult, TripTag


class CountsDemand(DemandGenerator):
    name = "counts"

    def build_cmd(
        self,
        routes: Path,
        edgedata: Path,
        out_routes: Path,
        *,
        turn_data: Path | None = None,
    ) -> list[str]:
        """Assemble the ``routeSampler.py`` argv (pure; unit-testable)."""
        cmd = python_tool_cmd("routeSampler.py") + [
            "-r", str(routes),
            "--edgedata-files", str(edgedata),
            "-o", str(out_routes),
        ]
        if turn_data is not None:
            cmd += ["--turn-files", str(turn_data)]
        return cmd

    def generate(
        self,
        *,
        regime: str | None = None,
        tag: TripTag | None = None,
        routes: str | Path | None = None,
        edgedata: str | Path | None = None,
        turn_data: str | Path | None = None,
        **kwargs: Any,
    ) -> list[DemandResult]:
        import subprocess

        if routes is None or edgedata is None:
            raise ValueError(
                "CountsDemand.generate needs a candidate `routes` file and "
                "`edgedata` counts file."
            )
        tag = tag or TripTag()
        out = self._route_path("car", regime)
        cmd = self.build_cmd(
            Path(routes), Path(edgedata), out,
            turn_data=Path(turn_data) if turn_data else None,
        )
        subprocess.run(cmd, check=True)
        return [DemandResult(route_file=out, mode="car", tag=tag, command=cmd)]
