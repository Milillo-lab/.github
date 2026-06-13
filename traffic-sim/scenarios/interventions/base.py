"""Intervention base class + result contract (DESIGN.md §9B).

Every intervention is a **parameterized network transform**. Per the project's
design decision, transforms are expressed as **SUMO additional-file overlays**
layered on the immutable calibrated ``.net.xml`` wherever possible (closures,
ZTL, parking, signal retiming) — reversible, fast, and they can't corrupt the
calibrated baseline. Geometry/topology changes that an overlay can't express
(new roads, lane removal, one-way flips, adding a brand-new signal) instead emit
a **netconvert patch** (plain-XML edge/node/connection fragment) that bakes a
derived net, and set ``requires_net_edit=True``.

The diversion map (§10) is then computed by the metrics layer from
baseline-vs-intervention edge flows.
"""

from __future__ import annotations

import abc
import shutil
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from common.config import TownConfig


@dataclass
class InterventionResult:
    """Outcome of applying an intervention.

    * ``additional_files`` — overlay XML to pass to SUMO via ``--additional-files``
      on top of the unchanged calibrated net (the common case).
    * ``net_patch`` + ``netconvert_cmd`` — for geometry changes: a plain-XML patch
      and the ``netconvert`` command that bakes a derived net.
    * ``extra_routes`` — induced/removed demand (e.g. new development, park-and-walk).
    """

    additional_files: list[Path] = field(default_factory=list)
    net_patch: Path | None = None
    netconvert_cmd: list[str] | None = None
    extra_routes: Path | None = None
    requires_net_edit: bool = False
    description: str = ""
    params: dict[str, Any] = field(default_factory=dict)


class Intervention(abc.ABC):
    """Abstract parameterized network transform.

    Subclasses set :attr:`key` / :attr:`label`, implement :meth:`validate` and
    :meth:`apply`. Parameters are keyword args validated at construction so the
    dashboard can surface errors before a run.
    """

    key: str = "base"
    label: str = "Intervention"
    param_help: dict[str, str] = {}

    def __init__(self, cfg: TownConfig, **params: Any) -> None:
        self.cfg = cfg
        self.params = params
        self.validate()

    def validate(self) -> None:
        """Validate ``self.params``. Override; default accepts anything."""
        return None

    @abc.abstractmethod
    def apply(self, net_xml: str | Path, out_dir: str | Path) -> InterventionResult:
        """Produce overlay/patch artifacts for this intervention into ``out_dir``."""
        raise NotImplementedError

    # ── helpers shared by concrete interventions ────────────────────────────

    def _out_path(self, out_dir: str | Path, suffix: str) -> Path:
        d = Path(out_dir)
        d.mkdir(parents=True, exist_ok=True)
        return d / f"{self.cfg.name.lower()}.{self.key}.{suffix}"

    @staticmethod
    def write_edge_patch(edge_attrs: dict[str, dict[str, Any]], path: str | Path) -> Path:
        """Write a netconvert edge patch: ``<edges><edge id=.. attr=../></edges>``.

        ``edge_attrs`` maps edge id -> attributes to override (e.g.
        ``{"e1": {"numLanes": "1"}}``). netconvert applies this on top of an
        existing net via ``--edge-files`` to bake a derived net.
        """
        root = ET.Element("edges")
        for eid, attrs in edge_attrs.items():
            el = ET.SubElement(root, "edge", id=eid)
            for k, v in attrs.items():
                el.set(k, str(v))
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        ET.indent(root, space="  ")
        ET.ElementTree(root).write(p, encoding="utf-8", xml_declaration=True)
        return p

    @staticmethod
    def netconvert_patch_command(
        net_xml: str | Path, edge_patch: str | Path, out_net: str | Path
    ) -> list[str]:
        """Build the ``netconvert`` command that bakes an edge patch into a net."""
        exe = shutil.which("netconvert") or "netconvert"
        return [
            exe,
            "--sumo-net-file", str(net_xml),
            "--edge-files", str(edge_patch),
            "-o", str(out_net),
        ]
