"""Tests for SUMO output parsers and the .sumocfg writer."""

import xml.etree.ElementTree as ET

from common.sumorun import SumoConfig, write_sumocfg
from metrics.sumo_outputs import (
    edge_flows,
    edge_traveltimes,
    parse_edgedata,
    parse_summary,
    parse_tripinfo,
    tripinfo_summary,
)

EDGEDATA = """<?xml version="1.0"?>
<meandata>
  <interval begin="0.00" end="1800.00">
    <edge id="A" entered="50" left="48" speed="8.0" traveltime="12.5"/>
    <edge id="B" entered="100" left="99" speed="5.0" traveltime="40.0"/>
  </interval>
  <interval begin="1800.00" end="3600.00">
    <edge id="A" entered="70" left="69" speed="7.0" traveltime="14.0"/>
  </interval>
</meandata>
"""

TRIPINFO = """<?xml version="1.0"?>
<tripinfos>
  <tripinfo id="v1" duration="120" waitingTime="10" timeLoss="30" routeLength="900"
            depart="0" arrival="120"/>
  <tripinfo id="v2" duration="200" waitingTime="50" timeLoss="90" routeLength="1500"
            depart="5" arrival="205"/>
</tripinfos>
"""

SUMMARY = """<?xml version="1.0"?>
<summary>
  <step time="0.00" running="0" halting="0" meanSpeed="-1.00"/>
  <step time="1.00" running="5" halting="1" meanSpeed="8.50"/>
</summary>
"""


def test_parse_edgedata_intervals(tmp_path):
    p = tmp_path / "edgedata.xml"
    p.write_text(EDGEDATA)
    rows = parse_edgedata(p)
    assert len(rows) == 3  # A twice, B once
    a0 = next(r for r in rows if r.edge_id == "A" and r.interval_begin == 0.0)
    assert a0.entered == 50
    # 1800 s interval = 0.5 h -> 50 veh / 0.5 h = 100 veh/h.
    assert a0.hourly_flow == 100.0


def test_edge_flows_sums_intervals(tmp_path):
    p = tmp_path / "edgedata.xml"
    p.write_text(EDGEDATA)
    flows = edge_flows(p)
    # A: 50/0.5h + 70/0.5h = 100 + 140 = 240 veh/h ; B: 100/0.5h = 200 veh/h.
    assert flows["A"] == 240.0
    assert flows["B"] == 200.0


def test_edge_traveltimes_averaged(tmp_path):
    p = tmp_path / "edgedata.xml"
    p.write_text(EDGEDATA)
    tt = edge_traveltimes(p)
    assert tt["A"] == (12.5 + 14.0) / 2
    assert tt["B"] == 40.0


def test_parse_tripinfo_and_summary(tmp_path):
    p = tmp_path / "tripinfo.xml"
    p.write_text(TRIPINFO)
    trips = parse_tripinfo(p)
    assert len(trips) == 2
    s = tripinfo_summary(p)
    assert s["n_trips"] == 2
    assert s["mean_duration"] == 160.0
    assert s["total_time_loss"] == 120.0


def test_parse_summary(tmp_path):
    p = tmp_path / "summary.xml"
    p.write_text(SUMMARY)
    steps = parse_summary(p)
    assert len(steps) == 2
    assert steps[1]["running"] == 5.0


def test_write_sumocfg_structure(tmp_path):
    cfg = SumoConfig(
        net_file=tmp_path / "n.net.xml",
        route_files=[tmp_path / "r.rou.xml"],
        additional_files=[tmp_path / "ztl.add.xml"],
        begin=0,
        end=3600,
        tripinfo_output=tmp_path / "ti.xml",
        edgedata_output=tmp_path / "ed.xml",
    )
    out = write_sumocfg(cfg, tmp_path / "run.sumocfg")
    root = ET.parse(out).getroot()
    assert root.tag == "configuration"
    net = root.find("input/net-file").get("value")
    assert net.endswith("n.net.xml")
    # Edge-data output adds a generated meandata file to additional-files.
    add = root.find("input/additional-files").get("value")
    assert "ztl.add.xml" in add and "meandata" in add
    assert root.find("output/tripinfo-output") is not None
    # The meandata additional file was actually written.
    assert (tmp_path / "run.meandata.add.xml").exists()
