"""Goodness-of-fit for traffic-flow calibration (DESIGN.md §8).

The **GEH statistic** is the standard acceptance measure for hourly traffic
volumes (Ciuffo, Punzo & Montanino, JRC). For a modelled flow ``M`` and a
counted flow ``C``::

    GEH = sqrt( 2 * (M - C)^2 / (M + C) )

Rules of thumb: GEH < 5 = good fit (tight tier target on counted links),
5–10 = caution, > 10 = likely error. GEH is intentionally asymmetric and
forgiving of small absolute differences on low flows while penalising large
relative errors on high flows.

This module is pure-Python (stdlib ``math`` only) and unit-tested, so it runs
anywhere — the calibration loop that *produces* the modelled flows needs SUMO,
but grading a set of (modelled, counted) pairs does not.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Mapping


def geh(modelled: float, counted: float) -> float:
    """Return the GEH statistic for one (modelled, counted) flow pair.

    Both flows are hourly volumes (vehicles/hour). If both are zero, the fit is
    perfect and GEH is 0.
    """
    if modelled < 0 or counted < 0:
        raise ValueError("flows must be non-negative")
    denom = modelled + counted
    if denom == 0:
        return 0.0
    return math.sqrt(2.0 * (modelled - counted) ** 2 / denom)


@dataclass
class GofSummary:
    """Aggregate goodness-of-fit over a set of counted links."""

    n: int
    geh_values: dict[str, float]
    mean_geh: float
    pass_fraction: float  # fraction with GEH < threshold
    threshold: float
    rmse: float
    passed: bool  # whether pass_fraction met the required minimum

    def as_dict(self) -> dict[str, float | int | bool | dict]:
        return {
            "n": self.n,
            "mean_geh": self.mean_geh,
            "pass_fraction": self.pass_fraction,
            "threshold": self.threshold,
            "rmse": self.rmse,
            "passed": self.passed,
            "geh_values": self.geh_values,
        }


def gof_summary(
    modelled: Mapping[str, float],
    counted: Mapping[str, float],
    *,
    threshold: float = 5.0,
    required_pass_fraction: float = 0.85,
) -> GofSummary:
    """Summarise fit across links present in **both** mappings.

    Args:
        modelled: link_id -> modelled hourly flow.
        counted:  link_id -> observed hourly flow.
        threshold: GEH threshold for a link to "pass" (5 tight, 10 loose).
        required_pass_fraction: minimum fraction of links that must pass for
            the overall calibration to be considered acceptable.

    Links missing from either mapping are skipped (you can only grade where you
    have a count). Raises ``ValueError`` if there are no common links.
    """
    common = [k for k in modelled if k in counted]
    if not common:
        raise ValueError("no overlapping link ids between modelled and counted")

    geh_values = {k: geh(float(modelled[k]), float(counted[k])) for k in common}
    n = len(common)
    mean_geh = sum(geh_values.values()) / n
    n_pass = sum(1 for g in geh_values.values() if g < threshold)
    pass_fraction = n_pass / n
    rmse = math.sqrt(
        sum((float(modelled[k]) - float(counted[k])) ** 2 for k in common) / n
    )
    return GofSummary(
        n=n,
        geh_values=geh_values,
        mean_geh=mean_geh,
        pass_fraction=pass_fraction,
        threshold=threshold,
        rmse=rmse,
        passed=pass_fraction >= required_pass_fraction,
    )


def travel_time_within_tolerance(
    observed: float, simulated: float, tolerance: float = 0.15
) -> bool:
    """Tight-tier check: simulated travel time within ``±tolerance`` of observed."""
    if observed <= 0:
        raise ValueError("observed travel time must be positive")
    return abs(simulated - observed) / observed <= tolerance


def worst_links(summary: GofSummary, k: int = 5) -> list[tuple[str, float]]:
    """Return the ``k`` links with the highest GEH — where to focus calibration."""
    return sorted(summary.geh_values.items(), key=lambda kv: kv[1], reverse=True)[:k]


def mean_geh(values: Iterable[float]) -> float:
    """Mean of an iterable of GEH values (convenience for ad-hoc use)."""
    vals = list(values)
    return sum(vals) / len(vals) if vals else 0.0
