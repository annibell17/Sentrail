# -*- coding: utf-8 -*-
"""Sentrail core package.

The package provides three main components that together form the
platform‑independent core intelligence engine:

* :mod:`telemetry_generator` – synthetic vehicle telemetry generator.
* :mod:`anomaly_detector` – rule‑based detection of driving anomalies.
* :mod:`risk_engine` – aggregation of anomalies into road‑segment risk scores.

All code is pure Python and has no external runtime dependencies apart from
the standard library.  Optional third‑party libraries (``pandas`` and ``numpy``)
are listed in ``requirements.txt`` for developers who want convenient data
structures.
"""
