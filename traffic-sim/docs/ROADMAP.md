# Build roadmap — phase → repository state

How each phase of [`DESIGN.md` §13](DESIGN.md) maps to the code.
**Runnable** = pure-Python, works without SUMO, unit-tested here (63 tests).
**SUMO seam** = shells out to SUMO/netconvert on the analyst's machine through a
single injectable interface, so the orchestration *around* it is tested with
fakes and the real call is one wired step away.

---

## Phase 0 — Network + free insight ✅

| Item | Where | State |
|------|-------|-------|
| OSM → SUMO import (`netconvert`) | `network/importer.py` | SUMO seam (builds + runs the command from config) |
| netedit cleaning workflow + checklist | `docs/CLEANING_CHECKLIST.md` | Documented |
| Betweenness-centrality criticality | `network/centrality.py` | **Runnable** — numeric core tested; CLI; CSV/GeoJSON; GraphML cache; sumolib loader for the cleaned net |
| Static criticality map | `network/plot.py` | **Runnable** (osmnx/matplotlib) |
| **Real Casamassima artifact** | `samples/casamassima_phase0/` | 1,552 edges ranked from a live OSM run + map PNG |

## Phase 1 — Baseline + loose calibration (cars) ✅ (SUMO seam)

| Item | Where | State |
|------|-------|-------|
| OD / activity / counts / random demand | `demand/` | SUMO seam, one interface |
| Temporal demand profiles | `demand/profiles.py` | **Runnable** (tested) |
| SUMO run wrapper (libsumo→TraCI→CLI) + `.sumocfg` | `common/sumorun.py` | **Runnable** writer; seam for the run |
| Output parsers (flows, tripinfo, summary) | `metrics/sumo_outputs.py` | **Runnable** (tested) |
| GEH / goodness-of-fit | `calibration/gof.py` | **Runnable** (tested) |
| Coarse sweep + SPSA optimizer | `calibration/loop.py` | **Runnable** (tested) |
| Calibration objective (regen→run→read→GEH) | `calibration/objective.py` | **Runnable** with fakes; SPSA recovers the true scale (tested) |
| Run audit log | `common/runlog.py` | **Runnable** (tested) |

## Phase 2 — Hotspot tightening ✅ (targets runnable)

Tight-tier GEH<5, travel-time-within-15% (`gof.travel_time_within_tolerance`),
worst-link focus (`gof.worst_links`), and the tight objective tier
(`objective.FlowGofObjective(tier="tight")`). Criteria in
`docs/CALIBRATION_CRITERIA.md`; hotspot list in the town config.

## Phase 3 — Multimodal layer ✅ (config + walkability runnable)

Mode set is config-driven and validated (`common/config.py`); demand adapters
take the active modes. Walkable-reach accessibility KPI is **runnable**
(`metrics/walkability.py`). Pedestrian space/delay reads the SUMO pedestrian
output via the same parsers.

## Phase 4 — Scenario + intervention engine ✅

| Item | Where | State |
|------|-------|-------|
| Temporal regimes | `scenarios/regimes.py` | **Runnable** |
| Overlay XML generators (rerouter / tlLogic / parkingArea) | `scenarios/interventions/overlays.py` | **Runnable** (tested) |
| 7 interventions | `scenarios/interventions/*.py` | **Runnable** — emit real overlay/patch XML (tested) |
| Scenario runner + diversion | `scenarios/run.py` | **Runnable** end-to-end with fakes (tested) |
| Diversion map | `metrics/diversion.py` | **Runnable** (tested) |

Interventions follow the chosen design: **additional-file overlays** on the
immutable calibrated net (closure, ZTL ×3, parking, signal-retime); **netconvert
patches** for geometry changes (one-way, road diet, signal-add, new development).

## Phase 5 — Planner dashboard + reporting ✅ (export runnable)

| Item | Where | State |
|------|-------|-------|
| Streamlit app + pydeck maps | `dashboard/app.py` | App skeleton; data-prep helpers importable |
| GeoJSON map layers (LOS / diversion colouring) | `dashboard/reporting.py` | **Runnable** (tested) |
| Council PDF export | `dashboard/reporting.py` | **Runnable** (reportlab; tested) — sample in `samples/` |

## Phase 6 — Generalize ✅

Config-driven towns complete: `common/config.py`, `config/_template.yaml`, and a
`newtown` scaffolding CLI (`common/newtown.py`, **runnable + tested**) that
writes a validated config and the data skeleton. Console scripts in
`pyproject.toml`. Re-import/re-calibration runbook in `docs/MAINTENANCE.md`.
