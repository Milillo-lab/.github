# samples/

Committed example outputs — small, real artifacts that show what the tool
produces, so a reviewer doesn't have to run anything.

## `casamassima_phase0/` — Phase 0 criticality first-cut

The free, zero-demand betweenness-centrality criticality map for Casamassima
(DESIGN.md §10). Generated live from OpenStreetMap with:

```bash
python -m network.centrality --config config/casamassima.yaml \
    --out samples/casamassima_phase0 --cache samples/casamassima_phase0/graph.graphml
```

| File | What |
|------|------|
| `centrality_ranking.csv` | All 1,552 edges ranked by centrality (rank, nodes, score, street name, highway class, length). |
| `centrality.geojson` | The same edges as GeoJSON LineStrings, ready to drop on a map and style by `centrality`. |
| `criticality_map.png` | Static print-ready map, edges coloured by criticality. |

The `graph.graphml` cache is **not** committed (gitignored — it's a
re-downloadable derived artifact).

## `report_template.pdf` — council report layout (Phase 5)

A one-page PDF in the format `dashboard.reporting.export_pdf` produces for a
scenario: headline KPIs, the traffic-diversion summary, and the top streets
gaining / relieved. **Values are illustrative placeholders, not calibrated
results** — it exists to show stakeholders the report format. Real reports are
generated from a calibrated run.

> **Note:** the config bbox is still the placeholder approximate box (a §16
> `CONFIRM` item). The top-ranked corridors are nonetheless the real central
> spine of Casamassima — **Piazza Plebiscito, Corso Vittorio Emanuele, Largo
> Lago, Via Conversano, Corso Umberto I** — which is exactly the kind of
> instant, demand-free insight Phase 0 is meant to give (and where to site the
> manual counts). Re-run once the exact comune boundary is confirmed.
