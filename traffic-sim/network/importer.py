"""OSM → SUMO network import (DESIGN.md §6, Phase 0).

Wraps SUMO's ``netconvert`` to turn the comune's OSM extract into a
``.net.xml``. The *cleaning* of the centro storico (one-ways, turn bans, lane
counts, ZTL boundaries) is done by hand in **netedit** afterwards — see
``docs/CLEANING_CHECKLIST.md`` for the repeatable workflow.

This module is a thin, well-typed orchestration layer: it builds the
``netconvert`` command from the town config and runs it. It requires SUMO on
the analyst's machine (``$SUMO_HOME`` set, ``netconvert`` on PATH); it does not
attempt to vendor or simulate that here.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from common.config import TownConfig
from common.paths import resolve


class SumoNotFoundError(RuntimeError):
    """Raised when a required SUMO binary is not on PATH."""


def _require_binary(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise SumoNotFoundError(
            f"`{name}` not found on PATH. Install Eclipse SUMO and set $SUMO_HOME "
            "(https://sumo.dlr.de/docs/Installing/)."
        )
    return path


@dataclass
class ImportResult:
    net_xml: Path
    command: list[str]
    returncode: int
    log: str


def build_netconvert_cmd(cfg: TownConfig, osm_file: Path, out_net: Path) -> list[str]:
    """Assemble the ``netconvert`` argv from the town config.

    Pure function (no IO) so it is unit-testable and inspectable before running.
    """
    netconvert = shutil.which("netconvert") or "netconvert"
    cmd = [netconvert, "--osm-files", str(osm_file), "-o", str(out_net)]

    # netconvert guessing/repair flags from config.network.netconvert_opts.
    opts = (cfg.raw.get("network", {}) or {}).get("netconvert_opts", {}) or {}
    for key, value in opts.items():
        flag = f"--{key}"
        if isinstance(value, bool):
            cmd += [flag, "true" if value else "false"]
        else:
            cmd += [flag, str(value)]

    # Keep only the highway classes the config asks for, when specified.
    keep = (cfg.raw.get("osm", {}) or {}).get("keep_highways")
    if keep:
        cmd += ["--keep-edges.by-type", ",".join(f"highway.{h}" for h in keep)]

    return cmd


def import_osm(
    cfg: TownConfig,
    osm_file: str | Path,
    out_net: str | Path | None = None,
) -> ImportResult:
    """Run ``netconvert`` to produce the SUMO net for ``cfg``.

    ``out_net`` defaults to ``config.network.clean_net``. The result is the
    *raw* import; hand-cleaning in netedit is a separate, documented step.
    """
    _require_binary("netconvert")
    osm = resolve(osm_file)
    if not osm.exists():
        raise FileNotFoundError(f"OSM file not found: {osm}")

    target = resolve(out_net or cfg.clean_net or "network/nets/town.net.xml")
    target.parent.mkdir(parents=True, exist_ok=True)

    cmd = build_netconvert_cmd(cfg, osm, target)
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return ImportResult(
        net_xml=target,
        command=cmd,
        returncode=proc.returncode,
        log=proc.stdout + proc.stderr,
    )


def validate_net(net_xml: str | Path) -> str:
    """Run SUMO's network sanity checks (DESIGN.md §6 validation pass).

    Returns the ``netconvert`` warning/check log so the analyst can ground-truth
    disconnected edges, implausible speeds, and inconsistent turn logic.
    """
    _require_binary("netconvert")
    net = resolve(net_xml)
    proc = subprocess.run(
        ["netconvert", "--sumo-net-file", str(net), "--no-output", "true"],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.stdout + proc.stderr
