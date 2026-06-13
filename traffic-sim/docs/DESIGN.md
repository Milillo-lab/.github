# Generic Urban Traffic Decision-Support Simulator — Design & Handoff Document

**Status:** v0.1 design spec
**Instance #1:** Casamassima (BA), Puglia, Italy
**Author/analyst:** Pietro Milillo

This is the canonical design reference for the repository. The build roadmap
(§13) is the task list; see [`ROADMAP.md`](ROADMAP.md) for how each phase maps to
the current state of the code.

---

## 1. Vision

A **town-agnostic traffic decision-support tool** that lets city planners assess,
before they build anything, how a proposed change to the street network will
ripple across the rest of the network. Two coupled jobs:

1. **Diagnose** the existing network — rank the most critical / most-trafficked
   roads and locate bottlenecks.
2. **Test interventions** — simulate a proposed change and report its
   network-wide effect (including traffic diverted onto neighbouring streets),
   across a range of demand regimes.

Casamassima is instance #1, but nothing in the architecture is hard-coded to it:
a new town = a config (bounding box + ISTAT comune code + data paths).

## 2. Users & operating model (hybrid)

- **Analyst** (Pietro / team): imports and cleans the network, builds and
  **calibrates** the model, defines scenarios. Full access to SUMO, netedit,
  Python, calibration tools.
- **Planner** (comune staff): interacts only with a **simplified dashboard** —
  picks a baseline regime, selects an intervention from a **fixed, locked
  catalogue**, runs it, and reads legible before/after maps and KPI summaries.
  They never touch raw model internals.

This split keeps the trustworthy, hard-to-validate parts in expert hands while
giving planners safe, bounded self-service.

## 3. Architecture (one engine, layered)

```
            ┌─────────────────────────────────────────────────────────┐
            │                 ANALYST WORKBENCH                         │
            │  OSM import → netedit cleaning → calibration → scenarios  │
            └─────────────────────────────────────────────────────────┘
                                     │ produces a calibrated, versioned model
                                     ▼
 DATA  ─►  NETWORK  ─►  DEMAND  ─►  CALIBRATION  ─►  SCENARIO/INTERVENTION ENGINE
 (§5)      (§6)         (§7)        (§8)              (§9)
                                                        │
                                                        ▼
                                              SUMO SIMULATION (microscopic)
                                                        │
                                                        ▼
                                              METRICS / KPIs (§10)
                                                        │
                                                        ▼
                                   ┌─────────────────────────────────┐
                                   │      PLANNER DASHBOARD (§11)     │
                                   │  maps · before/after · reports  │
                                   └─────────────────────────────────┘
```

The simulation engine is **SUMO** (microscopic) throughout — it natively
produces queue lengths and signal timings (the operational view) and aggregates
to corridor-level criticality (the strategic view), so a single engine covers
all fidelity levels.

## 4. Tech stack

| Layer | Choice | Notes |
|-------|--------|-------|
| Simulation engine | **Eclipse SUMO** | Open-source microscopic multimodal simulator; imports OSM directly. |
| Network import | `netconvert` / `osmWebWizard` | OSM → SUMO `.net.xml`. |
| Visual network editing | **netedit** | GUI editor for fixing one-ways, turn restrictions, lane counts in the centro storico. |
| Scripting / orchestration | **Python** via **TraCI** (and **libsumo** for headless speed) | Drives scenario runs, the experiment sweep, calibration loop. |
| Graph analytics | **OSMnx + NetworkX** | Betweenness centrality for the zero-demand criticality first-cut. |
| Activity-based demand | **SAGA** | Activity-based, multimodal scenario generator from OSM. |
| OD-based demand | `od2trips` | Converts ISTAT / PUMS OD matrices to trips. |
| Counts-anchored demand | `routeSampler.py` / `DFROUTER` | Fits routes to manual peak-hour counts. |
| Planner dashboard (v1) | **Streamlit + pydeck/folium** | Fastest Python-native path to interactive maps. Can graduate to FastAPI + Leaflet if the comune wants a hosted product. |
| Reporting export | GeoJSON + PDF | Council-ready maps and KPI sheets. |

## 5. Data sources

- **OpenStreetMap** — road topology and tags (`oneway`, lane counts, `maxspeed`,
  traffic signals, turn-restriction relations). Primary network source.
- **ISTAT *matrici di pendolarismo*** — commuting OD at municipal / census-section
  granularity. Primary demand seed.
