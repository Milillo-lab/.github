"""Emissions KPIs (DESIGN.md §10) — CO2 / NOx, native SUMO output.

SUMO computes per-vehicle/per-edge emissions natively (HBEFA-based models) when
run with ``--emission-output`` or via the edge-data emission attributes. This
module parses that output and aggregates to per-edge and network totals — the
sustainability / funding hook.

The parsing of SUMO's emission XML is straightforward stdlib ``xml`` work;
producing the file requires a SUMO run, so this is wired but exercised against
real output in Phase 1+.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

# Pollutants SUMO reports on <edge>/<lane> elements in edge-data emission output.
POLLUTANTS = ("CO2", "CO", "NOx", "PMx", "HC", "fuel")


def parse_edge_emissions(emission_xml: str | Path) -> dict[str, dict[str, float]]:
    """Parse a SUMO edge-data emission file into ``{edge_id: {pollutant: value}}``.

    Accepts the meandata format where ``<edge>`` elements carry pollutant
    attributes (e.g. ``CO2_abs``, ``NOx_abs``). Values are summed across
    intervals if the file contains more than one.
    """
    path = Path(emission_xml)
    tree = ET.parse(path)
    root = tree.getroot()
    out: dict[str, dict[str, float]] = {}
    for edge in root.iter("edge"):
        eid = edge.get("id")
        if eid is None:
            continue
        bucket = out.setdefault(eid, {})
        for pol in POLLUTANTS:
            for attr in (f"{pol}_abs", pol):
                val = edge.get(attr)
                if val is not None:
                    bucket[pol] = bucket.get(pol, 0.0) + float(val)
                    break
    return out


def network_totals(edge_emissions: dict[str, dict[str, float]]) -> dict[str, float]:
    """Sum per-edge emissions to network totals per pollutant."""
    totals: dict[str, float] = {}
    for bucket in edge_emissions.values():
        for pol, val in bucket.items():
            totals[pol] = totals.get(pol, 0.0) + val
    return totals
