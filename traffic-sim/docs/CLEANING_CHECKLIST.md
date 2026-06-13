# Centro storico cleaning checklist (netedit)

A repeatable workflow for hand-correcting the raw OSM import in **netedit**
(DESIGN.md §6). The historic core of a small Italian town is where OSM is least
reliable — narrow one-ways, turn bans, and ZTL boundaries are frequently wrong
or missing. Work through this list per town; it is deliberately generic so the
next town reuses it.

> Goal: a **versioned, clean** `.net.xml` that calibration and scenarios pin to
> (see `config.network.clean_net` / `config.network.version`).

## 0. Before you start

- [ ] Raw import produced: `python -c "from network.importer import import_osm"`
      path, or `netconvert --osm-files <town>.osm -o network/nets/<town>.raw.net.xml`.
- [ ] Open the raw net in netedit. Keep the OSM extract handy for cross-checking.
- [ ] Have a basemap (OSM/satellite) open alongside for ground-truth.

## 1. Connectivity

- [ ] No disconnected components: every edge reachable from the main network
      (netedit *Processing → Compute Junctions*; check for stray fragments).
- [ ] Dead-ends are real dead-ends, not import artifacts (clipped at the bbox
      edge is fine; mid-network dead-ends are suspect).
- [ ] Roundabouts imported as roundabouts (not as crossing two-ways).

## 2. One-ways (centro storico priority)

- [ ] Every narrow historic-core street's `oneway` direction matches reality
      (walk the basemap / street-level imagery street by street).
- [ ] Coordinated one-way pairs stay routable (you can still get in *and* out of
      every block).
- [ ] No accidental two-way on a physically one-way lane.

## 3. Turn restrictions & connections

- [ ] Banned turns (no-left, no-entry) encoded as missing connections at the
      junction, not just as signs.
- [ ] Permitted turns all present (a missing connection silently strands routes).
- [ ] Turn lanes / lane-to-lane connections sane at multi-lane junctions.

## 4. Lane counts & widths

- [ ] `numLanes` matches reality per edge (OSM often defaults to 1).
- [ ] Bus lanes / cycle lanes flagged with the correct `allow`/`disallow`.
- [ ] Sidewalk presence flagged where the pedestrian layer will need it (Phase 3).

## 5. Speeds

- [ ] `maxspeed` plausible per class (historic core typically 30 km/h / zona 30).
- [ ] No leftover default 13.9 m/s (50 km/h) on pedestrian-priority streets.

## 6. Traffic signals

- [ ] Signalised junctions actually signalised (`tls.guess-signals` can miss or
      over-add — verify against field knowledge / imagery).
- [ ] Trivial/duplicate signals discarded (`tls.discard-simple`).

## 7. ZTL boundary

- [ ] Mark the ZTL boundary edges explicitly (needed by the ZTL intervention,
      §9 #4). Note them so they can be referenced by id in scenarios.
- [ ] Identify the **ring** edges displaced through-traffic should reroute onto.

## 8. Validation pass

- [ ] Run SUMO's network check and read every warning:
      `netconvert --sumo-net-file network/nets/<town>.net.xml --no-output` (see
      `network.importer.validate_net`).
- [ ] Resolve or consciously accept each warning; note accepted ones.

## 9. Version & persist

- [ ] Save as `network/nets/<town>.v<N>.net.xml`.
- [ ] Bump `config.network.version` and point `config.network.clean_net` at it.
- [ ] Record what changed from the previous version (one line per fix is enough)
      so re-imports (MAINTENANCE.md) can re-apply the cleaning intent.
