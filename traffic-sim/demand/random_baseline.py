"""Random baseline demand via SUMO ``randomTrips.py`` (DESIGN.md §7).

For **sanity checks only** — uniformly random trips to confirm the network
routes end-to-end before any real demand is fitted. Never used for calibrated
results.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from common.sumo import python_tool_cmd
from demand.base import DemandGenerator, DemandResult, TripTag


class RandomDemand(DemandGenerator):
    name = "random"

    def build_cmd(
        self,
        out_routes: Path,
        *,
        begin: float = 0.0,
        end: float = 3600.0,
        period: float = 1.0,
    ) -> list[str]:
        """Assemble the ``randomTrips.py`` argv (pure; unit-testable)."""
        return python_tool_cmd("randomTrips.py") + [
            "-n", str(self.net_xml),
            "-o", str(out_routes.with_suffix(".trips.xml")),
            "-r", str(out_routes),
            "--begin", str(begin),
            "--end", str(end),
            "--period", str(period),
        ]

    def generate(
        self,
        *,
        regime: str | None = None,
        tag: TripTag | None = None,
        begin: float = 0.0,
        end: float = 3600.0,
        period: float = 1.0,
        **kwargs: Any,
    ) -> list[DemandResult]:
        import subprocess

        tag = tag or TripTag()
        out = self._route_path("car", regime)
        cmd = self.build_cmd(out, begin=begin, end=end, period=period)
        subprocess.run(cmd, check=True)
        return [DemandResult(route_file=out, mode="car", tag=tag, command=cmd)]
