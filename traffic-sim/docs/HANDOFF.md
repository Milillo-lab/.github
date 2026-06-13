# traffic-sim — Handoff

A self-contained brief for picking this project up in a **fresh code session**.
Read this top-to-bottom; it points at the deeper docs where needed.

---

## 1. What this is

A **town-agnostic urban traffic decision-support simulator** (Eclipse SUMO under
the hood). Two jobs: **diagnose** the existing network (rank critical roads) and
**test interventions** (report network-wide traffic diversion). Instance #1 is
**Casamassima (BA)**. A new town = a new YAML config + its data; no code changes.

Full design rationale: [`docs/DESIGN.md`](DESIGN.md).
Phase-by-phase state: [`docs/ROADMAP.md`](ROADMAP.md).

Two users: an **analyst** (builds/calibrates the model — full SUMO/Python access)
and a **planner** (a locked, read-only dashboard).

## 2. Current state (what's already built)

**All 6 phases scaffolded; the pure-Python core is runnable and tested
(68 tests, no SUMO needed).** "SUMO seam" = shells out to a local SUMO install
through one injectable interface, so the orchestration is tested with fakes.

| Area | Module | State |
|------|--------|-------|
| Config loader (town YAML) | `common/config.py` | runnable + tested |
| Run audit log | `common/runlog.py` | runnable + tested |
| SUMO run wrapper + `.sumocfg` | `common/sumorun.py` | writer tested; run = seam |
| **Phase 0** betweenness criticality | `network/centrality.py` | runnable; **real Casamassima artifact** in `samples/` |
| Static map / interactive map | `network/plot.py`, `dashboard/map_export.py` | runnable |
| OSM import (netconvert) | `network/importer.py` | seam |
| Net → GeoJSON | `network/net_geojson.py` | seam (sumolib) |
| Demand (od/counts/activity/random) | `demand/` | seam; SAGA is the one `NotImplementedError` |
| Demand profiles | `demand/profiles.py` | runnable + tested |
| Calibration GEH/GOF, SPSA, objective | `calibration/` | runnable + tested |
| SUMO output parsers (flows/tripinfo) | `metrics/sumo_outputs.py` | runnable + tested |
| Metrics (congestion/diversion/walkability/emissions) | `metrics/` | runnable + tested |
| Regimes + 7-item locked intervention catalogue | `scenarios/` | runnable + tested (real overlay/patch XML) |
| Scenario runner + diversion | `scenarios/run.py` | runnable + tested (with fakes) |
| Dashboard (Streamlit) + reporting (GeoJSON/PDF) | `dashboard/` | maps runnable; PDF runnable |
| New-town scaffolding CLI | `common/newtown.py` | runnable + tested |
| Local SUMO worked example | `scripts/run_sumo_demo.py` | needs local SUMO |

**Real artifacts in `samples/`** (look here first): Casamassima Phase-0
criticality (CSV/GeoJSON/PNG/interactive HTML, 1,552 edges), an illustrative
before/after + diversion dashboard (synthetic flows, clearly labelled), and a
council PDF report template.

## 3. Setup (fresh machine)

```bash
cd traffic-sim
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[geo,dashboard,calib,dev]"
pytest -q                      # 68 tests, no SUMO required
```

For the SUMO-dependent steps, install **Eclipse SUMO**
(https://sumo.dlr.de/docs/Installing/) and set `$SUMO_HOME` (puts `sumo`,
`netconvert`, `randomTrips.py`, and the `libsumo`/`traci` bindings on path).

## 4. Try it

```bash
# Phase 0 — free criticality map (needs geo extra; downloads OSM)
python -m network.centrality --config config/casamassima.yaml \
    --out runs/phase0 --cache runs/phase0/graph.graphml

# Interactive map from any edge GeoJSON
python -m dashboard.map_export samples/casamassima_phase0/centrality.geojson \
    out.html --value centrality --tooltip name,rank,centrality

# Real SUMO microsimulation → LOS + diversion maps (needs SUMO)
python scripts/run_sumo_demo.py --config config/casamassima.yaml \
    --net network/nets/casamassima.v1.net.xml --out runs/local_demo \
    --close <edge_id> <edge_id>

# Planner dashboard
streamlit run dashboard/app.py -- --config config/casamassima.yaml

# Scaffold a new town
python -m common.newtown "Noci" --istat 072032 --bbox 17.10 40.78 17.16 40.82
```

## 5. What's left to do

**A. Needs local SUMO + real data (the substantive study):**
1. Import the Casamassima OSM net (`netconvert`), then clean the centro storico
   in **netedit** per [`docs/CLEANING_CHECKLIST.md`](CLEANING_CHECKLIST.md);
   persist `network/nets/casamassima.v1.net.xml`.
2. Build real demand: ISTAT/PUMS OD via `od2trips`; activity demand via **SAGA**
   (implement `demand/activity.py` — it's the one stub).
3. Run + calibrate: loose (whole comune) then tight (hotspots) per
   [`docs/CALIBRATION_CRITERIA.md`](CALIBRATION_CRITERIA.md). Wire
   `calibration/objective.py`'s `regenerate/run/read_flows` to the real demand
   generator + `SumoRunner` + meandata parser.
4. Generate real KPI/diversion maps (same `dashboard` code, real flows).

**B. Analyst decisions to confirm (§16):**
- Verify ISTAT comune code (working value `072018`) and the **exact comune
  bbox/boundary** — the current bbox in `config/casamassima.yaml` is a
  placeholder (`CONFIRM` marker); re-run Phase 0 after.
- Final **3–5 hotspot intersections**.
- Whether **PUMS** has corridor-level counts for Casamassima.
- Which **ZTL flavours** are politically live.

**C. Nice-to-haves:** equity KPI (v2, `metrics/`), graduate the dashboard to a
hosted FastAPI+Leaflet app, embed live maps in the Streamlit "after" panel.

## 6. Repo logistics

Currently lives on branch `claude/traffic-sim-casamassima-rlp3lu` in
`Milillo-lab/.github`, with open PR #1. Intended home is a dedicated repo
`Milillo-lab/traffic-sim`. To create it with history once the empty repo exists:

```bash
git subtree split --prefix=traffic-sim -b traffic-sim-only
git push https://github.com/Milillo-lab/traffic-sim.git traffic-sim-only:main
```

The CI workflow (`.github/workflows/tests.yml`) is nested under `traffic-sim/`
so it activates automatically once the project is at a repo root.

## 7. Suggested first prompt for the new session

> This repo is `traffic-sim`, a SUMO-based traffic decision-support simulator
> (see `docs/HANDOFF.md` and `docs/DESIGN.md`). The Python core is built and
> tested (`pytest -q`); SUMO-dependent steps are wired but unrun. I have SUMO
> installed at $SUMO_HOME. Start Phase A.1: import the Casamassima OSM extract at
> `data/casamassima/osm/...` into a SUMO net via `network/importer.py`, validate
> it, and produce the Phase-0 criticality map on the *cleaned* net. Then we'll
> build ISTAT demand and calibrate. Confirm the §16 items with me as needed.
