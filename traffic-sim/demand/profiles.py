"""Temporal demand profiles (DESIGN.md §9A).

Each regime ("weekday AM peak", "market day", "festa", …) maps to a demand
**profile**: an overall scaling of the OD/activity demand plus an optional
time-of-day shape (how trips spread across the simulated hour(s)). This is the
knob the calibration loop scales and the scenario engine selects per regime.

Pure-Python and unit-tested; the profile drives the ``scale`` passed to the
demand generators and the depart-time distribution of generated trips.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DemandProfile:
    """A named demand profile.

    * ``scale`` multiplies the base OD volume (peak regimes > 1, off-peak < 1).
    * ``peak_hour_fraction`` is the share of the daily demand in the modelled
      peak hour — used when expanding a daily OD matrix to a peak-hour run.
    * ``weights`` optionally shapes departures across sub-intervals of the run
      (e.g. a build-up to the peak); normalised on access.
    """

    name: str
    scale: float = 1.0
    peak_hour_fraction: float = 0.10
    weights: tuple[float, ...] = field(default=())

    def normalised_weights(self, n_bins: int) -> list[float]:
        """Return departure weights over ``n_bins`` sub-intervals, summing to 1."""
        if not self.weights:
            return [1.0 / n_bins] * n_bins
        # Resample/pad the given weights to n_bins, then normalise.
        w = list(self.weights)[:n_bins]
        if len(w) < n_bins:
            w += [w[-1]] * (n_bins - len(w))
        total = sum(w) or 1.0
        return [x / total for x in w]


# Library of default profiles. A town can override per-regime via config later;
# the regime's `profile` field selects one of these by name.
DEFAULT_PROFILES: dict[str, DemandProfile] = {
    "am_peak":     DemandProfile("am_peak", scale=1.0, peak_hour_fraction=0.12,
                                 weights=(0.6, 1.0, 1.2, 1.0)),
    "school_run":  DemandProfile("school_run", scale=0.9, peak_hour_fraction=0.14,
                                 weights=(0.4, 1.2, 1.4, 0.6)),
    "market":      DemandProfile("market", scale=0.8, peak_hour_fraction=0.09),
    "saturday":    DemandProfile("saturday", scale=0.7, peak_hour_fraction=0.08),
    "summer":      DemandProfile("summer", scale=0.6, peak_hour_fraction=0.08),
    "school_year": DemandProfile("school_year", scale=1.0, peak_hour_fraction=0.12),
    "festa":       DemandProfile("festa", scale=0.5, peak_hour_fraction=0.07),
}


def get_profile(name: str) -> DemandProfile:
    """Return a named profile, falling back to a neutral profile if unknown."""
    return DEFAULT_PROFILES.get(name, DemandProfile(name))
