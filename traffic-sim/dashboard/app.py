"""Streamlit planner dashboard (DESIGN.md §11).

Run with::

    streamlit run dashboard/app.py -- --config config/casamassima.yaml

A **read-and-explore** interface: the planner (1) picks a temporal regime,
(2) picks an intervention from the **locked catalogue**, (3) runs it, and (4)
reads a before/after criticality map, a diversion map, and a KPI panel. It never
exposes model internals or arbitrary edits.

The data-prep helpers (:func:`load_base_layer`, :func:`run_scenario`) are plain
functions so they're importable/testable; only :func:`main` needs Streamlit.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from common.config import TownConfig, load_config


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/casamassima.yaml")
    parser.add_argument("--base-layer", default="samples/casamassima_phase0/centrality.geojson")
    args, _ = parser.parse_known_args(argv)
    return args


def load_base_layer(path: str | Path) -> dict:
    """Load a base edge GeoJSON layer (e.g. the Phase 0 criticality map)."""
    p = Path(path)
    if not p.exists():
        return {"type": "FeatureCollection", "features": []}
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> None:
    try:
        import pydeck as pdk
        import streamlit as st
    except ImportError:
        sys.stderr.write(
            "Streamlit/pydeck not installed. Install the dashboard extra:\n"
            "  pip install -e '.[dashboard]'\n"
        )
        raise SystemExit(1)

    from scenarios.interventions import list_catalogue
    from scenarios.regimes import load_regimes

    args = _parse_args(sys.argv[1:])
    cfg = load_config(args.config)
    base = load_base_layer(args.base_layer)

    st.set_page_config(page_title=f"Traffic DSS — {cfg.name}", layout="wide")
    st.title(f"Traffic Decision-Support — {cfg.name}")
    st.caption(
        "Pick a baseline regime and an intervention, run it, and read the "
        "network-wide effect. Read-only: the calibrated model cannot be edited here."
    )

    with st.sidebar:
        st.header("Scenario")
        regime = st.selectbox("Temporal regime", options=sorted(load_regimes(cfg)))
        labels = {c["label"]: c["key"] for c in list_catalogue()}
        intervention_label = st.selectbox("Intervention", options=list(labels))
        intervention_key = labels[intervention_label]
        run = st.button("Run scenario", type="primary")

    def deck(features: list[dict], color_prop: str | None) -> "pdk.Deck":
        layer = pdk.Layer(
            "GeoJsonLayer",
            {"type": "FeatureCollection", "features": features},
            get_line_color="properties.color" if color_prop else [30, 80, 200],
            line_width_min_pixels=1.5,
            pickable=True,
        )
        return pdk.Deck(
            layers=[layer],
            map_style=None,
            initial_view_state=pdk.ViewState(
                latitude=(cfg.bbox.min_lat + cfg.bbox.max_lat) / 2,
                longitude=(cfg.bbox.min_lon + cfg.bbox.max_lon) / 2,
                zoom=13,
            ),
        )

    col_before, col_after = st.columns(2)
    with col_before:
        st.subheader("Before (baseline criticality)")
        st.pydeck_chart(deck(base.get("features", []), None))
    with col_after:
        st.subheader("After (intervention + diversion)")
        st.info("Run a scenario to compute the diversion overlay (needs SUMO).")

    st.subheader("KPI summary")
    st.info(
        "Congestion (delay, TTI, LOS), emissions (CO₂/NOₓ), walkability, and the "
        "diversion totals appear here after a run. One-click GeoJSON + PDF export "
        "via dashboard.reporting."
    )

    if run:
        st.warning(
            f"Requested regime={regime}, intervention={intervention_key}. "
            "Wire scenarios.run.ScenarioRunner to a calibrated net + routes and a "
            "SUMO install to execute (Phases 1–4 provide the pieces)."
        )


if __name__ == "__main__":
    main()
