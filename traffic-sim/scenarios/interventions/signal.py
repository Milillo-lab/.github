"""Intervention: new / retimed traffic signal (DESIGN.md §9B #5).

* **Retime** an existing signal — overlay: a ``<tlLogic>`` additional that
  replaces the program of an already-signalised junction.
* **Add** a signal to an unsignalised junction — net edit: the junction type
  must change to ``traffic_light`` (emitted as a node patch).
"""

from __future__ import annotations

from pathlib import Path

from scenarios.interventions import overlays
from scenarios.interventions.base import Intervention, InterventionResult


class SignalChange(Intervention):
    key = "signal"
    label = "New / retimed traffic signal"
    param_help = {
        "junction": "SUMO junction / TLS id",
        "action": "'retime' (overlay) or 'add' (net edit)",
        "phases": "list of [duration_s, state_string] for the program",
        "offset": "program offset (s) for corridor coordination (default 0)",
    }

    def validate(self) -> None:
        if not self.params.get("junction"):
            raise ValueError("signal requires a `junction` id")
        action = self.params.get("action", "retime")
        if action not in ("add", "retime"):
            raise ValueError("signal `action` must be 'add' or 'retime'")
        if action == "retime" and not self.params.get("phases"):
            raise ValueError("retime requires `phases` ([[duration, state], ...])")

    def apply(self, net_xml, out_dir) -> InterventionResult:
        junction = self.params["junction"]
        action = self.params.get("action", "retime")

        if action == "retime":
            phases = [(int(d), str(s)) for d, s in self.params["phases"]]
            root = overlays.tllogic_override(
                junction, phases, offset=int(self.params.get("offset", 0))
            )
            add = overlays.write(root, self._out_path(out_dir, "signal.add.xml"))
            return InterventionResult(
                additional_files=[add],
                description=f"Retimed signal at {junction} ({len(phases)} phases).",
                params=self.params,
            )

        # action == "add": change junction type to traffic_light (net edit).
        patch_path = self._out_path(out_dir, "signal.nod.xml")
        import xml.etree.ElementTree as ET

        root = ET.Element("nodes")
        ET.SubElement(root, "node", id=junction, type="traffic_light")
        ET.indent(root, space="  ")
        Path(patch_path).parent.mkdir(parents=True, exist_ok=True)
        ET.ElementTree(root).write(patch_path, encoding="utf-8", xml_declaration=True)

        out_net = Path(out_dir) / f"{self.cfg.name.lower()}.signal.net.xml"
        import shutil

        exe = shutil.which("netconvert") or "netconvert"
        cmd = [
            exe, "--sumo-net-file", str(net_xml),
            "--node-files", str(patch_path),
            "--tls.guess-signals", "true", "-o", str(out_net),
        ]
        return InterventionResult(
            net_patch=Path(patch_path),
            netconvert_cmd=cmd,
            requires_net_edit=True,
            description=f"Added new signal at {junction}.",
            params=self.params,
        )
