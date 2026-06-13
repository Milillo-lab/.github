"""Reporting export (DESIGN.md §11): GeoJSON map layers + council-ready PDF.

One-click export of a scenario comparison:
* **GeoJSON layers** — base edges restyled by a per-edge value (LOS grade,
  diversion delta) for GIS / web maps. Pure-Python, runnable, tested.
* **PDF KPI sheet** — a one-page council packet (headline KPIs + diversion
  summary + top gainers/losers) via reportlab. Runnable.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from metrics.congestion import level_of_service

# Colour ramp for LOS A–F (green → red), as hex for web/GIS styling.
LOS_COLORS = {
    "A": "#1a9850", "B": "#91cf60", "C": "#d9ef8b",
    "D": "#fee08b", "E": "#fc8d59", "F": "#d73027",
}


def write_geojson(features: list[dict[str, Any]], path: str | Path) -> Path:
    """Write a list of GeoJSON Features to a FeatureCollection file."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}),
        encoding="utf-8",
    )
    return p


def _load_features(base_geojson: str | Path) -> list[dict[str, Any]]:
    data = json.loads(Path(base_geojson).read_text(encoding="utf-8"))
    return data.get("features", [])


def los_layer(
    base_geojson: str | Path,
    flows: Mapping[str, float],
    capacities: Mapping[str, float],
    *,
    id_prop: str = "id",
) -> list[dict[str, Any]]:
    """Restyle base edge features with a LOS grade + colour from flow vs capacity.

    Features are matched to ``flows``/``capacities`` by their ``id_prop`` property.
    Edges without a flow/capacity are left ungraded (no LOS property added).
    """
    out = []
    for feat in _load_features(base_geojson):
        eid = feat.get("properties", {}).get(id_prop)
        feat = json.loads(json.dumps(feat))  # shallow copy via round-trip
        if eid in flows and eid in capacities and capacities[eid] > 0:
            grade = level_of_service(flows[eid], capacities[eid])
            feat["properties"]["los"] = grade
            feat["properties"]["color"] = LOS_COLORS[grade]
            feat["properties"]["volume"] = flows[eid]
        out.append(feat)
    return out


def diversion_layer(
    base_geojson: str | Path,
    diversion,
    *,
    id_prop: str = "id",
) -> list[dict[str, Any]]:
    """Restyle base edge features with the per-edge diversion delta + colour.

    Gainers are red (more traffic), losers green (relieved); colour intensity
    scales with the magnitude relative to the largest absolute change.
    """
    deltas = {d.edge: d.delta for d in diversion.deltas}
    max_abs = max((abs(v) for v in deltas.values()), default=1.0) or 1.0
    eps = max_abs * 0.01  # treat sub-1% changes as unchanged (neutral)
    out = []
    for feat in _load_features(base_geojson):
        eid = feat.get("properties", {}).get(id_prop)
        feat = json.loads(json.dumps(feat))
        if eid in deltas:
            d = deltas[eid]
            feat["properties"]["delta"] = d
            if d > eps:
                feat["properties"]["color"] = "#d73027"   # gained traffic
            elif d < -eps:
                feat["properties"]["color"] = "#1a9850"   # relieved
            else:
                feat["properties"]["color"] = "#cccccc"   # unchanged
            feat["properties"]["intensity"] = abs(d) / max_abs
        out.append(feat)
    return out


def build_kpi_payload(
    *,
    town: str,
    regime: str,
    intervention: str,
    kpis: dict[str, Any],
    diversion: dict[str, Any],
    top_gainers: list[tuple[str, float]] | None = None,
    top_losers: list[tuple[str, float]] | None = None,
) -> dict[str, Any]:
    """Assemble the structured KPI payload backing both PDF and on-screen panel."""
    return {
        "town": town,
        "regime": regime,
        "intervention": intervention,
        "kpis": kpis,
        "diversion": diversion,
        "top_gainers": top_gainers or [],
        "top_losers": top_losers or [],
    }


def export_pdf(
    payload: dict[str, Any],
    path: str | Path,
    *,
    map_images: dict[str, str | Path] | None = None,
) -> Path:
    """Render a council-ready PDF KPI sheet from a payload (reportlab).

    ``map_images`` optionally embeds rendered map PNGs by caption, e.g.
    ``{"Before (LOS)": "los_before.png", "After (LOS)": "los_after.png",
    "Diversion": "diversion.png"}``. Missing files are skipped gracefully.
    """
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(p), pagesize=A4, title="Traffic DSS report")
    story: list[Any] = []

    story.append(Paragraph(f"Traffic Decision-Support — {payload['town']}", styles["Title"]))
    story.append(Paragraph(
        f"Regime: <b>{payload['regime']}</b> &nbsp;·&nbsp; "
        f"Intervention: <b>{payload['intervention']}</b>",
        styles["Normal"],
    ))
    story.append(Spacer(1, 0.5 * cm))

    story.append(Paragraph("Headline KPIs", styles["Heading2"]))
    kpi_rows = [["Metric", "Value"]] + [
        [k, _fmt(v)] for k, v in payload["kpis"].items()
    ]
    story.append(_table(kpi_rows, colors))
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph("Traffic diversion (network-wide redistribution)", styles["Heading2"]))
    div_rows = [["Metric", "Value"]] + [
        [k, _fmt(v)] for k, v in payload["diversion"].items()
    ]
    story.append(_table(div_rows, colors))
    story.append(Spacer(1, 0.4 * cm))

    if payload.get("top_gainers"):
        story.append(Paragraph("Top streets gaining traffic", styles["Heading3"]))
        story.append(_table(
            [["Edge", "Δ veh/h"]] + [[e, _fmt(v)] for e, v in payload["top_gainers"]],
            colors,
        ))
    if payload.get("top_losers"):
        story.append(Spacer(1, 0.2 * cm))
        story.append(Paragraph("Top streets relieved", styles["Heading3"]))
        story.append(_table(
            [["Edge", "Δ veh/h"]] + [[e, _fmt(v)] for e, v in payload["top_losers"]],
            colors,
        ))

    if map_images:
        story.append(Spacer(1, 0.4 * cm))
        story.append(Paragraph("Maps", styles["Heading2"]))
        for caption, img_path in map_images.items():
            if not Path(img_path).exists():
                continue
            story.append(Paragraph(caption, styles["Heading3"]))
            img = Image(str(img_path))
            # Scale to a max width of ~16 cm, preserving aspect ratio.
            max_w = 16 * cm
            if img.drawWidth > max_w:
                scale = max_w / img.drawWidth
                img.drawWidth *= scale
                img.drawHeight *= scale
            story.append(img)
            story.append(Spacer(1, 0.2 * cm))

    doc.build(story)
    return p


def _table(rows, colors):
    from reportlab.platypus import Table, TableStyle

    t = Table(rows, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#34495e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f4f4")]),
    ]))
    return t


def _fmt(v: Any) -> str:
    if isinstance(v, float):
        return f"{v:,.2f}"
    if isinstance(v, int):
        return f"{v:,}"
    return str(v)
