#!/usr/bin/env python3
"""One-command local SUMO microsimulation → maps (the worked example).

This is the end-to-end pipeline run for real, on a machine with SUMO installed.
It deliberately uses *random* demand (sanity-only, not calibrated), so the
numbers aren't a calibrated study — but the maps it produces are genuine
microsimulation output on the real network, rendered by the exact same
``dashboard`` code the calibrated pipeline uses.

Pipeline:
  1. (optional) build a SUMO net from an OSM file via netconvert
  2. generate random demand (randomTrips)                    [demand.random_baseline]
  3. headless SUMO run with edge-data + tripinfo output      [common.sumorun]
  4. read modelled link flows                                [metrics.sumo_outputs]
  5. net → GeoJSON + per-edge capacities                     [network.net_geojson]
  6. baseline LOS map                                        [dashboard.reporting/map_export]
  7. (optional) close edges → second run → diversion map     [scenarios.interventions.closure]

Requires SUMO ($SUMO_HOME set, sumo/netconvert/randomTrips.py available).

Usage:
    python scripts/run_sumo_demo.py --config config/casamassima.yaml \\
        --net network/nets/casamassima.v1.net.xml --out runs/local_demo \\
        --duration 3600 --close <edge_id> <edge_id>

    # or build the net from OSM first:
    python scripts/run_sumo_demo.py --config config/casamassima.yaml \\
        --osm data/casamassima/osm/casamassima.osm --out runs/local_demo
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running as a script from anywhere in the repo.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.config import load_config  # noqa: E402
from common.sumo import SumoNotFoundError, find_binary  # noqa: E402
from common.sumorun import SumoConfig, SumoRunner  # noqa: E402
from dashboard.map_export import export_html  # noqa: E402
from dashboard.reporting import diversion_layer, los_layer, write_geojson  # noqa: E402
from demand.random_baseline import RandomDemand  # noqa: E402
from metrics.diversion import diversion_map  # noqa: E402
from metrics.sumo_outputs import edge_flows  # noqa: E402
from network.net_geojson import edge_capacities, net_to_geojson  # noqa: E402

LOS_LEGEND = (
    '<div style="position:fixed;bottom:24px;right:12px;z-index:9999;background:white;'
    'padding:8px 10px;border:1px solid #888;border-radius:4px;font:12px sans-serif;">'
    '<b>Level of service</b><br>'
    '<span style="color:#1a9850">█</span> A&nbsp;<span style="color:#91cf60">█</span> B&nbsp;'
    '<span style="color:#d9ef8b">█</span> C&nbsp;<span style="color:#fee08b">█</span> D&nbsp;'
    '<span style="color:#fc8d59">█</span> E&nbsp;<span style="color:#d73027">█</span> F</div>'
)
DIV_LEGEND = (
    '<div style="position:fixed;bottom:24px;right:12px;z-index:9999;background:white;'
    'padding:8px 10px;border:1px solid #888;border-radius:4px;font:12px sans-serif;">'
    '<b>Traffic diversion</b><br><span style="color:#d73027">█</span> more traffic&nbsp;'
    '<span style="color:#1a9850">█</span> relieved&nbsp;<span style="color:#cccccc">█</span> unchanged</div>'
)


def build_net_from_osm(cfg, osm: Path, out_net: Path) -> Path:
    from network.importer import import_osm

    print(f"[1] netconvert: {osm} → {out_net}")
    res = import_osm(cfg, osm, out_net)
    if res.returncode != 0:
        raise SystemExit(f"netconvert failed:\n{res.log}")
    return res.net_xml


def run_sumo(net, routes, out_dir: Path, end: float, additional=None) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    edgedata = out_dir / "edgedata.xml"
    sumo_cfg = SumoConfig(
        net_file=net, route_files=list(routes),
        additional_files=list(additional or []),
        edgedata_output=edgedata, tripinfo_output=out_dir / "tripinfo.xml",
        begin=0, end=end,
    )
    SumoRunner().run(sumo_cfg, work_dir=out_dir)
    return edgedata


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--config", required=True)
    parser.add_argument("--net", default=None, help="existing SUMO .net.xml")
    parser.add_argument("--osm", default=None, help="OSM file to build the net from")
    parser.add_argument("--out", default="runs/local_demo")
    parser.add_argument("--duration", type=float, default=3600.0)
    parser.add_argument("--period", type=float, default=1.5, help="randomTrips period (s)")
    parser.add_argument("--close", nargs="*", default=[], help="edge ids to close (scenario)")
    parser.add_argument("--lane-capacity", type=float, default=600.0)
    args = parser.parse_args(argv)

    try:
        find_binary("sumo")
    except SumoNotFoundError as exc:
        raise SystemExit(f"{exc}\nThis bootstrap needs a local SUMO install.")

    cfg = load_config(args.config)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    # 1. net
    if args.net:
        net = Path(args.net)
    elif args.osm:
        net = build_net_from_osm(cfg, Path(args.osm), out / "net.net.xml")
    else:
        raise SystemExit("Provide --net (existing SUMO net) or --osm (to build one).")

    # 2. random demand
    print("[2] randomTrips: generating sanity demand")
    rd = RandomDemand(cfg, net, out / "demand")
    routes = [r.route_file for r in rd.generate(end=args.duration, period=args.period)]

    # 3-4. baseline run + flows
    print("[3] SUMO baseline run")
    base_flows = edge_flows(run_sumo(net, routes, out / "baseline", args.duration))

    # 5. geometry + capacities
    print("[5] net → GeoJSON")
    geo = net_to_geojson(net, out / "edges.geojson")
    caps = edge_capacities(geo, per_lane_veh_h=args.lane_capacity)
    base_geojson = out / "edges.geojson"

    # 6. baseline LOS map
    print("[6] baseline LOS map")
    write_geojson(los_layer(base_geojson, base_flows, caps, id_prop="id"), out / "los_before.geojson")
    export_html(out / "los_before.geojson", out / "los_before.html", value_prop="los",
                title=f"{cfg.name} — baseline LOS (SUMO, random demand)",
                tooltip_fields=("name", "los", "volume"),
                continuous_legend=False, legend_html=LOS_LEGEND)

    # 7. optional closure scenario → diversion
    if args.close:
        print(f"[7] closure scenario on {args.close} → diversion")
        from scenarios.interventions import get_intervention

        iv = get_intervention("closure", cfg, edges=list(args.close), end=args.duration)
        res = iv.apply(net, out / "scenario")
        scen_routes = routes + ([res.extra_routes] if res.extra_routes else [])
        scen_edgedata = run_sumo(
            net, scen_routes, out / "scenario", args.duration,
            additional=res.additional_files,
        )
        scen_flows = edge_flows(scen_edgedata)
        write_geojson(los_layer(base_geojson, scen_flows, caps, id_prop="id"), out / "los_after.geojson")
        export_html(out / "los_after.geojson", out / "los_after.html", value_prop="los",
                    title=f"{cfg.name} — LOS after closure (SUMO)",
                    tooltip_fields=("name", "los", "volume"),
                    continuous_legend=False, legend_html=LOS_LEGEND)
        div = diversion_map(base_flows, scen_flows, threshold=1.0)
        write_geojson(diversion_layer(base_geojson, div, id_prop="id"), out / "diversion.geojson")
        export_html(out / "diversion.geojson", out / "diversion_map.html", value_prop="delta",
                    title=f"{cfg.name} — traffic diversion (SUMO)",
                    tooltip_fields=("name", "delta"),
                    continuous_legend=False, legend_html=DIV_LEGEND)
        print(f"    diversion: +{div.total_increase:.0f} / {div.total_decrease:.0f} veh·h")

    print(f"\nDone. Open the .html maps under {out}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
