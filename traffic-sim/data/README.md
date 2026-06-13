# data/

Raw and processed inputs for each town. **Contents are gitignored** — data may
be large, licensed, or sensitive (e.g. analyst-collected counts), and is
regenerable from the documented sources. Only this README is tracked.

Layout (per town, e.g. Casamassima):

```
data/
└─ casamassima/
   ├─ osm/         # OSM extract (.osm / .osm.pbf) for the comune bbox
   ├─ istat/       # ISTAT matrici di pendolarismo (commuting OD)
   ├─ pums/        # PUMS Città Metropolitana di Bari documents + extracts
   ├─ counts/      # analyst manual peak-hour counts (hotspot intersections)
   └─ parking/     # per-segment on-street parking counts
```

## Sources (DESIGN.md §5)

| Folder    | Source | Notes |
|-----------|--------|-------|
| `osm/`     | [OpenStreetMap](https://www.openstreetmap.org) | Road topology + tags. Primary network source. |
| `istat/`   | ISTAT *matrici di pendolarismo* | Commuting OD at municipal / census-section level. Primary demand seed. |
| `pums/`    | [PUMS Città Metropolitana di Bari](https://www.pumscmbari.it/download/) | **Mine first** — may supply corridor counts, modal split, criticality. Casamassima is in the Gioia del Colle ambito and named as a commute/attraction *polo*. |
| `counts/`  | Analyst field collection | Manual peak-hour counts at the 3–5 hotspot intersections; the tight-calibration target. |
| `parking/` | Analyst-supplied | Parked-car counts per segment (no reliable open source for small Italian towns); modelled as capacity/curb reduction. |

Paths are wired in `config/<town>.yaml` under `data:`.
