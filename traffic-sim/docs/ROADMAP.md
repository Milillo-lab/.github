# Build roadmap — phase → repository state

How each phase of [`DESIGN.md` §13](DESIGN.md) maps to what exists in this repo.
**Runnable** = pure-Python, works without SUMO, unit-tested here.
**Scaffolded** = clean interface + orchestration that shells out to SUMO tools
the analyst installs locally (raises a clear, actionable error until wired).

---

## Phase 0 — Network + free insight

| Item | Where | State |
|------|-------|-------|
| OSM → SUMO import (`netconvert`) | `network/importer.py` | Scaffolded (builds + runs the `netconvert` command from config) |
| netedit cleaning workflow + checklist | `docs/CLEANING_CHECKLIST.md` | Documented |
| Betweenness-centrality criticality map | `network/centrality.py` | **Runnable** (numeric core tested; CLI + GeoJSON/CSV export) |

Deliverable: critical-road map with zero demand modelling.
Run: `python -m network.centrality --config config/casamassima.yaml --out runs/phase0/`
(needs the `geo` extra for the live OSM download; the ranking core itself needs
only networkx).

## Phase 1 — Baseline + loose calibration (whole comune, cars)

| Item | Where | State |
|------|-------|-------|
| OD demand (ISTAT/PUMS via `od2trips`) | `demand/od.py` | Scaffolded |
| Activity-based demand (SAGA) | `demand/activity.py` | Scaffolded |
| Counts-anchored demand (`routeSampler`) | `demand/counts.py` | Scaffolded |
| GEH / goodness-of-fit | `calibration/gof.py` | **Runnable** (tested) |
| Coarse scaling + SPSA optimizer | `calibration/loop.py` | **Runnable** optimizer (tested); SUMO objective is the analyst's wiring |
| Run audit log | `common/runlog.py` | **Runnable** (tested) |

Deliverable: calibrated car baseline + strategic ranking.

## Phase 2 — Hotspot tightening

Tight calibration at the 3–5 intersections (queues, signal timing, GEH < 5).
Targets in `calibration/gof.py` (`travel_time_within_tolerance`, `worst_links`)
and `docs/CALIBRATION_CRITERIA.md`. Hotspot list lives in the town config.

## Phase 3 — Multimodal layer

Mode set is config-driven (`modes:` in the town YAML; validated in
`common/config.py`). Pedestrian accessibility KPI is **runnable**
(`metrics/walkability.py`). Demand adapters take the active mode set; SAGA is the
multimodal generator. Stage: cars → pedestrians → bikes → buses.

## Phase 4 — Scenario + intervention engine

| Item | Where | State |
|------|-------|-------|
| Temporal regimes | `scenarios/regimes.py` | **Runnable** (resolved from config) |
| Locked intervention catalogue | `scenarios/interventions/` | Registry + validation **runnable**; transforms scaffolded |
| Diversion reporting | `metrics/diversion.py` | **Runnable** (tested) |

All seven interventions (one-way, road diet, parking, ZTL ×3 flavours, signal,
closure, new development) are present with validated parameters; the
network-transform `apply()` bodies shell out to SUMO/netedit and are scaffolded.

## Phase 5 — Planner dashboard + reporting

| Item | Where | State |
|------|-------|-------|
| Streamlit app | `dashboard/app.py` | Skeleton (real config + catalogue/regime selectors) |
| GeoJSON export | `dashboard/reporting.py` | **Runnable** |
| Council PDF export | `dashboard/reporting.py` | Scaffolded (pick reportlab/weasyprint) |

## Phase 6 — Generalize

Config-driven town instantiation is complete: `common/config.py` +
`config/<town>.yaml`. A new town = a new YAML + its data. Re-import /
re-calibration pipeline documented in `docs/MAINTENANCE.md`.
