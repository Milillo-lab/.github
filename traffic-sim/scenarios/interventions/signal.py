"""Intervention: new / retimed traffic signal (DESIGN.md §9B #5)."""

from __future__ import annotations

from pathlib import Path

from scenarios.interventions.base import Intervention, InterventionResult


class SignalChange(Intervention):
    key = "signal"
    label = "New / retimed traffic signal"
    param_help = {
        "junction": "SUMO junction id to signalise or retime",
        "program": "optional explicit TLS program (phases + durations)",
        "action": "'add' a new signal or 'retime' an existing one",
    }

    def validate(self) -> None:
        if not self.params.get("junction"):
            raise ValueError("signal requires a `junction` id")
        action = self.params.get("action", "retime")
        if action not in ("add", "retime"):
            raise ValueError("signal `action` must be 'add' or 'retime'")

    def apply(self, net_xml: str | Path, out_net: str | Path) -> InterventionResult:
        return self._not_implemented(
            "set the junction type to traffic_light and define/replace its "
            "tlLogic (phases + durations) in the plain-XML; for retiming, edit "
            "the existing tlLogic. Validate offsets for coordinated corridors."
        )
