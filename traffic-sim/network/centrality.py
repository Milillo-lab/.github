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


def load_graph(
    cfg: TownConfig,
    *,
    network_type: str = "drive",
    cache: str | Path | None = None,
):
    """Build (or load) the OSM road graph for a town via OSMnx.

    If ``cache`` is given and exists, the graph is loaded from that GraphML file
    (fast, reproducible, offline); otherwise it is downloaded from OSM using the
    config bbox and saved to ``cache`` for next time. Raises a clear error if
    OSMnx is not installed.
    """
    try:
        import osmnx as ox
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise RuntimeError(
            "OSMnx is required to download/load the OSM graph. "
            "Install the geo extra:  pip install -e '.[geo]'"
        ) from exc

    if cache is not None and Path(cache).exists():
        return ox.load_graphml(str(cache))

    b = cfg.bbox
    # OSMnx >=1.9/2.x takes bbox as (left, bottom, right, top) =
    # (min_lon, min_lat, max_lon, max_lat).
    graph = ox.graph_from_bbox(
        bbox=(b.min_lon, b.min_lat, b.max_lon, b.max_lat),
        network_type=network_type,
    )
    if cache is not None:
        Path(cache).parent.mkdir(parents=True, exist_ok=True)
        ox.save_graphml(graph, str(cache))
    return graph


def load_graph_from_sumo_net(net_xml: str | Path) -> nx.DiGraph:
    """Build a NetworkX graph from a cleaned SUMO ``.net.xml`` via sumolib.

    Lets the criticality first-cut run on the *cleaned* network (post-netedit),
    not just raw OSM — so the ranking reflects the corrected one-ways and turn
    bans. Edge ``length`` and ``name`` are carried for weighting and labelling.
    """
    try:
        import sumolib  # type: ignore
    except ImportError as exc:  # pragma: no cover - depends on SUMO install
        raise RuntimeError(
            "sumolib is required to read a SUMO net. It ships with SUMO; ensure "
            "$SUMO_HOME/tools is on PYTHONPATH."
        ) from exc

    net = sumolib.net.readNet(str(net_xml))
    g = nx.DiGraph()
    for edge in net.getEdges():
        u = edge.getFromNode().getID()
        v = edge.getToNode().getID()
        g.add_edge(
            u,
            v,
            id=edge.getID(),
            length=edge.getLength(),
            name=edge.getName() if hasattr(edge, "getName") else "",
            highway=edge.getType(),
        )
    return g


def export_geojson(
    ranked: list[EdgeRank], path: str | Path, *, graph: nx.Graph | None = None
) -> Path:
    """Export the ranking as GeoJSON LineStrings.

    Each edge becomes a feature with its centrality + rank for direct map
    styling. Geometry is taken from the edge's Shapely ``geometry`` attribute
    when present (curved OSMnx edges); otherwise, if ``graph`` is supplied, a
    straight segment is built from the endpoints' ``x``/``y`` node coordinates so
    *every* edge is mapped, not just the curved ones.
    """
    node_xy: dict = {}
    if graph is not None:
        node_xy = {
            n: (d["x"], d["y"])
            for n, d in graph.nodes(data=True)
            if "x" in d and "y" in d
        }

    features = []
    for e in ranked:
        coords = None
        geom = e.attrs.get("geometry")
        if geom is not None:
            try:
                coords = list(geom.coords)
            except Exception:  # noqa: BLE001 - geometry may be a MultiLineString etc.
                coords = None
        if coords is None and e.u in node_xy and e.v in node_xy:
            coords = [node_xy[e.u], node_xy[e.v]]
        if coords is None:
            continue  # no geometry available; CSV remains the complete record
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
    parser.add_argument(
        "--net",
        default=None,
        help="run on a cleaned SUMO .net.xml (via sumolib) instead of downloading OSM",
    )
    parser.add_argument(
        "--cache",
        default=None,
        help="GraphML cache path for the OSM graph (load if present, else save)",
    )
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    weight = None if args.weight.lower() == "none" else args.weight

    if args.net:
        graph = load_graph_from_sumo_net(args.net)
    else:
        graph = load_graph(cfg, cache=args.cache)
    centrality = edge_betweenness_criticality(graph, weight=weight)
    ranked = rank_edges(graph, centrality)

    out_dir = resolve(args.out)
    csv_path = write_csv(ranked, out_dir / "centrality_ranking.csv")
    geojson_path = export_geojson(ranked, out_dir / "centrality.geojson", graph=graph)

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
