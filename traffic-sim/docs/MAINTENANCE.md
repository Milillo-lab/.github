# Maintenance — re-import & re-calibration pipeline

A mostly-turnkey pipeline so a **non-author** (analyst, student, or comune staff)
can refresh the model as the town changes (DESIGN.md §14). Keep this runbook
current; it is the difference between a living tool and a one-off study.

---

## When to refresh

- The road network changed (new street, new one-way, closed road).
- New count data became available (PUMS update, fresh manual counts).
- A new town is being onboarded (then see "New town", below).

## Re-import the network

1. Pull a fresh OSM extract for the comune bbox (`config.town.osm_bbox`, or the
   exact boundary relation if set).
2. Run the import:
   ```bash
   python -c "from common.config import load_config; \
              from network.importer import import_osm; \
              import_osm(load_config('config/<town>.yaml'), 'data/<town>/osm/<town>.osm')"
   ```
   or `netconvert` directly with the same options (see
   `network.importer.build_netconvert_cmd`).
3. **Re-apply the cleaning** following [`CLEANING_CHECKLIST.md`](CLEANING_CHECKLIST.md).
   Use the previous version's change notes to re-apply hand fixes efficiently.
4. Save as a new version `network/nets/<town>.v<N+1>.net.xml`; bump
   `config.network.version` and `clean_net`.
5. Validate: `network.importer.validate_net(<new net>)`; resolve warnings.

## Re-calibrate

1. Confirm counts are current (`config.data.manual_counts`, PUMS extracts).
2. Run loose calibration; check Tier-1 criteria
   ([`CALIBRATION_CRITERIA.md`](CALIBRATION_CRITERIA.md)).
3. Run tight calibration at the hotspots; check Tier-2 criteria.
4. Confirm a fresh `RunRecord` per run landed in `runs/run_log.jsonl` with the
   **new network version**. Scenarios pin to a calibrated version — bump
   references once the new version passes.

## Sanity checks before publishing a refreshed model

- [ ] `pytest -q` passes (guards the pure-Python core after any code change).
- [ ] Phase-0 centrality re-run produces a sensible critical-road map.
- [ ] Loose + tight calibration criteria met and logged.
- [ ] Dashboard loads the new config (`streamlit run dashboard/app.py -- --config ...`).

## New town onboarding

A new town = **a new config + its data; no code changes** (DESIGN.md §12).

1. Copy `config/casamassima.yaml` → `config/<town>.yaml`; fill in name, ISTAT
   code, bbox (verify both), data paths, modes, hotspots, regimes.
2. Drop data under `data/<town>/` per [`../data/README.md`](../data/README.md).
3. Run Phase 0 → Phase 1 → Phase 2 as above.
4. Resolve the §16 `CONFIRM`/`TODO` markers in the new config during the build.

## Provenance & defensibility

- The run log (`runs/run_log.jsonl`) is append-only — never edit past records.
- Pin scenarios to a specific calibrated **network version**; record which
  version a council report was generated from.
- Keep the cleaning change-notes per network version so re-imports are
  reproducible.