- **PUMS — Città Metropolitana di Bari** — the official metropolitan
  sustainable-mobility plan (adopted 2021; environmental docs 2024). Casamassima
  is included (Gioia del Colle ambito) and is named as a commute/attraction
  *polo*. Public documents: https://www.pumscmbari.it/download/ . **Mine this
  first** — it likely supplies corridor counts, modal split, and criticality
  analysis, reduces manual data collection, and aligning the tool with the
  official PUMS strengthens planner adoption.
- **Manual peak-hour counts** — analyst-collected at the handful of hotspot
  intersections, for the tight-calibration tier.
- **On-street parking input** — analyst-supplied parked-car counts per street
  segment (no reliable open source for small Italian towns); modelled as
  capacity / curb reduction.

## 6. Network module

1. Import the comune bounding box from OSM via `netconvert`.
2. **Centro storico cleaning** in netedit — the historic core will need
   hand-correction of one-ways, turn bans, lane counts, and ZTL boundaries.
   Provide a documented checklist so this is repeatable for the next town
   (see [`CLEANING_CHECKLIST.md`](CLEANING_CHECKLIST.md)).
3. Validation pass: no disconnected edges, plausible speed limits, consistent
   turn logic. Run SUMO's network-check warnings to ground-truth.
4. Persist a **versioned** clean network; calibration and scenarios reference a
   fixed network version.

## 7. Demand module (pluggable; all four methods)

A common interface so any method produces SUMO route files; methods are
swappable and comparable:

- **Activity-based (land use)** — SAGA, from OSM land use + population. Best for
  synthetic realism and new-development modelling.
- **OD matrix** — ISTAT / PUMS matrices via `od2trips`.
- **Counts-anchored** — `routeSampler` fits to manual counts; also used as a
  calibration target.
- **Random baseline** — `randomTrips.py` for sanity checks only.

**New-development support:** the demand layer must accept *future* land use / new
road geometry and generate induced trips (trip-generation rates applied to new
development, added as new activity locations / OD pairs). Tag these trips so
their contribution is separable in outputs.

**Multimodal (cars + pedestrians + bicycles + buses):** all four modes in scope.
Pedestrian modelling unlocks the walkability KPIs (§10). Recommended staging
*within* the build: calibrate on cars first, then layer pedestrians, then bikes
and buses (buses tie to the PUMS shuttle plans). Keep the mode set config-driven.

## 8. Calibration module (two tiers)

- **Loose, network-wide:** GEH-based goodness-of-fit against available counts
  (PUMS + manual). Target: correct critical-road rankings and plausible
  magnitudes. Cheap.
- **Tight, hotspot intersections:** the 3–5 analyst-chosen bad intersections.
  Target GEH < 5 on counted links, observed-vs-simulated travel times within
  ~15%, and queue lengths matching field observation. This is where the manual
  counts are spent.

Calibration loop: coarse demand scaling, then an optimizer (SPSA or evolutionary)
minimizing the flow GOF on counted links. Log every calibration run with its GOF
metrics for defensibility — planners are making official decisions on this
output, so the audit trail matters. See
[`CALIBRATION_CRITERIA.md`](CALIBRATION_CRITERIA.md).

## 9. Scenario & intervention engine

Two orthogonal axes, both config-driven.

**A. Temporal regimes** (demand profile + edge-closure set):
Weekday AM peak · School run · Market day · Saturday · Summer vs. school-year ·
*Festa* / town holiday with specific streets blocked.

**B. Intervention catalogue** (fixed, locked menu for planners — each is a
parameterized network transform):

1. One-way flip (single street or coordinated set)
2. Lane → sidewalk (road diet / walkability) — always report diversion alongside
   the walkability gain
3. Parking removal / addition (capacity + curb effect; consumes the per-segment
   parking input)
4. **ZTL** — three flavours: full pedestrianization · resident/delivery permits ·
   time-windowed closure. Auto-handle boundary park-and-walk demand and rerouting
   of displaced traffic onto the ring.
5. New / retimed traffic signal
6. Road closure
7. **New development** — add roads + induced demand (links to §7)

> Design rule: v1 ships a **fixed, well-tested catalogue**, not arbitrary edits.
> Trustworthy in a planner's hands; widen later.

## 10. Metrics / KPIs

**Headline (v1):**

- **Congestion** — delay, travel-time index, level-of-service (LOS A–F) per edge.
- **Emissions** — CO₂ / NOₓ, native SUMO output. Funding/sustainability hook.
- **Walkability** — pedestrian space & delay (from the pedestrian model) plus a
  network accessibility metric (walkable reach within N minutes on the pedestrian
  graph).

**Cross-cutting view:** **traffic diversion map** on every intervention — the
network-wide redistribution, the core question of the tool.

