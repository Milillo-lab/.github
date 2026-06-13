"""Tests for the locked intervention catalogue, overlays, and regimes."""

import xml.etree.ElementTree as ET

import pytest

from common.config import load_config
from scenarios.interventions import CATALOGUE, get_intervention, list_catalogue
from scenarios.regimes import get_regime, load_regimes


@pytest.fixture(scope="module")
def cfg():
    return load_config("config/casamassima.yaml")


def test_catalogue_has_all_seven_interventions():
    assert set(CATALOGUE) == {
        "one_way", "road_diet", "parking", "ztl", "signal", "closure", "new_dev"
    }


def test_list_catalogue_exposes_label_and_key():
    items = list_catalogue()
    assert all("key" in i and "label" in i for i in items)


def test_get_unknown_intervention_is_locked(cfg):
    with pytest.raises(KeyError, match="locked catalogue"):
        get_intervention("teleporter", cfg)


def test_regimes_resolve_from_config(cfg):
    regimes = load_regimes(cfg)
    assert "market_day" in regimes
    assert get_regime(cfg, "market_day").closures == ["market_square"]
    with pytest.raises(KeyError):
        get_regime(cfg, "nonexistent")


# ── overlay interventions (real additional-file XML) ─────────────────────────


def test_closure_temporary_overlay(cfg, tmp_path):
    iv = get_intervention("closure", cfg, edges=["e1", "e2"], end=1800)
    res = iv.apply("net.net.xml", tmp_path)
    assert not res.requires_net_edit and len(res.additional_files) == 1
    root = ET.parse(res.additional_files[0]).getroot()
    crs = root.findall(".//closingReroute")
    assert {c.get("id") for c in crs} == {"e1", "e2"}
    assert all(c.get("disallow") == "all" for c in crs)
    assert root.find(".//interval").get("end") == "1800"


def test_closure_permanent_is_net_edit(cfg, tmp_path):
    iv = get_intervention("closure", cfg, edges=["e1"], permanent=True)
    res = iv.apply("net.net.xml", tmp_path)
    assert res.requires_net_edit and res.net_patch is not None
    assert "netconvert" in res.netconvert_cmd[0]


def test_ztl_resident_delivery_allows_permit_classes(cfg, tmp_path):
    iv = get_intervention("ztl", cfg, zone_edges=["z1"], flavour="resident_delivery")
    res = iv.apply("net.net.xml", tmp_path)
    cr = ET.parse(res.additional_files[0]).getroot().find(".//closingReroute")
    assert "delivery" in cr.get("allow")
    assert cr.get("disallow") is None


def test_ztl_time_windowed_sets_interval(cfg, tmp_path):
    iv = get_intervention(
        "ztl", cfg, zone_edges=["z1"], flavour="time_windowed",
        time_window=[25200, 32400],
    )
    res = iv.apply("net.net.xml", tmp_path)
    interval = ET.parse(res.additional_files[0]).getroot().find(".//interval")
    assert interval.get("begin") == "25200" and interval.get("end") == "32400"


def test_ztl_time_windowed_needs_window(cfg):
    with pytest.raises(ValueError, match="time_window"):
        get_intervention("ztl", cfg, zone_edges=["z1"], flavour="time_windowed")


def test_parking_capacity_applies_delta(cfg, tmp_path):
    iv = get_intervention(
        "parking", cfg, edges=["e1"], delta_spaces=-5,
        existing_spaces={"e1": 20},
    )
    res = iv.apply("net.net.xml", tmp_path)
    pa = ET.parse(res.additional_files[0]).getroot().find("parkingArea")
    assert pa.get("roadsideCapacity") == "15"
    assert pa.get("lane") == "e1_0"


def test_signal_retime_overlay(cfg, tmp_path):
    iv = get_intervention(
        "signal", cfg, junction="J1", action="retime",
        phases=[[31, "GGrr"], [4, "yyrr"], [31, "rrGG"], [4, "rryy"]],
    )
    res = iv.apply("net.net.xml", tmp_path)
    tl = ET.parse(res.additional_files[0]).getroot().find("tlLogic")
    assert tl.get("id") == "J1"
    assert len(tl.findall("phase")) == 4


def test_signal_add_is_net_edit(cfg, tmp_path):
    iv = get_intervention("signal", cfg, junction="J9", action="add")
    res = iv.apply("net.net.xml", tmp_path)
    assert res.requires_net_edit
    node = ET.parse(res.net_patch).getroot().find("node")
    assert node.get("type") == "traffic_light"


# ── net-edit interventions (netconvert patches) ──────────────────────────────


def test_road_diet_patch_sets_numlanes(cfg, tmp_path):
    iv = get_intervention("road_diet", cfg, target_lanes={"e1": 1, "e2": 2})
    res = iv.apply("net.net.xml", tmp_path)
    assert res.requires_net_edit
    edges = {e.get("id"): e for e in ET.parse(res.net_patch).getroot().findall("edge")}
    assert edges["e1"].get("numLanes") == "1"
    assert edges["e2"].get("numLanes") == "2"


def test_road_diet_requires_target_lanes(cfg):
    with pytest.raises(ValueError, match="target_lanes"):
        get_intervention("road_diet", cfg)


def test_one_way_flip_reverses_endpoints(cfg, tmp_path):
    iv = get_intervention(
        "one_way", cfg, edges=["e1"], edge_endpoints={"e1": ["A", "B"]},
    )
    res = iv.apply("net.net.xml", tmp_path)
    edge = ET.parse(res.net_patch).getroot().find("edge")
    assert edge.get("from") == "B" and edge.get("to") == "A"


def test_one_way_requires_endpoints(cfg):
    with pytest.raises(ValueError, match="edge_endpoints"):
        get_intervention("one_way", cfg, edges=["e1"])
