"""Intervention base class + result contract (DESIGN.md §9B).

Every intervention is a **parameterized network transform**: it takes the
calibrated baseline network (and possibly the demand) and produces a modified
network/demand for a what-if run. The diversion map (§10) is then computed by
the metrics layer from baseline-vs-intervention flows.

The base nails down a uniform contract so the dashboard can present the locked
catalogue generically: ``label``, a typed ``params`` schema, and
:meth:`apply`. Concrete transforms operate on the SUMO ``.net.xml`` (typically
by editing plain-XML edge/connection/TLS files and re-running ``netconvert``,
or via ``netedit`` batch operations).
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from common.config import TownConfig


@dataclass
class InterventionResult:
    """Outcome of applying an intervention."""

    net_xml: Path
    #: Optional extra demand the intervention induces (e.g. new development) or
    #: removes (e.g. park-and-walk capture at a ZTL boundary).
    extra_routes: Path | None = None
    description: str = ""
    params: dict[str, Any] = field(default_factory=dict)


class Intervention(abc.ABC):
    """Abstract parameterized network transform.

    Subclasses set :attr:`key` and :attr:`label` and implement :meth:`apply`.
    Parameters are passed as keyword args to the constructor and validated in
    :meth:`validate` so the dashboard can surface errors before a run.
    """

    #: Stable catalogue key (snake_case), e.g. ``"one_way"``.
    key: str = "base"
    #: Human-facing label for the planner dashboard.
    label: str = "Intervention"
    #: Short description of parameters for the dashboard form (name -> help).
    param_help: dict[str, str] = {}

    def __init__(self, cfg: TownConfig, **params: Any) -> None:
        self.cfg = cfg
        self.params = params
        self.validate()

    def validate(self) -> None:
        """Validate ``self.params``. Override; default accepts anything."""
        return None

    @abc.abstractmethod
    def apply(self, net_xml: str | Path, out_net: str | Path) -> InterventionResult:
        """Produce the modified network at ``out_net`` and return the result."""
        raise NotImplementedError

    def _not_implemented(self, mechanism: str) -> InterventionResult:
        """Uniform scaffold marker describing the intended SUMO mechanism."""
        raise NotImplementedError(
            f"{type(self).__name__} ({self.key}) is scaffolded. "
            f"Intended mechanism: {mechanism} "
            "See DESIGN.md §9 and docs/ROADMAP.md (Phase 4)."
        )
