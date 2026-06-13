"""Calibration objective (DESIGN.md §8) — the SUMO-in-the-loop GOF function.

The optimizer in :mod:`calibration.loop` minimises a scalar objective over demand
parameters. This module builds that objective by wiring the four steps the
analyst would otherwise glue by hand:

1. regenerate demand scaled by the trial parameter(s),
2. run SUMO,
3. read modelled link flows, and
4. score them against the counts with the GEH-based GOF.

Each step is injected as a callable, so the objective is unit-tested with fakes
here and uses the real demand generator / :class:`SumoRunner` / meandata parser
in production. Every evaluation is appended to the run log for the audit trail.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Mapping, Sequence

from common.config import TownConfig
from common.runlog import RunRecord, log_run
from calibration.gof import GofSummary, gof_summary

# regenerate(scale) -> path to a route file ; run(routes) -> path to edgedata ;
# read(edgedata) -> {edge: modelled flow}
RegenerateFn = Callable[[float], Path]
RunFn = Callable[[Path], Path]
ReadFlowsFn = Callable[[Path], Mapping[str, float]]


class FlowGofObjective:
    """Callable objective for the optimizer: params -> mean GEH (to minimise).

    Args:
        cfg: town config (for thresholds + audit logging).
        counts: link_id -> observed hourly flow (the calibration target).
        regenerate / run / read_flows: the three injected pipeline steps.
        tier: ``"loose"`` or ``"tight"`` (selects the GEH threshold from config).
        log: whether to append a RunRecord per evaluation (default True).
    """

    def __init__(
        self,
        cfg: TownConfig,
        counts: Mapping[str, float],
        *,
        regenerate: RegenerateFn,
        run: RunFn,
        read_flows: ReadFlowsFn,
        tier: str = "loose",
        log: bool = True,
    ) -> None:
        self.cfg = cfg
        self.counts = counts
        self._regenerate = regenerate
        self._run = run
        self._read = read_flows
        self.tier = tier
        self.log = log
        self.threshold = float(
            cfg.get(f"calibration.{tier}.geh_target", 5.0 if tier == "tight" else 10.0)
        )
        self.required_pass = float(cfg.get(f"calibration.{tier}.pass_fraction", 0.85))
        self.last_summary: GofSummary | None = None
        self.n_evals = 0

    def evaluate(self, params: Sequence[float]) -> GofSummary:
        """Run the full pipeline for ``params`` and return the GOF summary."""
        scale = float(params[0])
        routes = self._regenerate(scale)
        edgedata = self._run(routes)
        modelled = self._read(edgedata)
        summary = gof_summary(
            modelled, self.counts,
            threshold=self.threshold, required_pass_fraction=self.required_pass,
        )
        self.last_summary = summary
        self.n_evals += 1
        if self.log:
            log_run(
                RunRecord(
                    kind="calibration",
                    town=self.cfg.name,
                    network_version=self.cfg.get("network.version"),
                    params={"scale": scale, "tier": self.tier, "eval": self.n_evals},
                    metrics={
                        "mean_geh": summary.mean_geh,
                        "pass_fraction": summary.pass_fraction,
                        "passed": summary.passed,
                    },
                    notes="Calibration objective evaluation.",
                )
            )
        return summary

    def __call__(self, params: Sequence[float]) -> float:
        """Scalar objective for the optimizer: the mean GEH (lower is better)."""
        return self.evaluate(params).mean_geh
