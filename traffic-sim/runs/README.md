# runs/

Versioned run outputs — the **audit trail** (DESIGN.md §14). Every calibration
and scenario run is logged here with its inputs, network version, and
goodness-of-fit metrics, so official decisions made on this tool's output are
defensible.

* `run_log.jsonl` — append-only JSON-Lines log written by `common.runlog`. One
  line per run; never rewritten.
* `phase0/`, `<scenario>/`, … — per-run artifact directories (CSV/GeoJSON
  rankings, route files, SUMO outputs).

Contents are **gitignored** (regenerable, potentially large); this README and
`.gitkeep` are tracked so the directory exists on a fresh clone.
