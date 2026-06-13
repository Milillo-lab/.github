"""Tests for the runnable metrics: diversion, congestion, walkability."""

import networkx as nx
import pytest

from metrics.congestion import delay, level_of_service, travel_time_index
from metrics.diversion import diversion_map
from metrics.walkability import walkable_reach


# ── diversion ────────────────────────────────────────────────────────────────


def test_diversion_tracks_gainers_and_losers():
    baseline = {"main": 1000, "side": 100, "ring": 200}
    scenario = {"main": 400, "side": 100, "ring": 800}  # main -> ring
    res = diversion_map(baseline, scenario)
    assert res.n_increased == 1  # ring
    assert res.n_decreased == 1  # main
    assert res.top_gainers(1)[0].edge == "ring"
    assert res.top_losers(1)[0].edge == "main"
    assert res.total_increase == 600
    assert res.total_decrease == -600


def test_diversion_handles_new_and_emptied_edges():
    res = diversion_map({"old": 500}, {"new": 500})
    edges = {d.edge: d for d in res.deltas}
    assert edges["old"].scenario == 0.0
    assert edges["new"].baseline == 0.0
    assert edges["new"].pct_change is None  # was zero baseline


# ── congestion ───────────────────────────────────────────────────────────────


def test_travel_time_index_and_delay():
    assert travel_time_index(150, 100) == 1.5
    assert delay(150, 100) == 50
    assert delay(80, 100) == 0  # floored at zero


def test_level_of_service_bands():
    assert level_of_service(50, 100) == "A"   # v/c 0.5
    assert level_of_service(85, 100) == "D"   # v/c 0.85
    assert level_of_service(100, 100) == "E"  # v/c 1.0
    assert level_of_service(130, 100) == "F"  # oversaturated


def test_los_rejects_zero_capacity():
    with pytest.raises(ValueError):
        level_of_service(10, 0)


# ── walkability ──────────────────────────────────────────────────────────────


def test_walkable_reach_respects_time_budget():
    g = nx.path_graph(["o", "a", "b", "c"])
    for u, v in g.edges:
        g[u][v]["length"] = 100.0  # 100 m per edge
    # At 1.4 m/s, 1.5 min = 126 m -> reaches 'a' (100 m) but not 'b' (200 m).
    reach = walkable_reach(g, "o", minutes=1.5)
    assert reach["reachable_nodes"] == 2  # o and a
    # 5 minutes = 420 m -> whole path reachable.
    reach5 = walkable_reach(g, "o", minutes=5.0)
    assert reach5["reachable_nodes"] == 4
