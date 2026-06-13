"""Convert a SUMO ``.net.xml`` to GeoJSON edge features (via sumolib).

A SUMO net stores edge geometry in projected (x, y) metres; the dashboard maps
want lon/lat LineStrings. This converts each edge's shape to WGS84 and emits a
FeatureCollection keyed by SUMO edge id, so per-edge SUMO outputs (flows, LOS,
diversion) join straight onto the geometry for mapping.

Requires sumolib (ships with SUMO). Import-guarded so the module is safe to
import without SUMO; the error is raised only when conversion is attempted.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def net_to_geojson(net_xml: str | Path, out_path: str | Path | None = None) -> dict[str, Any]:
    """Return (and optionally write) a GeoJSON FeatureCollection for the net.

    Each feature: a LineString in lon/lat with properties ``id`` (SUMO edge id),
    ``name``, ``highway`` (edge type), ``numLanes``, ``speed``, ``length``.
    """
    try:
        import sumolib  # type: ignore
    except ImportError as exc:  # pragma: no cover - depends on SUMO install
        raise RuntimeError(
            "sumolib is required to read a SUMO net. It ships with SUMO; ensure "
            "$SUMO_HOME/tools is on PYTHONPATH."
        ) from exc

    net = sumolib.net.readNet(str(net_xml))
    features: list[dict[str, Any]] = []
    for edge in net.getEdges():
        coords = [net.convertXY2LonLat(x, y) for x, y in edge.getShape()]
        if len(coords) < 2:
            continue
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": [[float(lon), float(lat)] for lon, lat in coords],
            },
            "properties": {
                "id": edge.getID(),
                "name": edge.getName() if hasattr(edge, "getName") else "",
                "highway": edge.getType(),
                "numLanes": edge.getLaneNumber(),
                "speed": edge.getSpeed(),
                "length": edge.getLength(),
            },
        })
    fc = {"type": "FeatureCollection", "features": features}
    if out_path is not None:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(fc), encoding="utf-8")
    return fc


def edge_capacities(
    geojson: dict[str, Any], *, per_lane_veh_h: float = 600.0
) -> dict[str, float]:
    """Estimate per-edge hourly capacity = numLanes × per-lane capacity.

    A coarse but standard first cut for LOS grading; the calibrated model can
    refine per-class capacities later.
    """
    caps: dict[str, float] = {}
    for f in geojson.get("features", []):
        p = f["properties"]
        caps[p["id"]] = max(1, int(p.get("numLanes", 1))) * per_lane_veh_h
    return caps
