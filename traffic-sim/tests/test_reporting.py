"""Tests for GeoJSON map layers and PDF export (dashboard.reporting)."""

import json

from dashboard.reporting import (
    build_kpi_payload,
    diversion_layer,
    export_pdf,
    los_layer,
    write_geojson,
)
from metrics.diversion import diversion_map


def _base_geojson(tmp_path):
    features = [
        {"type": "Feature",
         "geometry": {"type": "LineString", "coordinates": [[0, 0], [1, 1]]},
         "properties": {"id": "e1"}},
        {"type": "Feature",
         "geometry": {"type": "LineString", "coordinates": [[1, 1], [2, 2]]},
         "properties": {"id": "e2"}},
    ]
    return write_geojson(features, tmp_path / "base.geojson")


def test_los_layer_grades_and_colours(tmp_path):
    base = _base_geojson(tmp_path)
    layer = los_layer(base, flows={"e1": 50, "e2": 130}, capacities={"e1": 100, "e2": 100})
    by_id = {f["properties"]["id"]: f["properties"] for f in layer}
    assert by_id["e1"]["los"] == "A"      # v/c 0.5
    assert by_id["e2"]["los"] == "F"      # v/c 1.3 oversaturated
    assert by_id["e2"]["color"] == "#d73027"


def test_diversion_layer_colours_gain_and_loss(tmp_path):
    base = _base_geojson(tmp_path)
    div = diversion_map({"e1": 1000, "e2": 100}, {"e1": 400, "e2": 700})
    layer = diversion_layer(base, div)
    by_id = {f["properties"]["id"]: f["properties"] for f in layer}
    assert by_id["e1"]["color"] == "#1a9850"   # lost traffic -> green
    assert by_id["e2"]["color"] == "#d73027"   # gained traffic -> red
    assert 0 <= by_id["e1"]["intensity"] <= 1


def test_export_pdf_writes_a_pdf(tmp_path):
    div = diversion_map({"main": 1000, "ring": 200}, {"main": 400, "ring": 800})
    payload = build_kpi_payload(
        town="Casamassima", regime="weekday_am_peak", intervention="ztl",
        kpis={"mean_tti": 1.34, "total_delay_s": 18200, "los_worst": "E"},
        diversion=div.as_dict(),
        top_gainers=[(d.edge, d.delta) for d in div.top_gainers(3)],
        top_losers=[(d.edge, d.delta) for d in div.top_losers(3)],
    )
    out = export_pdf(payload, tmp_path / "report.pdf")
    assert out.exists()
    # A valid PDF starts with the %PDF magic bytes.
    assert out.read_bytes()[:4] == b"%PDF"


def test_export_pdf_embeds_map_images(tmp_path):
    # A 1x1 PNG so reportlab has a real image to embed; missing files are skipped.
    import base64

    png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
    )
    img = tmp_path / "before.png"
    img.write_bytes(png)
    payload = build_kpi_payload(
        town="Casamassima", regime="am_peak", intervention="closure",
        kpis={"mean_tti": 1.1}, diversion={"net_change": -100.0},
    )
    out = export_pdf(
        payload, tmp_path / "report_maps.pdf",
        map_images={"Before (LOS)": img, "Missing": tmp_path / "nope.png"},
    )
    assert out.exists() and out.read_bytes()[:4] == b"%PDF"
