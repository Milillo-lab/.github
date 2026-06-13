"""Streamlit planner dashboard (DESIGN.md §11) — skeleton.

Run with::

    streamlit run dashboard/app.py -- --config config/casamassima.yaml

The dashboard is intentionally bounded: it reads a calibrated, versioned model
and lets a planner (1) pick a temporal regime, (2) pick an intervention from the
**locked catalogue**, (3) run it, and (4) read before/after maps + KPIs. It
never exposes model internals or arbitrary edits.

This skeleton wires up the layout and the catalogue/regime selectors against the
real config and catalogue; the map panels and run trigger are marked TODO until
the SUMO run path (Phases 1–4) is complete.
"""

from __future__ import annotations

import argparse
import sys


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/casamassima.yaml")
    # Streamlit passes its own args; ignore unknowns.
    args, _ = parser.parse_known_args(argv)
    return args


def main() -> None:
    try:
        import streamlit as st
    except ImportError:
        sys.stderr.write(
            "Streamlit is not installed. Install the dashboard extra:\n"
            "  pip install -e '.[dashboard]'\n"
        )
        raise SystemExit(1)

    from common.config import load_config
    from scenarios.interventions import list_catalogue
    from scenarios.regimes import load_regimes

    args = _parse_args(sys.argv[1:])
    cfg = load_config(args.config)

    st.set_page_config(page_title=f"Traffic DSS — {cfg.name}", layout="wide")
    st.title(f"Traffic Decision-Support — {cfg.name}")
    st.caption(
        "Pick a baseline regime and an intervention, run it, and read the "
        "network-wide effect. Read-only: the calibrated model cannot be edited here."
    )

    with st.sidebar:
        st.header("Scenario")
        regimes = load_regimes(cfg)
        regime = st.selectbox("Temporal regime", options=sorted(regimes))
        catalogue = list_catalogue()
        labels = {c["label"]: c["key"] for c in catalogue}
        intervention_label = st.selectbox("Intervention", options=list(labels))
        st.session_state["intervention_key"] = labels[intervention_label]
        run = st.button("Run scenario", type="primary")

    col_before, col_after = st.columns(2)
    with col_before:
        st.subheader("Before (baseline)")
        st.info("TODO: render baseline LOS/volume map (pydeck/folium).")
    with col_after:
        st.subheader("After (intervention)")
        st.info("TODO: render intervention map + diversion overlay.")

    st.subheader("KPI summary")
    st.info(
        "TODO: congestion (delay, TTI, LOS), emissions (CO2/NOx), walkability, "
        "and the diversion totals once the SUMO run path is wired (Phases 1–4)."
    )

    if run:
        st.warning(
            f"Run requested: regime={regime}, "
            f"intervention={st.session_state['intervention_key']}. "
            "Execution path lands in Phase 5 (depends on Phases 1–4)."
        )


if __name__ == "__main__":
    main()
