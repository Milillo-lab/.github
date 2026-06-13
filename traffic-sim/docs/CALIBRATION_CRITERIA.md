# Calibration acceptance criteria (tiered)

The two-tier calibration targets from DESIGN.md §8, written down so they are
auditable. Planners make official decisions on this output, so every run is
logged (`common.runlog` → `runs/run_log.jsonl`) with its inputs, network
version, and goodness-of-fit metrics.

The thresholds live in the town config under `calibration:` and are read by the
calibration loop; the numbers below are the Casamassima defaults.

---

## The GEH statistic

For modelled flow `M` and counted flow `C` (hourly volumes):

```
GEH = sqrt( 2 * (M - C)^2 / (M + C) )
```

| GEH | Interpretation |
|-----|----------------|
| < 5 | Good fit (tight-tier target on counted links) |
| 5–10 | Caution — investigate |
| > 10 | Likely modelling/coding error |

Implemented + tested in `calibration/gof.py` (`geh`, `gof_summary`).

## Tier 1 — Loose, network-wide

Goal: **correct critical-road rankings and plausible magnitudes**. Cheap; run
often.

- [ ] **Counted links:** ≥ **85%** with GEH < **10** (`pass_fraction` ≥ 0.85,
      `geh_target` = 10).
- [ ] Strategic ranking (most-trafficked corridors) qualitatively matches PUMS /
      analyst expectation.
- [ ] No counted link grossly wrong (flag the worst links via
      `gof.worst_links`).

Config: `calibration.loose.{geh_target, pass_fraction}`.

## Tier 2 — Tight, hotspot intersections (the 3–5 chosen)

Goal: operational fidelity where it matters. This is where the **manual counts**
are spent.

- [ ] **GEH < 5** on every counted link at the hotspot.
- [ ] **Travel time:** simulated within **±15%** of observed on hotspot approaches
      (`gof.travel_time_within_tolerance`, tolerance 0.15).
- [ ] **Queue lengths** match field observation (qualitative gate — compare peak
      queue extent against the analyst's site notes).
- [ ] Signal timing reflects the real program (Phase 2).

Config: `calibration.tight.{geh_target, travel_time_tolerance}` and
`hotspot_intersections`.

## The calibration loop

1. **Coarse demand scaling** — 1-D sweep of the global demand multiplier
   (`loop.coarse_scale_sweep`) to fix magnitudes cheaply.
2. **Optimizer** — SPSA (default) or evolutionary (`loop.spsa_minimize`),
   minimising the flow GOF (mean GEH on counted links) over demand parameters.
   SPSA uses two evaluations per iteration regardless of dimension, which suits
   an expensive simulator-in-the-loop.

The optimizer objective is the analyst's to provide: it must (a) regenerate
demand with the trial parameters, (b) run SUMO, (c) read modelled link flows,
(d) return `gof_summary(...).mean_geh`. `loop.CalibrationRunner` adds the
coarse→fine staging and logs each stage.

## Audit trail (non-negotiable for official use)

Every calibration run appends a `RunRecord` to `runs/run_log.jsonl`:
`run_id`, timestamp, town, **network version**, inputs, params, and GOF metrics.
Never rewrite the log. A scenario result is only as defensible as the calibration
run it pins to.
