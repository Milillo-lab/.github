"""SUMO additional-file generators for intervention overlays (DESIGN.md §9).

Per the chosen design, interventions are expressed as **additional files**
layered on the immutable calibrated ``.net.xml`` at run time, rather than baked
into a new network. This keeps the calibrated net pristine, makes scenarios
reversible, and avoids a per-scenario ``netconvert``.

These are pure functions that return XML (as ``ElementTree`` Elements / strings),
so they are fully unit-tested without SUMO. The intervention classes call them
and write the result. Geometry-changing interventions (new roads, lane removal)
can't be done as overlays and instead emit a net patch — see
``intervention.base.netconvert_patch``.

SUMO references:
* rerouter / closingReroute — close edges or restrict vehicle classes, with
  optional time intervals (used for closures and all three ZTL flavours).
* tlLogic — override/replace a traffic-light program (signal retiming).
* parkingArea — curb parking capacity.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Sequence


def _indent_write(root: ET.Element, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(p, encoding="utf-8", xml_declaration=True)
    return p


def to_string(root: ET.Element) -> str:
    """Serialise an element to a string (for tests / inspection)."""
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="unicode")


def closing_rerouter(
    edges: Sequence[str],
    *,
    begin: float = 0.0,
    end: float | None = None,
    allow: str | None = None,
    disallow: str | None = "all",
    trigger_edges: Sequence[str] | None = None,
    rid: str = "rr",
) -> ET.Element:
    """Build a ``<rerouter>`` that closes/restricts ``edges`` over an interval.

    * Full closure: ``disallow="all"`` (default).
    * Permit classes (ZTL resident/delivery): pass ``allow="authority delivery"``
      and ``disallow=None``.
    * Time-windowed: set ``begin``/``end`` to the window.

    ``trigger_edges`` are the edges where rerouting is triggered (vehicles
    approaching reroute around the closure). Defaults to the closed edges
    themselves; the analyst can widen coverage upstream for cleaner detours.
    """
    root = ET.Element("additional")
    rr = ET.SubElement(
        root, "rerouter",
        id=rid,
        edges=" ".join(trigger_edges if trigger_edges is not None else edges),
    )
    attrs = {"begin": _fmt(begin)}
    if end is not None:
        attrs["end"] = _fmt(end)
    interval = ET.SubElement(rr, "interval", **attrs)
    for e in edges:
        cr = ET.SubElement(interval, "closingReroute", id=e)
        if allow is not None:
            cr.set("allow", allow)
        elif disallow is not None:
            cr.set("disallow", disallow)
    return root


def tllogic_override(
    tls_id: str,
    phases: Sequence[tuple[int, str]],
    *,
    program_id: str = "diet",
    offset: int = 0,
    ttype: str = "static",
) -> ET.Element:
    """Build a ``<tlLogic>`` additional that overrides a signal program.

    ``phases`` is a sequence of ``(duration_seconds, state_string)`` where the
    state string is SUMO's per-connection signal state (e.g. ``"GGrr"``).
    Loading this as an additional replaces the program of ``tls_id``.
    """
    root = ET.Element("additional")
    tl = ET.SubElement(
        root, "tlLogic", id=tls_id, type=ttype, programID=program_id,
        offset=str(offset),
    )
    for dur, state in phases:
        ET.SubElement(tl, "phase", duration=str(dur), state=state)
    return root


def parking_areas(
    specs: Sequence[tuple[str, str, int]],
    *,
    base_id: str = "pa",
) -> ET.Element:
    """Build ``<parkingArea>`` elements from ``(area_id, lane_id, capacity)``.

    Capacity is the new total roadside capacity for that lane after the change;
    the intervention computes it from the per-segment parking input + delta.
    """
    root = ET.Element("additional")
    for i, (area_id, lane, capacity) in enumerate(specs):
        ET.SubElement(
            root, "parkingArea",
            id=area_id or f"{base_id}_{i}",
            lane=lane,
            roadsideCapacity=str(max(0, capacity)),
        )
    return root


def write(root: ET.Element, path: str | Path) -> Path:
    """Write an overlay element tree to ``path`` (indented, with XML decl)."""
    return _indent_write(root, path)


def _fmt(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else str(x)
