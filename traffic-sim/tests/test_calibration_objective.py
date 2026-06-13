"""Test the SUMO-in-the-loop calibration objective with injected fakes."""

from pathlib import Path

from calibration.loop import spsa_minimize
from calibration.objective import FlowGofObjective
from common.config import load_config


def _objective(tmp_path):
    cfg = load_config("config/casamassima.yaml")
    counts = {"e1": 1000.0, "e2": 500.0}

    # Fake pipeline: modelled flow = scale * "true" flow. The optimum is scale=1,
    # where modelled == counts and mean GEH == 0.
    def regenerate(scale: float) -> Path:
        p = tmp_path / f"routes_{scale:.3f}.rou.xml"
        p.write_text(str(scale))
        return p

    def run(routes: Path) -> Path:
        # carry the scale forward via the file content
        out = tmp_path / "edgedata.txt"
        out.write_text(routes.read_text())
        return out

    def read_flows(edgedata: Path):
        scale = float(edgedata.read_text())
        return {"e1": 1000.0 * scale, "e2": 500.0 * scale}

    return FlowGofObjective(
        cfg, counts, regenerate=regenerate, run=run, read_flows=read_flows,
        tier="loose", log=False,
    )


def test_objective_zero_at_truth(tmp_path):
    obj = _objective(tmp_path)
    assert obj([1.0]) == 0.0  # modelled == counts
    assert obj.last_summary.passed is True


def test_objective_penalises_wrong_scale(tmp_path):
    obj = _objective(tmp_path)
    assert obj([2.0]) > 0.0  # over-scaled demand -> nonzero GEH


def test_optimizer_recovers_scale(tmp_path):
    obj = _objective(tmp_path)
    res = spsa_minimize(obj, x0=[0.5], max_iter=120, bounds=[(0.1, 3.0)], seed=7)
    assert abs(res.best_params[0] - 1.0) < 0.15
    assert obj.n_evals > 0
