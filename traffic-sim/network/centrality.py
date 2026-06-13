"""Phase 0 — free criticality first-cut via betweenness centrality (DESIGN.md §10).

Betweenness centrality on the *raw* road graph (no demand model, no SUMO) gives
an instant "critical-road" map: edges that lie on many shortest paths are
structural bottlenecks. It is also used to **site the manual traffic counts**
(§5, §8) — count where the network says traffic concentrates.

Design:
* The numeric core (:func:`edge_betweenness_criticality`,
  :func:`rank_edges`) works on any ``networkx`` graph and is fully unit-tested
  here without OSMnx.
* The IO layer (:func:`load_graph`, :func:`export_geojson`) uses OSMnx /
  GeoPandas when available, and is import-guarded so the core stays usable in a
  minimal environment.

CLI::

    python -m network.centrality --config config/casamassima.yaml --out runs/phase0/
"""

from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Hashable

import networkx as nx

from common.config import TownConfig, load_config
from common.paths import resolve
from common.runlog import RunRecord, log_run


# ── numeric core (pure networkx; no geo deps) ───────────────────────────────


def edge_betweenness_criticality(
    graph: nx.Graph,
    *,
    weight: str | None = "length",
    normalized: bool = True,
) -> dict[tuple[Hashable, Hashable], float]:
    """Return edge betweenness centrality keyed by edge.

    ``weight`` is the edge attribute used as path cost (default ``"length"``,
    the OSMnx convention). Pass ``None`` for hop-count shortest paths. Higher
    score = more shortest paths traverse the edge = more structurally critical.
    """
    # networkx returns keys as (u, v) for Graph/DiGraph and (u, v, k) for
    # multigraphs; we normalise to a 2-tuple for downstream ranking.
    raw = nx.edge_betweenness_centrality(graph, weight=weight, normalized=normalized)
    out: dict[tuple[Hashable, Hashable], float] = {}
    for key, value in raw.items():
        u, v = key[0], key[1]
        out[(u, v)] = out.get((u, v), 0.0) + value
    return out


@dataclass
class EdgeRank:
    """A ranked edge with its criticality score and any carried attributes."""

    rank: int
    u: Hashable
    v: Hashable
    centrality: float
    attrs: dict[str, Any]


def rank_edges(
    graph: nx.Graph,
    centrality: dict[tuple[Hashable, Hashable], float],
) -> list[EdgeRank]:
    """Sort edges by descending centrality into :class:`EdgeRank` records.

    Attributes (street name, highway class, length, …) are pulled from the
    graph so the output is directly mappable / human-readable.
    """
    ordered = sorted(centrality.items(), key=lambda kv: kv[1], reverse=True)
    ranked: list[EdgeRank] = []
    for i, ((u, v), score) in enumerate(ordered, start=1):
        attrs: dict[str, Any] = {}
        if graph.has_edge(u, v):
            data = graph.get_edge_data(u, v)
            # multigraph -> pick the first parallel edge's data
            if isinstance(data, dict) and data and all(
                isinstance(k, int) for k in data
            ):
                data = next(iter(data.values()))
            attrs = dict(data or {})
        ranked.append(
            EdgeRank(rank=i, u=u, v=v, centrality=score, attrs=attrs)
        )
    return ranked


def write_csv(ranked: list[EdgeRank], path: str | Path, *, name_attr: str = "name") -> Path:
    """Write the ranking to CSV (rank, u, v, centrality, name, highway, length)."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", "u", "v", "centrality", "name", "highway", "length"])
        for e in ranked:
            w.writerow(
                [
                    e.rank,
                    e.u,
                    e.v,
                    f"{e.centrality:.8f}",
                    e.attrs.get(name_attr, ""),
                    e.attrs.get("highway", ""),
                    e.attrs.get("length", ""),
                ]
            )
    return p


# ── IO layer (OSMnx / GeoPandas; import-guarded) ────────────────────────────


def load_graph(cfg: TownConfig, *, network_type: str = "drive"):
    """Build (or load) the road graph for a town.

    Prefers a previously saved GraphML next to the cleaned net; otherwise
    downloads from OSM via OSMnx using the config bbox. Raises a clear error if
    OSMnx is not installed.
    """
    try:
        import osmnx as ox
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise RuntimeError(
            "OSMnx is required to download/load the OSM graph. "
            "Install the geo extra:  pip install -e '.[geo]'"
        ) from exc

    b = cfg.bbox
    # OSMnx >=1.9 takes bbox as (left, bottom, right, top) = (min_lon, min_lat, max_lon, max_lat)
    return ox.graph_from_bbox(
        bbox=(b.min_lon, b.min_lat, b.max_lon, b.max_lat),
        network_type=network_type,
    )


def export_geojson(ranked: list[EdgeRank], path: str | Path) -> Path:
    """Export the ranking as GeoJSON LineStrings if geometry is present.

    Edges carrying a Shapely ``geometry`` attribute (OSMnx graphs do) are
    written as features with their centrality + rank for direct map styling.
    Edges without geometry are skipped (the CSV remains the complete record).
    """
    features = []
    for e in ranked:
        geom = e.attrs.get("geometry")
        if geom is None:
            continue
        try:
            coords = list(geom.coords)
        except Exception:  # noqa: BLE001 - geometry may be a MultiLineString etc.
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[float(x), float(y)] for x, y in coords],
                },
                "properties": {
                    "rank": e.rank,
                    "centrality": e.centrality,
                    "name": e.attrs.get("name", ""),
                    "highway": e.attrs.get("highway", ""),
                },
            }
        )
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}),
        encoding="utf-8",
    )
    return p


# ── CLI ─────────────────────────────────────────────────────────────────────


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--config", required=True, help="path to town YAML config")
    parser.add_argument("--out", default="runs/phase0", help="output directory")
    parser.add_argument(
        "--weight",
        default="length",
        help="edge weight attribute for shortest paths (or 'none' for hop count)",
    )
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    weight = None if args.weight.lower() == "none" else args.weight

    graph = load_graph(cfg)
    centrality = edge_betweenness_criticality(graph, weight=weight)
    ranked = rank_edges(graph, centrality)

    out_dir = resolve(args.out)
    csv_path = write_csv(ranked, out_dir / "centrality_ranking.csv")
    geojson_path = export_geojson(ranked, out_dir / "centrality.geojson")

    run_id = log_run(
        RunRecord(
            kind="centrality",
            town=cfg.name,
            network_version=cfg.get("network.version"),
            inputs={"config": str(cfg.source_path), "bbox": cfg.bbox.as_list()},
            params={"weight": args.weight, "n_edges": len(ranked)},
            metrics={"top_centrality": ranked[0].centrality if ranked else None},
            notes="Phase 0 betweenness-centrality criticality first-cut.",
        )
    )

    print(f"Ranked {len(ranked)} edges.")
    print(f"  CSV     -> {csv_path}")
    print(f"  GeoJSON -> {geojson_path}")
    print(f"  run_id  -> {run_id}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
