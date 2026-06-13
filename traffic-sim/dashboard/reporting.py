"""Reporting export (DESIGN.md §11): GeoJSON layers + council-ready PDF.

One-click export of a scenario comparison: the map layers as GeoJSON (for GIS /
web maps) and a PDF KPI sheet for the council packet.

GeoJSON assembly is pure-Python (stdlib ``json``) and runnable. The PDF builder
is scaffolded — pick a renderer (reportlab / weasyprint) when the KPI panel
content is finalised.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_geojson(features: list[dict[str, Any]], path: str | Path) -> Path:
    """Write a list of GeoJSON Features to a FeatureCollection file."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}),
        encoding="utf-8",
    )
    return p


def build_kpi_payload(
    *,
    town: str,
    regime: str,
    intervention: str,
    kpis: dict[str, Any],
    diversion: dict[str, Any],
) -> dict[str, Any]:
    """Assemble the structured KPI payload that backs both PDF and on-screen panel."""
    return {
        "town": town,
        "regime": regime,
        "intervention": intervention,
        "kpis": kpis,
        "diversion": diversion,
    }


def export_pdf(payload: dict[str, Any], path: str | Path) -> Path:
    """Render a council-ready PDF KPI sheet from a KPI payload.

    Scaffold: choose a renderer (reportlab for programmatic layout, or
    weasyprint to render an HTML/Jinja template) and emit before/after maps +
    the §10 headline KPIs + diversion summary.
    """
    raise NotImplementedError(
        "PDF export is scaffolded. Render `payload` (build_kpi_payload output) "
        "to a one-page council sheet: before/after maps, headline KPIs "
        "(congestion, emissions, walkability), and diversion totals. "
        "See DESIGN.md §11 and docs/ROADMAP.md (Phase 5)."
    )
