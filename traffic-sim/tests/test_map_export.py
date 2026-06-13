"""Tests for the interactive-map colour-scaling helpers (dashboard.map_export)."""

from dashboard.map_export import color_ramp, colorize, normalize


def test_normalize_clamps_and_scales():
    assert normalize(5, 0, 10) == 0.5
    assert normalize(-1, 0, 10) == 0.0   # clamped low
    assert normalize(99, 0, 10) == 1.0   # clamped high
    assert normalize(3, 5, 5) == 0.0     # degenerate range -> 0


def test_color_ramp_endpoints_and_hex_format():
    lo = color_ramp(0.0)
    hi = color_ramp(1.0)
    assert lo.startswith("#") and len(lo) == 7
    assert hi.startswith("#") and len(hi) == 7
    assert lo != hi


def test_colorize_numeric_ramp_min_max():
    feats = [
        {"properties": {"centrality": 0.0}},
        {"properties": {"centrality": 1.0}},
        {"properties": {}},  # missing value -> grey
    ]
    out, vmin, vmax = colorize(feats, "centrality")
    assert (vmin, vmax) == (0.0, 1.0)
    assert out[0]["properties"]["_color"] != out[1]["properties"]["_color"]
    assert out[2]["properties"]["_color"] == "#999999"


def test_colorize_prefers_explicit_color():
    feats = [{"properties": {"delta": 50, "color": "#d73027"}}]
    out, _, _ = colorize(feats, "delta")
    # Categorical layers (LOS/diversion) carry their own colour; it wins.
    assert out[0]["properties"]["_color"] == "#d73027"
