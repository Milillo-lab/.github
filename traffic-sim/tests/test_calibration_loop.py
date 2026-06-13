"""Tests for the generic SPSA optimizer and coarse sweep (calibration.loop)."""

from calibration.loop import coarse_scale_sweep, spsa_minimize


def test_spsa_minimizes_quadratic():
    # Minimum of (x - 3)^2 is at x = 3.
    res = spsa_minimize(lambda x: (x[0] - 3.0) ** 2, x0=[0.0], max_iter=200, seed=1)
    assert abs(res.best_params[0] - 3.0) < 0.2
    assert res.best_value < 0.05


def test_spsa_respects_bounds():
    # True min at x=3 but bounds cap at 2 -> best should sit at the bound.
    res = spsa_minimize(
        lambda x: (x[0] - 3.0) ** 2, x0=[0.0], max_iter=100, bounds=[(0.0, 2.0)], seed=2
    )
    assert 0.0 <= res.best_params[0] <= 2.0


def test_spsa_multidim():
    def f(x):
        return (x[0] - 1.0) ** 2 + (x[1] + 2.0) ** 2

    res = spsa_minimize(f, x0=[0.0, 0.0], max_iter=300, seed=3)
    assert abs(res.best_params[0] - 1.0) < 0.4
    assert abs(res.best_params[1] + 2.0) < 0.4


def test_coarse_sweep_picks_best_scale():
    # Objective minimised at scale 1.0.
    best, val = coarse_scale_sweep(lambda x: abs(x[0] - 1.0))
    assert best == 1.0
    assert val == 0.0
