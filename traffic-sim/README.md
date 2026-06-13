# traffic-sim — Generic Urban Traffic Decision-Support Simulator

A **town-agnostic** traffic decision-support tool that lets city planners assess,
*before they build anything*, how a proposed change to the street network will
ripple across the rest of the network.

It does two coupled jobs:

1. **Diagnose** the existing network — rank the most critical / most-trafficked
   roads and locate bottlenecks.
2. **Test interventions** — simulate a proposed change and report its
   network-wide effect (including traffic diverted onto neighbouring streets),
   across a range of demand regimes.

**Instance #1:** Casamassima (BA), Puglia, Italy. Nothing in the architecture is
hard-coded to it — a new town = a new config (see [`config/`](config/)).

> This repository implements the design in
> [`docs/DESIGN.md`](docs/DESIGN.md). Read that first for the full vision,
> architecture, and rationale.

---

## Status

This is a **v0.1 scaffold**. The build is staged in phases (see
[`docs/DESIGN.md` §13](docs/DESIGN.md) and [`docs/ROADMAP.md`](docs/ROADMAP.md)).

| Phase | What | State in this repo |
|------|------|--------------------|
| **0** | Network import + free betweenness-centrality criticality map | **Runnable** + **real Casamassima artifact** ([`samples/`](samples/)); OSM import wired to `netconvert` |
| **1** | Baseline + loose (GEH) calibration, cars | GEH/GOF, SPSA optimizer, calibration objective, demand profiles + SUMO output parsers all runnable; demand adapters shell out to SUMO |
| **2** | Hotspot tightening | Tight-tier targets + travel-time/queue checks runnable |
| **3** | Multimodal (pedestrians, bikes, buses) | Config-driven modes; walkable-reach KPI runnable |
| **4** | Scenario + intervention engine | **Runnable**: all 7 interventions emit real overlay/patch XML; ScenarioRunner computes diversion |
| **5** | Planner dashboard + reporting | Streamlit app + pydeck maps; **GeoJSON layers + PDF export runnable** (sample PDF in `samples/`) |
| **6** | Generalize (config-driven towns) | **Runnable**: config layer + `newtown` scaffolding CLI |

"Runnable" = pure-Python, works here and is unit-tested (**63 tests**).
SUMO-dependent steps (the actual microsimulation, `netconvert`, demand tools)
shell out to [Eclipse SUMO](https://sumo.dlr.de/docs/) on the analyst's machine
via a single injectable seam, so the orchestration around them is tested here
with fakes.

---

## Two users, two layers

- **Analyst** (Pietro / lab): imports + cleans the network, calibrates the
  model, defines scenarios. Full access to SUMO, netedit, Python, calibration
  tools. Works against this codebase directly.
- **Planner** (comune staff): uses only the simplified **dashboard** — picks a
  baseline regime, selects an intervention from a **fixed, locked catalogue**,
  runs it, reads before/after maps + KPI summaries. Never touches model
  internals.

---

## Layout

```
traffic-sim/
├─ config/                  # per-town YAML configs (config/casamassima.yaml)
├─ data/                    # raw + processed inputs (gitignored; see data/README.md)
├─ common/                  # shared: config loader, run logging, paths
├─ network/                 # OSM import, cleaned nets, betweenness centrality
├─ demand/                  # activity | od | counts | random  (common interface)
├─ calibration/             # GEH/GOF, optimizer loop, run logs
├─ scenarios/               # temporal regimes + intervention catalogue
│  └─ interventions/        # one_way, road_diet, parking, ztl, signal, closure, new_dev
├─ metrics/                 # congestion, emissions, walkability, diversion
├─ dashboard/               # Streamlit app + reporting/export
├─ runs/                    # versioned run outputs (audit trail; gitignored)
├─ docs/                    # DESIGN, ROADMAP, cleaning checklist, calibration criteria, maintenance
└─ tests/                   # unit tests for the pure-Python core
```

> Note vs. the design spec (§15): code lives in the directories the spec names,
> and one extra package, `common/`, holds shared utilities (config loading, run
> logging) used across modules.

---

## Quick start

### Analyst environment

```bash
cd traffic-sim
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[geo,dashboard,dev]"        # see pyproject.toml extras
```

You will also need **Eclipse SUMO** (provides `netconvert`, `od2trips`,
`routeSampler.py`, `randomTrips.py`, `sumo`, `netedit`, and the `traci` /
`libsumo` Python bindings). Install per the
[SUMO docs](https://sumo.dlr.de/docs/Installing/) and set `$SUMO_HOME`.

### Phase 0 — free criticality map (no demand model, no SUMO needed)

Betweenness centrality on the raw graph gives an instant critical-road map and
also tells you where to site manual traffic counts.

```bash
# From a previously downloaded OSM graph or a live download via OSMnx:
python -m network.centrality --config config/casamassima.yaml --out runs/phase0/
```

This produces a per-edge centrality ranking (GeoJSON + CSV) you can drop onto a
map. See [`network/centrality.py`](network/centrality.py). Render it as an
interactive map with `python -m dashboard.map_export ... --value centrality`.

### Run a real SUMO microsimulation → maps (worked example)

With SUMO installed (`$SUMO_HOME` set), one command runs the whole pipeline —
build/import the net, generate demand, simulate headless, and render real
level-of-service and traffic-diversion maps:

```bash
python scripts/run_sumo_demo.py --config config/casamassima.yaml \
    --net network/nets/casamassima.v1.net.xml --out runs/local_demo \
    --close <edge_id> <edge_id>          # optional closure scenario → diversion
```

It uses *random* demand (sanity-only, not calibrated), but the maps are genuine
microsimulation output rendered by the same `dashboard` code the calibrated
pipeline uses. See [`scripts/run_sumo_demo.py`](scripts/run_sumo_demo.py).

### Run the tests

```bash
pip install pytest networkx pyyaml reportlab
pytest -q          # 68 tests, no SUMO required
```

CI runs the suite on Python 3.10–3.12 via GitHub Actions
([`.github/workflows/tests.yml`](.github/workflows/tests.yml); active once the
project is at a repo root).

---

## License

TBD by the lab. See the design doc for references and data-source attributions.
