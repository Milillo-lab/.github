"""Append-only audit log for calibration + scenario runs (DESIGN.md §14).

Planners make official decisions on this tool's output, so every run is logged
with its inputs, network version, and goodness-of-fit metrics. The log is a
JSON-Lines file under ``runs/`` — one line per run, append-only, easy to diff
and grep, never rewritten.

This module is intentionally dependency-free (stdlib only).
"""

from __future__ import annotations

import json
import os
import socket
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from common.paths import repo_root

DEFAULT_LOG = "runs/run_log.jsonl"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class RunRecord:
    """One auditable run (a calibration iteration set or a scenario evaluation)."""

    kind: str  # "calibration" | "baseline" | "scenario" | "centrality"
    town: str
    network_version: str | None = None
    inputs: dict[str, Any] = field(default_factory=dict)
    params: dict[str, Any] = field(default_factory=dict)
    metrics: dict[str, Any] = field(default_factory=dict)
    notes: str = ""
    run_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    timestamp: str = field(default_factory=_utc_now_iso)
    host: str = field(default_factory=socket.gethostname)
    user: str = field(default_factory=lambda: os.environ.get("USER", "unknown"))

    def to_json(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "timestamp": self.timestamp,
            "kind": self.kind,
            "town": self.town,
            "network_version": self.network_version,
            "host": self.host,
            "user": self.user,
            "inputs": self.inputs,
            "params": self.params,
            "metrics": self.metrics,
            "notes": self.notes,
        }


def log_run(record: RunRecord, log_path: str | Path | None = None) -> str:
    """Append ``record`` to the run log and return its ``run_id``."""
    path = Path(log_path) if log_path else (repo_root() / DEFAULT_LOG)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record.to_json(), ensure_ascii=False) + "\n")
    return record.run_id


def read_runs(log_path: str | Path | None = None) -> list[dict[str, Any]]:
    """Read all run records back (newest last). Returns [] if the log is absent."""
    path = Path(log_path) if log_path else (repo_root() / DEFAULT_LOG)
    if not path.exists():
        return []
    out: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out
