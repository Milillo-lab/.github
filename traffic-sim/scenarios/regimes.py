"""Temporal demand regimes (DESIGN.md §9A).

A regime couples a **demand profile** (which diurnal shape / scaling to apply)
with an **edge-closure set** (streets blocked for that regime, e.g. market
square on market day, the festa streets on a town holiday). Regimes are defined
in the town config under ``regimes:`` and resolved here.
"""

from __future__ import annotations

from dataclasses import dataclass

from common.config import TownConfig


@dataclass(frozen=True)
class Regime:
    """A resolved temporal regime."""

    name: str
    profile: str
    closures: list[str]


def load_regimes(cfg: TownConfig) -> dict[str, Regime]:
    """Resolve all regimes declared in the town config."""
    out: dict[str, Regime] = {}
    for name, spec in cfg.regimes.items():
        spec = spec or {}
        out[name] = Regime(
            name=name,
            profile=spec.get("profile", name),
            closures=list(spec.get("closures", []) or []),
        )
    return out


def get_regime(cfg: TownConfig, name: str) -> Regime:
    regimes = load_regimes(cfg)
    if name not in regimes:
        raise KeyError(
            f"Unknown regime {name!r}. Available: {sorted(regimes)}"
        )
    return regimes[name]
