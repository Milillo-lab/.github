"""Interactive map export (DESIGN.md §11) — standalone HTML for the dashboard.

Renders an edge GeoJSON layer (Phase 0 criticality, or a scenario's LOS /
diversion layer) to a self-contained Leaflet map via folium: a real basemap,
edges coloured by a chosen property, hover tooltips, and a colour legend. The
output is a single ``.html`` file the planner can open in any browser — the
print-ready cut is :mod:`network.plot`; this is the explore-able one.

The colour-scaling maths (:func:`normalize`, :func:`color_ramp`) are pure and
unit-tested; only :func:`build_map` / :func:`export_html` need folium.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

# A perceptually-ordered ramp (blue → yellow), as RGB tuples, for criticality.
DEFAULT_RAMP: tuple[tuple[int, int, int], ...] = (
    (13, 8, 135), (126, 3, 168), (204, 71, 120), (248, 149, 64), (240, 249, 33),
)


def normalize(value: float, vmin: float, vmax: float) -> float:
    """Clamp ``value`` to [0, 1] within [vmin, vmax]. Robust to vmin == vmax."""
    if vmax <= vmin:
        return 0.0
    return max(0.0, min(1.0, (value - vmin) / (vmax - vmin)))


def color_ramp(t: float, ramp: Sequence[tuple[int, int, int]] = DEFAULT_RAMP) -> str:
    """Map ``t`` in [0, 1] to a ``#rrggbb`` hex colour by linear interpolation."""
    t = max(0.0, min(1.0, t))
    n = len(ramp) - 1
    pos = t * n
    i = min(int(pos), n - 1)
    frac = pos - i
    (r0, g0, b0), (r1, g1, b1) = ramp[i], ramp[i + 1]
    r = round(r0 + (r1 - r0) * frac)
    g = round(g0 + (g1 - g0) * frac)
    b = round(b0 + (b1 - b0) * frac)
    return f"#{r:02x}{g:02x}{b:02x}"


def colorize(
    features: list[dict[str, Any]],
    value_prop: str,
    *,
    explicit_color_prop: str | None = "color",
) -> tuple[list[dict[str, Any]], float, float]:
    """Attach a ``_color`` property to each feature based on ``value_prop``.

    If a feature already carries ``explicit_color_prop`` (e.g. LOS / diversion
    layers set a categorical colour), that wins; otherwise the numeric
    ``value_prop`` is ramped between the layer's min and max. Returns the
    features plus the (vmin, vmax) used, for the legend.
    """
    vals = [
        f["properties"][value_prop]
        for f in features
        if isinstance(f.get("properties", {}).get(value_prop), (int, float))
    ]
    vmin = min(vals) if vals else 0.0
    vmax = max(vals) if vals else 1.0
    for f in features:
        props = f.setdefault("properties", {})
        if explicit_color_prop and explicit_color_prop in props:
            props["_color"] = props[explicit_color_prop]
        elif value_prop in props:
            props["_color"] = color_ramp(normalize(props[value_prop], vmin, vmax))
        else:
            props["_color"] = "#999999"
    return features, vmin, vmax


def build_map(
    features: list[dict[str, Any]],
    *,
    value_prop: str = "centrality",
    center: tuple[float, float],
    zoom: int = 14,
    title: str = "Traffic model output",
    tooltip_fields: Sequence[str] = ("name", "rank", "centrality"),
    continuous_legend: bool = True,
    legend_html: str | None = None,
):
    """Build a folium Map of the edge layer coloured by ``value_prop``.

    ``continuous_legend`` adds a blue→yellow colour-bar for a numeric layer (the
    default, used by the criticality map). For categorical / diverging layers
    (LOS grades, signed diversion deltas) the features carry their own colours;
    pass ``continuous_legend=False`` and an HTML ``legend_html`` instead.
    """
    import folium
    from branca.colormap import LinearColormap

    features, vmin, vmax = colorize(features, value_prop)
    fmap = folium.Map(location=list(center), zoom_start=zoom, tiles="cartodbpositron")

    folium.GeoJson(
        {"type": "FeatureCollection", "features": features},
        name=value_prop,
        style_function=lambda feat: {
            "color": feat["properties"].get("_color", "#999999"),
            "weight": 3,
            "opacity": 0.85,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=[f for f in tooltip_fields if _has_field(features, f)],
            aliases=[f.capitalize() for f in tooltip_fields if _has_field(features, f)],
            sticky=True,
        ),
    ).add_to(fmap)

    if continuous_legend:
        colormap = LinearColormap(
            [color_ramp(i / 4) for i in range(5)], vmin=vmin, vmax=vmax,
            caption=value_prop,
        )
        colormap.add_to(fmap)
    elif legend_html:
        fmap.get_root().html.add_child(folium.Element(legend_html))
    folium.LayerControl().add_to(fmap)

    title_html = (
        f'<div style="position: fixed; top: 10px; left: 50px; z-index: 9999; '
        f'background: white; padding: 6px 12px; border: 1px solid #888; '
        f'border-radius: 4px; font-family: sans-serif; font-size: 14px;">'
        f'<b>{title}</b></div>'
    )
    fmap.get_root().html.add_child(folium.Element(title_html))
    return fmap


def _has_field(features: list[dict[str, Any]], field: str) -> bool:
    return any(field in f.get("properties", {}) for f in features)


def export_html(
    geojson_path: str | Path,
    out_html: str | Path,
    *,
    value_prop: str = "centrality",
    center: tuple[float, float] | None = None,
    title: str = "Traffic model output",
    tooltip_fields: Sequence[str] = ("name", "rank", "centrality"),
    continuous_legend: bool = True,
    legend_html: str | None = None,
) -> Path:
    """Render a GeoJSON edge file to a standalone interactive HTML map."""
    data = json.loads(Path(geojson_path).read_text(encoding="utf-8"))
    features = data.get("features", [])
    if center is None:
        center = _features_centroid(features)
    fmap = build_map(
        features, value_prop=value_prop, center=center, title=title,
        tooltip_fields=tooltip_fields, continuous_legend=continuous_legend,
        legend_html=legend_html,
    )
    out = Path(out_html)
    out.parent.mkdir(parents=True, exist_ok=True)
    fmap.save(str(out))
    return out


def _features_centroid(features: list[dict[str, Any]]) -> tuple[float, float]:
    """Rough (lat, lon) centroid from LineString coordinates for map centring."""
    xs, ys = [], []
    for f in features:
        for x, y in f.get("geometry", {}).get("coordinates", []):
            xs.append(x)
            ys.append(y)
    if not xs:
        return (0.0, 0.0)
    return (sum(ys) / len(ys), sum(xs) / len(xs))  # folium wants (lat, lon)


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Render an edge GeoJSON to an interactive HTML map.")
    parser.add_argument("geojson", help="input edge GeoJSON (e.g. a centrality / LOS / diversion layer)")
    parser.add_argument("out_html", help="output standalone HTML file")
    parser.add_argument("--value", default="centrality", help="property to colour by")
    parser.add_argument("--title", default="Traffic model output")
    parser.add_argument(
        "--tooltip", default="name,rank,centrality",
        help="comma-separated feature properties to show on hover",
    )
    args = parser.parse_args(argv)
    out = export_html(
        args.geojson, args.out_html, value_prop=args.value, title=args.title,
        tooltip_fields=tuple(f.strip() for f in args.tooltip.split(",") if f.strip()),
    )
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
