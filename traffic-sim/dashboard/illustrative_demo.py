"""ILLUSTRATIVE demo of the scenario dashboard output (DESIGN.md §10–§11).

⚠️  THE FLOWS HERE ARE SYNTHETIC, NOT SUMO SIMULATION OUTPUT.  ⚠️

This exists only to show the *visual* the dashboard produces — the before/after
LOS maps and the traffic-diversion map — without a SUMO install. Flows are made
up from the real Phase 0 betweenness centrality (more-central edges carry more
traffic), and the "intervention" is a stylised centro-storico ZTL that zeroes
core flow and pushes a share of it onto a surrounding ring. The geometry and
street network are real Casamassima; the numbers are illustrative.

For real results, run the calibrated SUMO pipeline (Phases 1–4) and feed the
parsed flows into the same ``dashboard.reporting`` + ``dashboard.map_export``
functions used here.

Run::

    python -m dashboard.illustrative_demo
"""

from __future__ import annotations

import json
from pathlib import Path

from dashboard.map_export import export_html
from dashboard.reporting import diversion_layer, los_layer, write_geojson
from metrics.diversion import diversion_map

BASE = Path("samples/casamassima_phase0/centrality.geojson")
OUT = Path("samples/illustrative_scenario")

# Stylised hourly capacity (veh/h) by OSM highway class.
CAPACITY = {
    "motorway": 2000, "trunk": 1800, "primary": 1600, "secondary": 1200,
    "tertiary": 900, "unclassified": 800, "residential": 600,
    "living_street": 300, "service": 400,
}
DEFAULT_CAP = 600

CORE_EDGES = 40        # top-N central edges = the pedestrianised centro storico
RING_EDGES = (40, 220)  # rank band that absorbs the displaced traffic
REROUTE_RETENTION = 0.7  # share of displaced trips that reroute (rest suppressed)

LOS_LEGEND = (
    '<div style="position: fixed; bottom: 24px; right: 12px; z-index: 9999; '
    'background: white; padding: 8px 10px; border: 1px solid #888; border-radius: 4px; '
    'font: 12px sans-serif;"><b>Level of service</b><br>'
    '<span style="color:#1a9850">█</span> A &nbsp;'
    '<span style="color:#91cf60">█</span> B &nbsp;'
    '<span style="color:#d9ef8b">█</span> C<br>'
    '<span style="color:#fee08b">█</span> D &nbsp;'
    '<span style="color:#fc8d59">█</span> E &nbsp;'
    '<span style="color:#d73027">█</span> F (oversaturated)</div>'
)
DIVERSION_LEGEND = (
    '<div style="position: fixed; bottom: 24px; right: 12px; z-index: 9999; '
    'background: white; padding: 8px 10px; border: 1px solid #888; border-radius: 4px; '
    'font: 12px sans-serif;"><b>Traffic diversion</b><br>'
    '<span style="color:#d73027">█</span> more traffic (displaced here)<br>'
    '<span style="color:#1a9850">█</span> relieved (less traffic)<br>'
    '<span style="color:#cccccc">█</span> unchanged</div>'
)
BANNER = "  [ILLUSTRATIVE — synthetic flows, NOT SUMO output]"


def _highway(props: dict) -> str:
    h = props.get("highway", "")
    return h[0] if isinstance(h, list) else h


def _capacity(props: dict) -> float:
    return CAPACITY.get(_highway(props), DEFAULT_CAP)


def build_demo() -> dict:
    data = json.loads(BASE.read_text(encoding="utf-8"))
    feats = data["features"]
    cmax = max((f["properties"].get("centrality", 0.0) for f in feats), default=1.0) or 1.0

    # Assign a stable synthetic id + a baseline flow from centrality.
    flows, caps = {}, {}
    for f in feats:
        p = f["properties"]
        eid = f"e{p['rank']}"
        p["id"] = eid
        cap = _capacity(p)
        vc = 0.35 + 0.75 * (p.get("centrality", 0.0) / cmax) ** 0.7  # 0.35..~1.1
        flows[eid] = round(vc * cap)
        caps[eid] = cap

    # Write the base layer (now carrying ids) for the layer builders.
    OUT.mkdir(parents=True, exist_ok=True)
    base_with_id = write_geojson(feats, OUT / "base_edges.geojson")

    # Intervention: pedestrianise the top-CORE_EDGES central edges; redistribute
    # a share of their flow onto the ring band.
    by_rank = {f["properties"]["rank"]: f["properties"]["id"] for f in feats}
    core_ids = [by_rank[r] for r in range(1, CORE_EDGES + 1) if r in by_rank]
    ring_ids = [by_rank[r] for r in range(*RING_EDGES) if r in by_rank]

    scenario = dict(flows)
    displaced = 0.0
    for eid in core_ids:
        displaced += flows[eid] * REROUTE_RETENTION
        scenario[eid] = 0  # pedestrianised
    ring_base_total = sum(flows[e] for e in ring_ids) or 1.0
    for eid in ring_ids:
        share = flows[eid] / ring_base_total
        scenario[eid] = min(round(flows[eid] + displaced * share), round(caps[eid] * 1.3))

    # Layers.
    before = los_layer(base_with_id, flows, caps, id_prop="id")
    after = los_layer(base_with_id, scenario, caps, id_prop="id")
    div = diversion_map(flows, scenario, threshold=1.0)
    div_feats = diversion_layer(base_with_id, div, id_prop="id")

    write_geojson(before, OUT / "los_before.geojson")
    write_geojson(after, OUT / "los_after.geojson")
    write_geojson(div_feats, OUT / "diversion.geojson")

    return {
        "flows": flows, "scenario": scenario, "caps": caps,
        "diversion": div, "n_core": len(core_ids), "n_ring": len(ring_ids),
    }


def render() -> dict:
    info = build_demo()
    tip = ("name", "los", "volume")
    export_html(
        OUT / "los_before.geojson", OUT / "los_before.html", value_prop="los",
        title="Casamassima — BEFORE: level of service" + BANNER,
        tooltip_fields=tip, continuous_legend=False, legend_html=LOS_LEGEND,
    )
    export_html(
        OUT / "los_after.geojson", OUT / "los_after.html", value_prop="los",
        title="Casamassima — AFTER centro-storico ZTL: level of service" + BANNER,
        tooltip_fields=tip, continuous_legend=False, legend_html=LOS_LEGEND,
    )
    export_html(
        OUT / "diversion.geojson", OUT / "diversion_map.html", value_prop="delta",
        title="Casamassima — traffic diversion (ZTL)" + BANNER,
        tooltip_fields=("name", "delta"),
        continuous_legend=False, legend_html=DIVERSION_LEGEND,
    )
    return info


def main() -> int:
    info = render()
    d = info["diversion"]
    print("ILLUSTRATIVE demo rendered to", OUT)
    print(f"  core (pedestrianised) edges: {info['n_core']}, ring edges: {info['n_ring']}")
    print(f"  diversion: +{d.total_increase:.0f} onto ring, {d.total_decrease:.0f} from core")
    print("  maps: los_before.html, los_after.html, diversion_map.html")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
