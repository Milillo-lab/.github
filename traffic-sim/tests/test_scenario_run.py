"""Tests for demand profiles and the scenario-runner orchestration (no SUMO)."""

from pathlib import Path

from common.config import load_config
from demand.profiles import DEFAULT_PROFILES, get_profile
from scenarios.run import ScenarioRunner


def test_profiles_normalise_weights():
    p = get_profile("am_peak")
    w = p.normalised_weights(4)
    assert abs(sum(w) - 1.0) < 1e-9 and len(w) == 4
    # Unknown profile falls back to a neutral, uniform one.
    u = get_profile("nope").normalised_weights(3)
    assert u == [1 / 3, 1 / 3, 1 / 3]


def test_known_profiles_present():
    assert {"am_peak", "school_run", "market", "festa"} <= set(DEFAULT_PROFILES)


def test_scenario_runner_computes_diversion_with_fakes(tmp_path):
    cfg = load_config("config/casamassima.yaml")

    # Fake flows: baseline loads "main"; the closure scenario pushes it to "ring".
    def fake_flows(edgedata_path: Path) -> dict[str, float]:
        return (
            {"main": 1000.0, "ring": 200.0}
            if "baseline" in str(edgedata_path)
            else {"main": 300.0, "ring": 900.0}
        )

    runs: list[str] = []

    def fake_runner(sumo_cfg, work_dir):
        runs.append(str(sumo_cfg.net_file))
        return {"backend": "fake"}

    runner = ScenarioRunner(
        cfg, net_xml="casamassima.v1.net.xml",
        baseline_routes=["base.rou.xml"],
        runner=fake_runner, flows_reader=fake_flows,
        out_dir=tmp_path,
    )
    outcome = runner.run(
        regime="weekday_am_peak",
        intervention="closure",
        intervention_params={"edges": ["main"], "end": 3600},
    )

    # Two runs executed (baseline + scenario); closure is an overlay (no net edit).
    assert len(runs) == 2
    assert outcome.requires_net_edit is False
    # Diversion: 'main' lost ~700, 'ring' gained ~700.
    assert outcome.diversion.top_losers(1)[0].edge == "main"
    assert outcome.diversion.top_gainers(1)[0].edge == "ring"
    assert outcome.summary()["intervention"] == "closure"


def test_scenario_runner_baseline_only(tmp_path):
    cfg = load_config("config/casamassima.yaml")
    runner = ScenarioRunner(
        cfg, net_xml="n.net.xml", baseline_routes=["b.rou.xml"],
        runner=lambda sc, wd: {}, flows_reader=lambda p: {"a": 100.0},
        out_dir=tmp_path,
    )
    outcome = runner.run(regime="market_day", intervention=None)
    assert outcome.intervention is None
    # Baseline vs itself -> zero diversion.
    assert outcome.diversion.net_change == 0.0
