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
| **0** | Network import + free betweenness-centrality criticality map | **Runnable** (centrality core); OSM import wired to `netconvert` |
| 1 | Baseline + loose (GEH) calibration, cars | GEH/GOF metrics runnable; demand + calibration loop scaffolded |
| 2 | Hotspot tightening | Scaffolded |
| 3 | Multimodal (pedestrians, bikes, buses) | Scaffolded |
| 4 | Scenario + intervention engine | Catalogue interfaces scaffolded |
| 5 | Planner dashboard + reporting | Streamlit skeleton |
| 6 | Generalize (config-driven towns) | Config layer complete |

"Runnable" = pure-Python, works here and is unit-tested. "Scaffolded" = clean
interfaces and orchestration that shell out to [Eclipse SUMO](https://sumo.dlr.de/docs/)
tools the analyst installs locally.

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
map. See [`network/centrality.py`](network/centrality.py).

### Run the tests

```bash
pip install pytest networkx pyyaml
pytest -q
```

---

## License

TBD by the lab. See the design doc for references and data-source attributions.
