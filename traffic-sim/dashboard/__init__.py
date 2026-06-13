"""Planner dashboard + reporting (DESIGN.md §11).

A **read-and-explore** interface: planners pick a regime + an intervention from
the locked catalogue, run it, and read before/after maps, a diversion map, and a
KPI panel. They cannot edit the calibrated model.

* :mod:`dashboard.app`       — Streamlit app (skeleton).
* :mod:`dashboard.reporting` — GeoJSON + council-ready PDF export.
"""
