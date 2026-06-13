"""SUMO execution layer (DESIGN.md §3, §4) — one wrapper, three backends.

The rest of the codebase never touches SUMO directly; it goes through
:class:`SumoRunner`, which picks the fastest available backend:

* **libsumo** — in-process, headless, fastest (the default for sweeps/calibration).
* **TraCI**   — subprocess + socket; needed for the GUI or multi-client setups.
* **CLI**     — plain ``sumo``/``sumo-gui`` subprocess for a one-shot run that
  only needs output files (no step-by-step control).

Nothing here imports SUMO at module load, so this file is safe to import in a
SUMO-less environment; backends are probed lazily and missing-SUMO raises a
clear, actionable error at call time. The ``.sumocfg`` writer
(:func:`write_sumocfg`) is pure XML and unit-tested.
"""

from __future__ import annotations

import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from common.sumo import SumoNotFoundError, find_binary


@dataclass
class SumoConfig:
    """Inputs + outputs for a single SUMO run.

    ``route_files`` and ``additional_files`` may list several paths (e.g. a
    calibrated baseline route file plus an intervention overlay). The ``*_output``
    paths, when set, request the corresponding SUMO output (edge-data flows,
    tripinfo travel times, emissions, summary).
    """

    net_file: Path
    route_files: list[Path] = field(default_factory=list)
    additional_files: list[Path] = field(default_factory=list)
    begin: float = 0.0
    end: float = 3600.0
    step_length: float = 1.0
    edgedata_output: Path | None = None
    tripinfo_output: Path | None = None
    emission_output: Path | None = None
    summary_output: Path | None = None
    extra_options: dict[str, str] = field(default_factory=dict)


def _join(paths: Iterable[Path]) -> str:
    return ",".join(str(p) for p in paths)


def write_sumocfg(cfg: SumoConfig, path: str | Path) -> Path:
    """Write a ``.sumocfg`` for ``cfg`` and return its path (pure XML; testable).

    Output requests (edge-data etc.) are emitted as ``<additional-files>`` /
    output options so the same config drives any backend identically.
    """
    root = ET.Element("configuration")
    inp = ET.SubElement(root, "input")
    ET.SubElement(inp, "net-file", value=str(cfg.net_file))
    if cfg.route_files:
        ET.SubElement(inp, "route-files", value=_join(cfg.route_files))

    # Edge-data output is requested via an additional file in SUMO; we generate
    # that meandata definition alongside any user-supplied additional files.
    additional = list(cfg.additional_files)
    if cfg.edgedata_output is not None:
        meandata = Path(path).with_name(Path(path).stem + ".meandata.add.xml")
        _write_meandata(meandata, cfg.edgedata_output, cfg.begin, cfg.end)
        additional.append(meandata)
    if additional:
        ET.SubElement(inp, "additional-files", value=_join(additional))

    time = ET.SubElement(root, "time")
    ET.SubElement(time, "begin", value=str(cfg.begin))
    ET.SubElement(time, "end", value=str(cfg.end))
    ET.SubElement(time, "step-length", value=str(cfg.step_length))

    out = ET.SubElement(root, "output")
    if cfg.tripinfo_output is not None:
        ET.SubElement(out, "tripinfo-output", value=str(cfg.tripinfo_output))
    if cfg.emission_output is not None:
        ET.SubElement(out, "emission-output", value=str(cfg.emission_output))
    if cfg.summary_output is not None:
        ET.SubElement(out, "summary-output", value=str(cfg.summary_output))

    if cfg.extra_options:
        rep = ET.SubElement(root, "report")
        for k, v in cfg.extra_options.items():
            ET.SubElement(rep, k, value=str(v))

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(p, encoding="utf-8", xml_declaration=True)
    return p


def _write_meandata(path: Path, output: Path, begin: float, end: float) -> Path:
    """Write a meandata additional file requesting per-edge aggregated output."""
    root = ET.Element("additional")
    ET.SubElement(
        root,
        "edgeData",
        id="edgedata",
        file=str(output),
        begin=str(begin),
        end=str(end),
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
    return path


def cli_command(cfg: SumoConfig, sumocfg: Path, *, gui: bool = False) -> list[str]:
    """Build the ``sumo``/``sumo-gui`` CLI argv for a one-shot run (pure)."""
    binary = "sumo-gui" if gui else "sumo"
    exe = find_binary(binary)
    return [exe, "-c", str(sumocfg)]


class SumoRunner:
    """Run SUMO via the best available backend.

    Args:
        backend: ``"auto"`` (libsumo → traci → cli), or force one of
            ``"libsumo"``, ``"traci"``, ``"cli"``.
        gui: use ``sumo-gui`` (forces a non-libsumo backend).
    """

    def __init__(self, backend: str = "auto", *, gui: bool = False) -> None:
        self.backend = backend
        self.gui = gui

    def _resolve_backend(self) -> str:
        if self.gui:
            return "cli" if self.backend in ("auto", "cli") else self.backend
        if self.backend != "auto":
            return self.backend
        for name, module in (("libsumo", "libsumo"), ("traci", "traci")):
            try:
                __import__(module)
                return name
            except ImportError:
                continue
        return "cli"

    def run(self, cfg: SumoConfig, *, work_dir: str | Path = "runs/_sumo") -> dict:
        """Run a one-shot simulation; return a small metadata dict.

        Detailed results come from the requested output files (parse them with
        :mod:`metrics.sumo_outputs`). This method only drives the engine.
        """
        work = Path(work_dir)
        work.mkdir(parents=True, exist_ok=True)
        sumocfg = write_sumocfg(cfg, work / "run.sumocfg")
        backend = self._resolve_backend()

        if backend == "cli":
            cmd = cli_command(cfg, sumocfg, gui=self.gui)
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                raise RuntimeError(
                    f"SUMO CLI run failed ({proc.returncode}):\n{proc.stderr}"
                )
            return {"backend": "cli", "sumocfg": str(sumocfg), "returncode": 0}

        # libsumo / traci share the same Python API surface for a plain run.
        module = self._import_backend(backend)
        module.start([find_binary("sumo"), "-c", str(sumocfg)])
        try:
            while module.simulation.getMinExpectedNumber() > 0:
                module.simulationStep()
        finally:
            module.close()
        return {"backend": backend, "sumocfg": str(sumocfg)}

    @staticmethod
    def _import_backend(backend: str):
        try:
            return __import__(backend)
        except ImportError as exc:  # pragma: no cover - depends on SUMO install
            raise SumoNotFoundError(
                f"Backend {backend!r} not importable. Install SUMO and ensure its "
                "Python bindings are on PYTHONPATH ($SUMO_HOME/tools)."
            ) from exc
