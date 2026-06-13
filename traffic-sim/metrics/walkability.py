"""Walkability KPIs (DESIGN.md §10).

Two parts:
* **Network accessibility** — walkable reach within N minutes on the pedestrian
  graph. Computed here with networkx (runnable, unit-tested): from an origin
  node, how much of the network is reachable on foot within a time budget.
* **Pedestrian space & delay** — derived from the SUMO pedestrian model output
  (Phase 3); parser scaffolded.

Walkability is what unlocks the road-diet / ZTL value story (§9): the gain side
of an intervention, reported next to its diversion cost.
"""

from __future__ import annotations

import networkx as nx

# Default comfortable walking speed (m/s) ~ 1.4 m/s = 5 km/h.
DEFAULT_WALK_SPEED_MPS = 1.4


def walkable_reach(
    graph: nx.Graph,
    source,
    minutes: float,
    *,
    walk_speed_mps: float = DEFAULT_WALK_SPEED_MPS,
    length_attr: str = "length",
) -> dict:
    """Reachable extent on foot from ``source`` within ``minutes``.

    Uses edge ``length`` (metres) and a constant walking speed to bound a
    shortest-path "ego" subgraph by travel time. Returns the reachable node
    count and the total reachable edge length — a simple accessibility proxy
    that needs no demand model.
    """
    if minutes <= 0:
        raise ValueError("minutes must be positive")
    budget_m = minutes * 60.0 * walk_speed_mps

    # Shortest path lengths (in metres) from source, capped at the budget.
    lengths = nx.single_source_dijkstra_path_length(
        graph, source, cutoff=budget_m, weight=length_attr
    )
    reachable_nodes = set(lengths)
    sub = graph.subgraph(reachable_nodes)
    reachable_edge_len = sum(
        float(data.get(length_attr, 0.0))
        for _, _, data in sub.edges(data=True)
    )
    return {
        "source": source,
        "minutes": minutes,
        "reachable_nodes": len(reachable_nodes),
        "reachable_edge_length_m": reachable_edge_len,
    }


def mean_walkable_reach(
    graph: nx.Graph,
    minutes: float,
    *,
    sample=None,
    walk_speed_mps: float = DEFAULT_WALK_SPEED_MPS,
    length_attr: str = "length",
) -> float:
    """Mean reachable edge length over a set of source nodes (network KPI).

    ``sample`` defaults to all nodes; pass a subset for speed on big graphs.
    """
    nodes = list(sample) if sample is not None else list(graph.nodes)
    if not nodes:
        return 0.0
    total = 0.0
    for n in nodes:
        total += walkable_reach(
            graph, n, minutes, walk_speed_mps=walk_speed_mps, length_attr=length_attr
        )["reachable_edge_length_m"]
    return total / len(nodes)
