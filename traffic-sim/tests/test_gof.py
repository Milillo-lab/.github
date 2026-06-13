"""Tests for GEH / goodness-of-fit (calibration.gof)."""

import math

import pytest

from calibration.gof import (
    geh,
    gof_summary,
    travel_time_within_tolerance,
    worst_links,
)


def test_geh_perfect_match_is_zero():
    assert geh(1000, 1000) == 0.0
    assert geh(0, 0) == 0.0


def test_geh_known_value():
    # M=200, C=100 -> sqrt(2*100^2/300) = sqrt(20000/300) ≈ 8.165
    assert math.isclose(geh(200, 100), math.sqrt(2 * 100**2 / 300), rel_tol=1e-9)


def test_geh_symmetric():
    assert math.isclose(geh(200, 100), geh(100, 200))


def test_geh_rejects_negative():
    with pytest.raises(ValueError):
        geh(-1, 100)


def test_gof_summary_pass_and_fail():
    modelled = {"a": 100, "b": 105, "c": 500, "d": 50}
    counted = {"a": 100, "b": 100, "c": 480, "d": 200}  # d is way off
    s = gof_summary(modelled, counted, threshold=5.0, required_pass_fraction=0.75)
    assert s.n == 4
    # a, b, c should pass GEH<5; d should fail badly.
    assert s.geh_values["a"] == 0.0
    assert s.geh_values["d"] > 5.0
    assert s.pass_fraction == 0.75
    assert s.passed is True
    # Worst link is d.
    assert worst_links(s, 1)[0][0] == "d"


def test_gof_summary_no_overlap_raises():
    with pytest.raises(ValueError):
        gof_summary({"a": 1}, {"b": 1})


def test_travel_time_tolerance():
    assert travel_time_within_tolerance(100, 110, 0.15) is True
    assert travel_time_within_tolerance(100, 120, 0.15) is False