**Free first-cut:** betweenness centrality on the raw graph (no demand model) —
instant critical-road map, also used to site the manual counts.

**Staged to v2:** equity — which streets / residents bear the impact
distributionally.

Outputs at both **per-edge** (map layers) and **network** (summary) level.

## 11. Outputs & planner dashboard

- Interactive criticality map (LOS / volume colour-coding).
- Side-by-side **before/after** scenario comparison.
- Diversion map for the selected intervention.
- KPI summary panel (the §10 headline set).
- One-click export: GeoJSON layers + a council-ready PDF report.

Dashboard is **read-and-explore** within bounds: planners pick regime +
intervention from locked menus; they cannot edit the calibrated model.

## 12. Generic / town-agnostic design

Everything town-specific lives in a single config (see
[`../config/casamassima.yaml`](../config/casamassima.yaml)):

```yaml
town:
  name: Casamassima
  istat_comune_code: "072018"   # verify
  osm_bbox: [min_lon, min_lat, max_lon, max_lat]
data:
  istat_od: paths...
  pums_docs: paths...
  manual_counts: paths...
  parking_input: paths...
modes: [car, pedestrian, bicycle, bus]
hotspot_intersections: [...]
```

A new town = drop in a new config + its data; no code changes.

## 13. Build roadmap

- **Phase 0 — Network + free insight.** OSM import; netedit cleaning workflow +
  checklist; betweenness-centrality criticality map. Deliverable: critical-road
  map with zero demand modelling.
- **Phase 1 — Baseline + loose calibration (whole comune, cars).** ISTAT/PUMS +
  activity-based demand; AM-peak run; strategic ranking; loose GEH calibration.
  Deliverable: calibrated car baseline + ranking.
- **Phase 2 — Hotspot tightening.** Tight calibration at the 3–5 intersections
  (queues, signal timing, GEH < 5).
- **Phase 3 — Multimodal layer.** Add pedestrians (→ walkability KPIs), then
  bikes and buses.
- **Phase 4 — Scenario + intervention engine.** Temporal-regime toggles; locked
  intervention catalogue incl. ZTL flavours and new-development; diversion
  reporting.
- **Phase 5 — Planner dashboard + reporting.** Streamlit app; before/after;
  PDF/GeoJSON export.
- **Phase 6 — Generalize.** Config-driven town instantiation; document the
  update/re-calibration pipeline (§14).

See [`ROADMAP.md`](ROADMAP.md) for the per-phase mapping to this repository.

## 14. Validation, trust & maintenance

- Acceptance criteria are tiered (§8); documented in
  [`CALIBRATION_CRITERIA.md`](CALIBRATION_CRITERIA.md).
- Every calibration and scenario run is logged with inputs, network version, and
  GOF metrics — defensibility for official use (`common.runlog` → `runs/`).
- **Maintenance** (analyst, student, or comune): a documented, mostly-turnkey
  re-import + re-calibration pipeline so a non-author can refresh the model as
  the town changes. See [`MAINTENANCE.md`](MAINTENANCE.md).

## 15. Repository structure

See the [top-level README](../README.md#layout). Code lives in the directories
this section names; one extra package, `common/`, holds shared utilities
(config loading, run logging, SUMO discovery).

## 16. Open items for the analyst to confirm during build

- ISTAT comune code and exact comune boundary bbox.
- Final list of 3–5 hotspot intersections (drives §8 tight tier and where counts
  are collected).
- Whether PUMS documents contain street/corridor-level counts for Casamassima or
  only aggregate metropolitan data (determines manual-count effort).
- ZTL flavours actually under political consideration (all three are supported;
  this just sets dashboard defaults).

These are tracked as `CONFIRM` / `TODO` markers in
[`../config/casamassima.yaml`](../config/casamassima.yaml).

## 17. Key references

- Eclipse SUMO — open-source microscopic multimodal traffic simulator (DLR).
  Official docs: https://sumo.dlr.de/docs/
- SAGA — activity-based multimodal scenario generator for SUMO from OpenStreetMap.
- netedit — SUMO graphical network editor.
- Microscopic simulation as decision-support for road diets / tactical urbanism,
  with explicit network-wide diversion analysis (San Jose downtown study,
  *Sustainability*, 2021).
- Calibration goodness-of-fit and the GEH statistic (Ciuffo, Punzo & Montanino,
  JRC).
- OD-matrix calibration from network data via optimization (SUMO/OSM calibration
  studies, 2024–2025).
- PUMS — Città Metropolitana di Bari: https://www.pumscmbari.it/
