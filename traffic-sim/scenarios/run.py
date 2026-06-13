"""Scenario runner (DESIGN.md §9–§10) — the orchestration that ties it together.

Given a calibrated baseline (net + route files) and an optional intervention +
regime, this:

1. builds the **baseline** SUMO run,
2. applies the intervention (overlay additional-files, or a baked net patch) to
   build the **scenario** run,
3. runs both (via :class:`common.sumorun.SumoRunner`),
4. parses per-edge flows from each, and
5. computes the **diversion map** (the core output) plus headline KPIs.

The orchestration is decoupled from SUMO and the parsers via injectable
callables (``runner``, ``flows_reader``), so the wiring logic is unit-tested with
fakes here; in production the defaults use the real SUMO runner and meandata
parser.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from common.config import TownConfig
from common.runlog import RunRecord, log_run
from common.sumorun import SumoConfig, SumoRunner
from demand.profiles import get_profile
from metrics.diversion import DiversionResult, diversion_map
from metrics.sumo_outputs import edge_flows
from scenarios.interventions import get_intervention
from scenarios.regimes import get_regime

# A runner takes a SumoConfig + work dir and executes it; a flows_reader turns a
# produced edge-data file into edge_id -> hourly flow.
RunnerFn = Callable[[SumoConfig, Path], dict]
FlowsReaderFn = Callable[[Path], dict[str, float]]


@dataclass
class ScenarioOutcome:
    regime: str
    intervention: str | None
    baseline_flows: dict[str, float]
    scenario_flows: dict[str, float]
    diversion: DiversionResult
    requires_net_edit: bool = False
    notes: str = ""
    extra: dict = field(default_factory=dict)

    def summary(self) -> dict:
        d = {"regime": self.regime, "intervention": self.intervention}
        d.update(self.diversion.as_dict())
        return d


class ScenarioRunner:
    def __init__(
        self,
        cfg: TownConfig,
        net_xml: str | Path,
        baseline_routes: list[str | Path],
        *,
        runner: RunnerFn | None = None,
        flows_reader: FlowsReaderFn = edge_flows,
        out_dir: str | Path = "runs/scenarios",
    ) -> None:
        self.cfg = cfg
        self.net_xml = Path(net_xml)
        self.baseline_routes = [Path(p) for p in baseline_routes]
        self._runner = runner or (lambda sc, wd: SumoRunner().run(sc, work_dir=wd))
        self._flows_reader = flows_reader
        self.out_dir = Path(out_dir)

    def _run_one(self, label: str, sumo_cfg: SumoConfig) -> dict[str, float]:
        work = self.out_dir / label
        work.mkdir(parents=True, exist_ok=True)
        self._runner(sumo_cfg, work)
        return self._flows_reader(sumo_cfg.edgedata_output)

    def run(
        self,
        *,
        regime: str = "weekday_am_peak",
        intervention: str | None = None,
        intervention_params: dict | None = None,
    ) -> ScenarioOutcome:
        reg = get_regime(self.cfg, regime)
        profile = get_profile(reg.profile)

        # Baseline run on the unchanged calibrated net.
        base_cfg = SumoConfig(
            net_file=self.net_xml,
            route_files=list(self.baseline_routes),
            edgedata_output=self.out_dir / "baseline" / "edgedata.xml",
            tripinfo_output=self.out_dir / "baseline" / "tripinfo.xml",
        )
        baseline_flows = self._run_one("baseline", base_cfg)

        if intervention is None:
            # Diagnostic baseline-only run (no scenario).
            div = diversion_map(baseline_flows, baseline_flows)
            return ScenarioOutcome(
                regime=regime, intervention=None,
                baseline_flows=baseline_flows, scenario_flows=baseline_flows,
                diversion=div, notes=f"Baseline only (profile scale {profile.scale}).",
            )

        # Apply the intervention -> overlay additional-files or a baked net.
        iv = get_intervention(intervention, self.cfg, **(intervention_params or {}))
        iv_dir = self.out_dir / "scenario"
        result = iv.apply(self.net_xml, iv_dir)

        scen_net = self.net_xml
        if result.requires_net_edit:
            # The net must be re-baked by netconvert before the scenario run; the
            # command is on result.netconvert_cmd. We surface this rather than
            # silently shelling out, so the audit trail captures the derived net.
            scen_net = self._maybe_bake(result)

        scen_cfg = SumoConfig(
            net_file=scen_net,
            route_files=list(self.baseline_routes)
            + ([result.extra_routes] if result.extra_routes else []),
            additional_files=list(result.additional_files),
            edgedata_output=iv_dir / "edgedata.xml",
            tripinfo_output=iv_dir / "tripinfo.xml",
        )
        scenario_flows = self._run_one("scenario", scen_cfg)

        div = diversion_map(baseline_flows, scenario_flows)
        log_run(
            RunRecord(
                kind="scenario",
                town=self.cfg.name,
                network_version=self.cfg.get("network.version"),
                inputs={"regime": regime, "intervention": intervention},
                params=intervention_params or {},
                metrics=div.as_dict(),
                notes=result.description,
            )
        )
        return ScenarioOutcome(
            regime=regime, intervention=intervention,
            baseline_flows=baseline_flows, scenario_flows=scenario_flows,
            diversion=div, requires_net_edit=result.requires_net_edit,
            notes=result.description,
        )

    def _maybe_bake(self, result) -> Path:
        """Run netconvert to bake a net-edit intervention, if SUMO is available.

        Returns the derived net path. Raises with the exact command if netconvert
        is missing, so the analyst can bake it manually and re-run.
        """
        import shutil
        import subprocess

        cmd = result.netconvert_cmd
        out_net = Path(cmd[cmd.index("-o") + 1])
        if shutil.which("netconvert") is None:
            raise RuntimeError(
                "This intervention requires a net edit but netconvert is not "
                f"available. Run it manually:\n  {' '.join(cmd)}"
            )
        subprocess.run(cmd, check=True)
        return out_net
