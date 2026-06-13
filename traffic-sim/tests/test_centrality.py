"""Tests for the Phase 0 betweenness-centrality core (network.centrality)."""

import networkx as nx

from network.centrality import (
    edge_betweenness_criticality,
    rank_edges,
    write_csv,
)


def _bridge_graph() -> nx.Graph:
    # Two clusters joined by a single bridge edge (b, c). The bridge must be the
    # most central edge — every cross-cluster shortest path uses it.
    g = nx.Graph()
    edges = [("a", "b"), ("b", "c"), ("c", "d"), ("a", "e"), ("e", "b"),
             ("c", "f"), ("f", "d")]
    for u, v in edges:
        g.add_edge(u, v, length=1.0, name=f"{u}{v}")
    return g


def test_bridge_edge_is_most_central():
    g = _bridge_graph()
    cent = edge_betweenness_criticality(g, weight="length")
    bridge = cent[("b", "c")] if ("b", "c") in cent else cent[("c", "b")]
    others = [v for k, v in cent.items() if set(k) != {"b", "c"}]
    assert bridge >= max(others)


def test_rank_edges_orders_descending_and_carries_attrs():
    g = _bridge_graph()
    cent = edge_betweenness_criticality(g)
    ranked = rank_edges(g, cent)
    scores = [e.centrality for e in ranked]
    assert scores == sorted(scores, reverse=True)
    assert ranked[0].rank == 1
    # The top edge should carry its 'name' attribute through.
    assert "name" in ranked[0].attrs


def test_multigraph_keys_collapse_to_pairs():
    mg = nx.MultiGraph()
    mg.add_edge("x", "y", length=1.0)
    mg.add_edge("x", "y", length=2.0)  # parallel edge
    mg.add_edge("y", "z", length=1.0)
    cent = edge_betweenness_criticality(mg)
    # Keys are 2-tuples even though the graph is a multigraph.
    assert all(len(k) == 2 for k in cent)


def test_write_csv_roundtrip(tmp_path):
    g = _bridge_graph()
    ranked = rank_edges(g, edge_betweenness_criticality(g))
    out = write_csv(ranked, tmp_path / "rank.csv")
    text = out.read_text(encoding="utf-8")
    assert text.splitlines()[0] == "rank,u,v,centrality,name,highway,length"
    assert len(text.splitlines()) == len(ranked) + 1
