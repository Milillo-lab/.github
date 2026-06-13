"""Load and validate a per-town YAML config (DESIGN.md §12).

The config is the *only* town-specific input: a new town = a new YAML + its
data, no code changes. This module turns the YAML into a typed, validated
:class:`TownConfig` and surfaces clear errors for the common mistakes
(bad bbox, unknown mode, missing required keys).

Deliberately dependency-light: only PyYAML. No SUMO, no geo stack.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

VALID_MODES = {"car", "pedestrian", "bicycle", "bus"}
VALID_ZTL_FLAVOURS = {"full_pedestrian", "resident_delivery", "time_windowed"}


class ConfigError(ValueError):
    """Raised when a town config is missing required keys or has invalid values."""


@dataclass(frozen=True)
class BBox:
    """Axis-aligned WGS84 bounding box: [min_lon, min_lat, max_lon, max_lat]."""

    min_lon: float
    min_lat: float
    max_lon: float
    max_lat: float

    @classmethod
    def from_list(cls, values: Any) -> "BBox":
        if not isinstance(values, (list, tuple)) or len(values) != 4:
            raise ConfigError(
                "town.osm_bbox must be a list of 4 numbers "
                "[min_lon, min_lat, max_lon, max_lat]"
            )
        try:
            min_lon, min_lat, max_lon, max_lat = (float(v) for v in values)
        except (TypeError, ValueError) as exc:
            raise ConfigError(f"town.osm_bbox values must be numeric: {exc}") from exc
        if not (min_lon < max_lon and min_lat < max_lat):
            raise ConfigError(
                "town.osm_bbox must satisfy min_lon < max_lon and min_lat < max_lat "
                f"(got {values})"
            )
        if not (-180 <= min_lon <= 180 and -180 <= max_lon <= 180):
            raise ConfigError(f"town.osm_bbox longitudes out of range: {values}")
        if not (-90 <= min_lat <= 90 and -90 <= max_lat <= 90):
            raise ConfigError(f"town.osm_bbox latitudes out of range: {values}")
        return cls(min_lon, min_lat, max_lon, max_lat)

    def as_list(self) -> list[float]:
        return [self.min_lon, self.min_lat, self.max_lon, self.max_lat]


@dataclass(frozen=True)
class TownConfig:
    """Typed view of a town config YAML.

    Only the fields the code currently relies on are promoted to attributes;
    everything else stays accessible via :attr:`raw` so the scaffold can grow
    without breaking older configs.
    """

    name: str
    istat_comune_code: str
    bbox: BBox
    modes: list[str]
    raw: dict[str, Any] = field(repr=False)
    source_path: Path | None = field(default=None, repr=False)

    # ---- convenience accessors over `raw` -------------------------------------

    @property
    def hotspot_intersections(self) -> list[dict[str, Any]]:
        return self.raw.get("hotspot_intersections", []) or []

    @property
    def regimes(self) -> dict[str, Any]:
        return self.raw.get("regimes", {}) or {}

    @property
    def data_paths(self) -> dict[str, Any]:
        return self.raw.get("data", {}) or {}

    @property
    def clean_net(self) -> str | None:
        return (self.raw.get("network", {}) or {}).get("clean_net")

    def get(self, dotted_key: str, default: Any = None) -> Any:
        """Fetch a nested value by dotted path, e.g. ``"calibration.loose.geh_target"``."""
        node: Any = self.raw
        for part in dotted_key.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node


def _require(d: dict[str, Any], key: str, ctx: str) -> Any:
    if key not in d or d[key] is None:
        raise ConfigError(f"Missing required config key: {ctx}{key}")
    return d[key]


def load_config(path: str | Path) -> TownConfig:
    """Parse, validate, and return a :class:`TownConfig`.

    Raises :class:`ConfigError` with an actionable message on any problem.
    """
    p = Path(path)
    if not p.exists():
        raise ConfigError(f"Config file not found: {p}")

    try:
        raw = yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"Could not parse YAML {p}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError(f"Config {p} must be a YAML mapping at the top level")

    town = _require(raw, "town", "")
    if not isinstance(town, dict):
        raise ConfigError("`town` must be a mapping")

    name = str(_require(town, "name", "town."))
    istat = str(_require(town, "istat_comune_code", "town."))
    bbox = BBox.from_list(_require(town, "osm_bbox", "town."))

    modes = raw.get("modes", ["car"])
    if not isinstance(modes, list) or not modes:
        raise ConfigError("`modes` must be a non-empty list")
    unknown = sorted(set(modes) - VALID_MODES)
    if unknown:
        raise ConfigError(
            f"Unknown mode(s) {unknown}; valid modes are {sorted(VALID_MODES)}"
        )

    flavour = (raw.get("ztl", {}) or {}).get("default_flavour")
    if flavour is not None and flavour not in VALID_ZTL_FLAVOURS:
        raise ConfigError(
            f"ztl.default_flavour={flavour!r} invalid; "
            f"valid: {sorted(VALID_ZTL_FLAVOURS)}"
        )

    return TownConfig(
        name=name,
        istat_comune_code=istat,
        bbox=bbox,
        modes=list(modes),
        raw=raw,
        source_path=p,
    )


def asdict(cfg: TownConfig) -> dict[str, Any]:
    """Return a plain dict snapshot of the config (for run-log provenance)."""
    return {
        "name": cfg.name,
        "istat_comune_code": cfg.istat_comune_code,
        "bbox": cfg.bbox.as_list(),
        "modes": cfg.modes,
        "source_path": str(cfg.source_path) if cfg.source_path else None,
    }
