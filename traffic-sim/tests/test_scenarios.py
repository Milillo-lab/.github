"""Tests for the locked intervention catalogue and regimes."""

import pytest

from common.config import load_config
from scenarios.interventions import CATALOGUE, get_intervention, list_catalogue
from scenarios.regimes import get_regime, load_regimes


@pytest.fixture(scope="module")
def cfg():
    return load_config("config/casamassima.yaml")


def test_catalogue_has_all_seven_interventions():
    keys = set(CATALOGUE)
    assert keys == {
        "one_way", "road_diet", "parking", "ztl", "signal", "closure", "new_dev"
    }


def test_list_catalogue_exposes_label_and_key():
    items = list_catalogue()
    assert all("key" in i and "label" in i for i in items)


def test_get_unknown_intervention_is_locked(cfg):
    with pytest.raises(KeyError, match="locked catalogue"):
        get_intervention("teleporter", cfg)


def test_intervention_validation_runs_on_construction(cfg):
    # one_way needs a non-empty edges list.
    with pytest.raises(ValueError, match="edges"):
        get_intervention("one_way", cfg)
    # Valid params construct fine.
    iv = get_intervention("one_way", cfg, edges=["e1", "e2"])
    assert iv.key == "one_way"


def test_ztl_flavour_defaults_from_config(cfg):
    # Casamassima config default is time_windowed; supplying a window is enough.
    iv = get_intervention("ztl", cfg, zone_edges=["e1"], time_window=[25200, 32400])
    assert iv.params["flavour"] == "time_windowed"  # filled in from config default
    # An explicit flavour overrides the default.
    iv2 = get_intervention("ztl", cfg, zone_edges=["e1"], flavour="full_pedestrian")
    assert iv2.params["flavour"] == "full_pedestrian"


def test_ztl_time_windowed_needs_window(cfg):
    with pytest.raises(ValueError, match="time_window"):
        get_intervention("ztl", cfg, zone_edges=["e1"], flavour="time_windowed")


def test_apply_is_scaffolded(cfg):
    iv = get_intervention("closure", cfg, edges=["e1"])
    with pytest.raises(NotImplementedError):
        iv.apply("in.net.xml", "out.net.xml")


def test_regimes_resolve_from_config(cfg):
    regimes = load_regimes(cfg)
    assert "market_day" in regimes
    assert get_regime(cfg, "market_day").closures == ["market_square"]
    with pytest.raises(KeyError):
        get_regime(cfg, "nonexistent")
