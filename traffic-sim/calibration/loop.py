"""Calibration loop (DESIGN.md §8): coarse scaling then an optimizer.

Strategy:
1. **Coarse demand scaling** — a 1-D sweep of the global demand multiplier to
   get magnitudes roughly right cheaply.
2. **Optimizer** — SPSA (default) or evolutionary, minimising the flow GOF
   (mean GEH on counted links) over the demand parameters.

The optimizer here (:func:`spsa_minimize`) is a real, generic, dependency-light
implementation, so it is unit-testable on analytic objectives. Wiring it to an
*actual* SUMO run is the analyst's job: provide an ``objective(params) -> float``
that (a) regenerates demand with ``params``, (b) runs SUMO, (c) reads modelled
link flows, and (d) returns ``gof_summary(...).mean_geh``. Each evaluation is
logged via :mod:`common.runlog` for defensibility (§14).
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable, Sequence

from common.config import TownConfig
from common.runlog import RunRecord, log_run

Objective = Callable[[Sequence[float]], float]


@dataclass
class SpsaResult:
    best_params: list[float]
    best_value: float
    history: list[tuple[list[float], float]] = field(default_factory=list)


def spsa_minimize(
    objective: Objective,
    x0: Sequence[float],
    *,
    max_iter: int = 50,
    a: float = 0.16,
    c: float = 0.1,
    alpha: float = 0.602,
    gamma: float = 0.101,
    bounds: Sequence[tuple[float, float]] | None = None,
    seed: int | None = None,
) -> SpsaResult:
    """Minimise ``objective`` with Simultaneous Perturbation Stochastic Approx.

    SPSA estimates the gradient with only **two** objective evaluations per
    iteration regardless of dimension, which is why it suits expensive
    simulator-in-the-loop calibration. Defaults follow Spall's recommended gain
    sequences. ``bounds`` clamps each parameter to ``[lo, hi]`` if given.

    Pure-Python; no numpy required.
    """
    rng = random.Random(seed)
    x = [float(v) for v in x0]
    n = len(x)

    def clamp(vec: list[float]) -> list[float]:
        if bounds is None:
            return vec
        return [min(max(v, lo), hi) for v, (lo, hi) in zip(vec, bounds)]

    best_x = clamp(list(x))
    best_val = objective(best_x)
    history: list[tuple[list[float], float]] = [(list(best_x), best_val)]

    for k in range(max_iter):
        ak = a / ((k + 1 + 0.1 * max_iter) ** alpha)
        ck = c / ((k + 1) ** gamma)
        # Rademacher perturbation: each component +/-1.
        delta = [1.0 if rng.random() < 0.5 else -1.0 for _ in range(n)]
        x_plus = clamp([x[i] + ck * delta[i] for i in range(n)])
        x_minus = clamp([x[i] - ck * delta[i] for i in range(n)])
        y_plus = objective(x_plus)
        y_minus = objective(x_minus)
        # Gradient estimate and descent step.
        grad = [(y_plus - y_minus) / (2.0 * ck * delta[i]) for i in range(n)]
        x = clamp([x[i] - ak * grad[i] for i in range(n)])

        val = objective(x)
        history.append((list(x), val))
        if val < best_val:
            best_val, best_x = val, list(x)

    return SpsaResult(best_params=best_x, best_value=best_val, history=history)


def coarse_scale_sweep(
    objective: Objective,
    scales: Sequence[float] = (0.6, 0.8, 1.0, 1.2, 1.4),
) -> tuple[float, float]:
    """1-D demand-multiplier sweep. Returns ``(best_scale, best_value)``."""
    evaluated = [(s, objective([s])) for s in scales]
    best_scale, best_val = min(evaluated, key=lambda sv: sv[1])
    return best_scale, best_val


class CalibrationRunner:
    """Glue: run the two-stage calibration and log each stage (§14).

    ``objective`` must encapsulate "regenerate demand → run SUMO → read flows →
    return GOF metric". This class adds the coarse→fine staging and the audit
    trail; it does not know about SUMO directly.
    """

    def __init__(self, cfg: TownConfig, objective: Objective, *, tier: str = "loose"):
        self.cfg = cfg
        self.objective = objective
        self.tier = tier

    def run(self) -> SpsaResult:
        max_iter = int(self.cfg.get("calibration.max_iterations", 50))
        # Stage 1: coarse scaling.
        best_scale, coarse_val = coarse_scale_sweep(self.objective)
        log_run(
            RunRecord(
                kind="calibration",
                town=self.cfg.name,
                network_version=self.cfg.get("network.version"),
                params={"stage": "coarse", "tier": self.tier, "best_scale": best_scale},
                metrics={"objective": coarse_val},
                notes="Coarse demand-scaling sweep.",
            )
        )
        # Stage 2: SPSA refinement around the best coarse scale.
        result = spsa_minimize(
            self.objective, x0=[best_scale], max_iter=max_iter, bounds=[(0.1, 5.0)]
        )
        log_run(
            RunRecord(
                kind="calibration",
                town=self.cfg.name,
                network_version=self.cfg.get("network.version"),
                params={
                    "stage": "spsa",
                    "tier": self.tier,
                    "best_params": result.best_params,
                    "iterations": len(result.history),
                },
                metrics={"objective": result.best_value},
                notes="SPSA refinement of demand parameters minimising flow GOF.",
            )
        )
        return result
