"""Scenario & intervention engine (DESIGN.md §9) — two orthogonal axes.

* :mod:`scenarios.regimes`        — temporal regimes (axis A): demand profile +
  edge-closure set per regime (AM peak, school run, market day, festa, …).
* :mod:`scenarios.interventions`  — the **fixed, locked** intervention catalogue
  (axis B): one-way flip, road diet, parking, ZTL, signal, closure, new
  development. Each is a parameterized network transform.

Design rule (§9): v1 ships a fixed, well-tested catalogue, not arbitrary edits —
trustworthy in a planner's hands. Widen later.
"""

from scenarios.interventions import CATALOGUE, get_intervention, list_catalogue

__all__ = ["CATALOGUE", "get_intervention", "list_catalogue"]
