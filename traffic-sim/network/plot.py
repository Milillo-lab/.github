"""Render a static criticality map (DESIGN.md §11) from a centrality ranking.

A quick, dependency-light PNG of the betweenness-centrality first-cut for the
council/handoff packet — edges coloured by criticality. Uses OSMnx's plotting
(matplotlib) when the graph is available. The interactive web map is the
dashboard's job (Phase 5); this is the print-ready static cut.
"""

from __future__ import annotations

from pathlib import Path
from typing import Hashable

import networkx as nx

from network.centrality import EdgeRank


def plot_criticality(
    graph: nx.Graph,
    centrality: dict[tuple[Hashable, Hashable], float],
    out_png: str | Path,
    *,
    title: str = "Betweenness-centrality criticality",
    cmap: str = "plasma",
    dpi: int = 200,
) -> Path:
    """Plot ``graph`` with edges coloured by ``centrality`` and save a PNG.

    Requires OSMnx + matplotlib (the ``geo`` extra). Edges are coloured on a
    perceptually-uniform colormap; the most critical roads stand out.
    """
    import matplotlib

    matplotlib.use("Agg")  # headless
    import matplotlib.cm as cm
    import matplotlib.colors as mcolors
    import matplotlib.pyplot as plt
    import osmnx as ox

    values = list(centrality.values())
    vmax = max(values) if values else 1.0
    norm = mcolors.Normalize(vmin=0.0, vmax=vmax)
    colormap = matplotlib.colormaps[cmap]

    edge_colors = []
    for u, v, _k in graph.edges(keys=True) if graph.is_multigraph() else (
        (u, v, None) for u, v in graph.edges()
    ):
        c = centrality.get((u, v), centrality.get((v, u), 0.0))
        edge_colors.append(colormap(norm(c)))

    fig, ax = ox.plot_graph(
        graph,
        edge_color=edge_colors,
        edge_linewidth=1.2,
        node_size=0,
        bgcolor="white",
        show=False,
        close=False,
    )
    ax.set_title(title, color="black", fontsize=11)
    sm = cm.ScalarMappable(norm=norm, cmap=colormap)
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, fraction=0.03, pad=0.02)
    cbar.set_label("edge betweenness centrality", fontsize=8)

    out = Path(out_png)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return out


def annotate_top(ranked: list[EdgeRank], k: int = 10) -> list[str]:
    """Return human-readable labels for the top-``k`` critical streets."""
    out: list[str] = []
    seen: set[str] = set()
    for e in ranked:
        raw = e.attrs.get("name", "")
        # OSMnx stores names as a list when an edge merges several OSM ways.
        name = " / ".join(str(x) for x in raw) if isinstance(raw, list) else str(raw)
        name = name.strip()
        if name and name not in seen:
            seen.add(name)
            out.append(f"{len(out) + 1}. {name} (centrality {e.centrality:.3f})")
        if len(out) >= k:
            break
    return out
