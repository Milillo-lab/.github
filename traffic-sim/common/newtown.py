"""Scaffold a new town (DESIGN.md §12, Phase 6).

A new town = a new config + its data; no code changes. This CLI generates a
``config/<town>.yaml`` from the template, fills in the essentials, creates the
``data/<town>/`` folder skeleton, and validates the result.

    python -m common.newtown "Casamassima" --istat 072018 \
        --bbox 16.90 40.935 16.96 40.975 --out config/casamassima.yaml
"""

from __future__ import annotations

import argparse
from pathlib import Path

from common.config import load_config
from common.paths import repo_root

TEMPLATE = "config/_template.yaml"
DATA_SUBDIRS = ("osm", "istat", "pums", "counts", "parking")


def scaffold_town(
    name: str,
    istat: str,
    bbox: list[float],
    out: str | Path,
    *,
    region: str = "REGION",
    province: str = "XX",
    template: str | Path = TEMPLATE,
    root: Path | None = None,
) -> Path:
    """Write a new town config from the template and create its data skeleton.

    ``root`` defaults to the repo root; tests pass a temp dir to avoid writing
    into the real ``data/`` tree. The template is always read from the repo.
    """
    repo = repo_root()
    root = root or repo
    text = (repo / template).read_text(encoding="utf-8")
    slug = name.strip().lower().replace(" ", "_")

    # Order matters: set the display name first (it keeps spaces/capitals), then
    # replace the remaining TOWN_NAME tokens (paths) with the filesystem slug.
    text = text.replace("name: TOWN_NAME", f"name: {name}", 1)
    text = text.replace("TOWN_NAME", slug)
    text = text.replace("region: REGION", f"region: {region}")
    text = text.replace("province: XX", f"province: {province}")
    text = text.replace('istat_comune_code: "000000"', f'istat_comune_code: "{istat}"')
    text = text.replace(
        "osm_bbox: [MIN_LON, MIN_LAT, MAX_LON, MAX_LAT]   # WGS84 degrees",
        f"osm_bbox: [{bbox[0]}, {bbox[1]}, {bbox[2]}, {bbox[3]}]",
    )

    out_path = Path(out)
    if not out_path.is_absolute():
        out_path = root / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")

    for sub in DATA_SUBDIRS:
        d = root / "data" / slug / sub
        d.mkdir(parents=True, exist_ok=True)
        (d / ".gitkeep").touch()

    # Validate what we wrote (bbox order, modes, etc.).
    load_config(out_path)
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("name", help="comune display name, e.g. 'Casamassima'")
    parser.add_argument("--istat", required=True, help="ISTAT comune code")
    parser.add_argument(
        "--bbox", required=True, nargs=4, type=float,
        metavar=("MIN_LON", "MIN_LAT", "MAX_LON", "MAX_LAT"),
    )
    parser.add_argument("--region", default="REGION")
    parser.add_argument("--province", default="XX")
    parser.add_argument("--out", default=None, help="output config path")
    args = parser.parse_args(argv)

    out = args.out or f"config/{args.name.strip().lower().replace(' ', '_')}.yaml"
    path = scaffold_town(
        args.name, args.istat, list(args.bbox), out,
        region=args.region, province=args.province,
    )
    print(f"Wrote {path}")
    print(f"Created data skeleton under data/{args.name.strip().lower().replace(' ', '_')}/")
    print("Next: drop in data, then run  python -m network.centrality --config", path)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
