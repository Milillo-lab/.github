"""Tests for the town-config loader (common.config)."""

import textwrap

import pytest

from common.config import ConfigError, load_config


def _write(tmp_path, body: str):
    p = tmp_path / "town.yaml"
    p.write_text(textwrap.dedent(body), encoding="utf-8")
    return p


def test_loads_casamassima_repo_config():
    # The shipped Casamassima config must always parse and validate.
    cfg = load_config("config/casamassima.yaml")
    assert cfg.name == "Casamassima"
    assert cfg.istat_comune_code == "072018"
    assert "car" in cfg.modes
    assert cfg.bbox.min_lon < cfg.bbox.max_lon
    assert cfg.get("calibration.loose.geh_target") == 10.0
    assert "weekday_am_peak" in cfg.regimes


def test_minimal_valid_config(tmp_path):
    p = _write(
        tmp_path,
        """
        town:
          name: Testville
          istat_comune_code: "000000"
          osm_bbox: [10.0, 40.0, 10.1, 40.1]
        modes: [car]
        """,
    )
    cfg = load_config(p)
    assert cfg.name == "Testville"
    assert cfg.bbox.as_list() == [10.0, 40.0, 10.1, 40.1]


def test_missing_required_key(tmp_path):
    p = _write(
        tmp_path,
        """
        town:
          name: NoCode
          osm_bbox: [10.0, 40.0, 10.1, 40.1]
        """,
    )
    with pytest.raises(ConfigError, match="istat_comune_code"):
        load_config(p)


def test_bad_bbox_order(tmp_path):
    p = _write(
        tmp_path,
        """
        town:
          name: BadBox
          istat_comune_code: "1"
          osm_bbox: [10.1, 40.0, 10.0, 40.1]
        """,
    )
    with pytest.raises(ConfigError, match="min_lon < max_lon"):
        load_config(p)


def test_unknown_mode_rejected(tmp_path):
    p = _write(
        tmp_path,
        """
        town:
          name: BadMode
          istat_comune_code: "1"
          osm_bbox: [10.0, 40.0, 10.1, 40.1]
        modes: [car, hovercraft]
        """,
    )
    with pytest.raises(ConfigError, match="hovercraft"):
        load_config(p)


def test_dotted_get_default():
    cfg = load_config("config/casamassima.yaml")
    assert cfg.get("does.not.exist", "fallback") == "fallback"
