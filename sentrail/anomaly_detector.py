# -*- coding: utf-8 -*-
"""Rule‑based anomaly detector for synthetic vehicle telemetry.

The detector is deliberately simple and *transparent*: each rule is a
threshold that can be tweaked at runtime via the ``AnomalyConfig`` data
class.  The public API is the ``AnomalyDetector`` class, which exposes a
single ``detect`` method returning a list of anomaly dictionaries – one per
rule that is triggered for the supplied telemetry event.

Typical usage::

    from sentrail.anomaly_detector import AnomalyDetector, AnomalyConfig

    cfg = AnomalyConfig(
        overspeed_kph=120,
        harsh_brake_mps2=6,
        high_accel_mps2=5,
        engine_temp_c=110,
    )
    detector = AnomalyDetector(cfg)
    anomalies = detector.detect(event)

Each anomaly dictionary contains the fields required by the assignment:

* ``vehicle_id``
* ``timestamp``
* ``type`` – a short snake_case identifier
* ``severity`` – numeric score (higher means more serious)
* ``value`` – the observed metric that triggered the rule
* ``threshold`` – the configured limit that was crossed
* ``explanation`` – a human‑readable sentence describing the issue
* ``latitude`` / ``longitude`` – copied from the original event
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class AnomalyConfig:
    """Configurable thresholds for each rule.

    All values are inclusive – a metric *greater than or equal* to the
    threshold triggers an anomaly.  The defaults are intentionally conservative
    and can be overridden by the caller.
    """

    overspeed_kph: float = 130.0
    harsh_brake_mps2: float = 5.0  # deceleration magnitude
    high_accel_mps2: float = 5.0
    engine_temp_c: float = 115.0
    # Severity weights (higher = more severe) – used to compute a numeric
    # severity score for each anomaly type.
    severity_weights: Dict[str, float] | None = None

    def __post_init__(self) -> None:
        if self.severity_weights is None:
            self.severity_weights = {
                "overspeed": 2.0,
                "harsh_braking": 1.5,
                "high_acceleration": 1.5,
                "engine_overheat": 2.0,
            }


class AnomalyDetector:
    """Detects rule‑based anomalies in a telemetry event.

    The detector does *not* maintain any internal state – it is pure
    functional, which makes it easy to test and to run in parallel across
    many workers.
    """

    def __init__(self, config: AnomalyConfig | None = None) -> None:
        self.cfg = config if config is not None else AnomalyConfig()

    # ---------------------------------------------------------------------
    # Public API
    # ---------------------------------------------------------------------
    def detect(self, event: Dict) -> List[Dict]:
        """Return a list of anomaly dictionaries for *event*.

        If no rule matches, the list is empty.
        """
        # --- Input validation -------------------------------------------------
        required_fields = [
            "vehicle_id",
            "timestamp",
            "latitude",
            "longitude",
            "speed",
            "braking_intensity",
            "acceleration",
            "engine_temperature",
        ]
        missing = [f for f in required_fields if f not in event]
        if missing:
            raise ValueError(f"Telemetry event missing required fields: {missing}")
        # Ensure numeric fields are of a proper type (int or float).  Non‑numeric
        # values are considered malformed and also raise.
        numeric_fields = [
            "timestamp",
            "latitude",
            "longitude",
            "speed",
            "braking_intensity",
            "acceleration",
            "engine_temperature",
        ]
        for f in numeric_fields:
            val = event.get(f)
            if not isinstance(val, (int, float)):
                raise ValueError(f"Telemetry field '{f}' must be numeric, got {type(val)}")
        # ----------------------------------------------------------------------
        anomalies: List[Dict] = []
        # Helper to build a uniform anomaly dict.
        def make(type_name: str, value: float, threshold: float, explanation: str, severity: float) -> Dict:
            return {
                "vehicle_id": event.get("vehicle_id"),
                "timestamp": event.get("timestamp"),
                "type": type_name,
                "severity": severity,
                "value": value,
                "threshold": threshold,
                "explanation": explanation,
                "latitude": event.get("latitude"),
                "longitude": event.get("longitude"),
            }

        # 1. Overspeed
        speed = event.get("speed", 0.0)
        if speed >= self.cfg.overspeed_kph:
            anomalies.append(
                make(
                    "overspeed",
                    speed,
                    self.cfg.overspeed_kph,
                    f"Vehicle travelling at {speed:.1f} km/h exceeds the configured limit of {self.cfg.overspeed_kph} km/h.",
                    self.cfg.severity_weights.get("overspeed", 1.0),
                )
            )

        # 2. Harsh braking – we treat *braking_intensity* as a positive decel value.
        brake = event.get("braking_intensity", 0.0)
        if brake >= self.cfg.harsh_brake_mps2:
            anomalies.append(
                make(
                    "harsh_braking",
                    brake,
                    self.cfg.harsh_brake_mps2,
                    f"Hard brake of {brake:.2f} m/s² detected (threshold {self.cfg.harsh_brake_mps2} m/s²).",
                    self.cfg.severity_weights.get("harsh_braking", 1.0),
                )
            )

        # 3. High acceleration (positive accel)
        accel = event.get("acceleration", 0.0)
        if accel >= self.cfg.high_accel_mps2:
            anomalies.append(
                make(
                    "high_acceleration",
                    accel,
                    self.cfg.high_accel_mps2,
                    f"Rapid acceleration of {accel:.2f} m/s² exceeds the threshold of {self.cfg.high_accel_mps2} m/s².",
                    self.cfg.severity_weights.get("high_acceleration", 1.0),
                )
            )

        # 4. Engine over‑temperature
        temp = event.get("engine_temperature", 0.0)
        if temp >= self.cfg.engine_temp_c:
            anomalies.append(
                make(
                    "engine_overheat",
                    temp,
                    self.cfg.engine_temp_c,
                    f"Engine temperature {temp:.1f} °C exceeds safe limit of {self.cfg.engine_temp_c} °C.",
                    self.cfg.severity_weights.get("engine_overheat", 1.0),
                )
            )

        return anomalies
        """Return a list of anomaly dictionaries for *event*.

        If no rule matches, the list is empty.
        """
        anomalies: List[Dict] = []
        # Helper to build a uniform anomaly dict.
        def make(type_name: str, value: float, threshold: float, explanation: str, severity: float) -> Dict:
            return {
                "vehicle_id": event.get("vehicle_id"),
                "timestamp": event.get("timestamp"),
                "type": type_name,
                "severity": severity,
                "value": value,
                "threshold": threshold,
                "explanation": explanation,
                "latitude": event.get("latitude"),
                "longitude": event.get("longitude"),
            }

        # 1. Overspeed
        speed = event.get("speed", 0.0)
        if speed >= self.cfg.overspeed_kph:
            anomalies.append(
                make(
                    "overspeed",
                    speed,
                    self.cfg.overspeed_kph,
                    f"Vehicle travelling at {speed:.1f} km/h exceeds the configured limit of {self.cfg.overspeed_kph} km/h.",
                    self.cfg.severity_weights.get("overspeed", 1.0),
                )
            )

        # 2. Harsh braking – we treat *braking_intensity* as a positive decel value.
        brake = event.get("braking_intensity", 0.0)
        if brake >= self.cfg.harsh_brake_mps2:
            anomalies.append(
                make(
                    "harsh_braking",
                    brake,
                    self.cfg.harsh_brake_mps2,
                    f"Hard brake of {brake:.2f} m/s² detected (threshold {self.cfg.harsh_brake_mps2} m/s²).",
                    self.cfg.severity_weights.get("harsh_braking", 1.0),
                )
            )

        # 3. High acceleration (positive accel)
        accel = event.get("acceleration", 0.0)
        if accel >= self.cfg.high_accel_mps2:
            anomalies.append(
                make(
                    "high_acceleration",
                    accel,
                    self.cfg.high_accel_mps2,
                    f"Rapid acceleration of {accel:.2f} m/s² exceeds the threshold of {self.cfg.high_accel_mps2} m/s².",
                    self.cfg.severity_weights.get("high_acceleration", 1.0),
                )
            )

        # 4. Engine over‑temperature
        temp = event.get("engine_temperature", 0.0)
        if temp >= self.cfg.engine_temp_c:
            anomalies.append(
                make(
                    "engine_overheat",
                    temp,
                    self.cfg.engine_temp_c,
                    f"Engine temperature {temp:.1f} °C exceeds safe limit of {self.cfg.engine_temp_c} °C.",
                    self.cfg.severity_weights.get("engine_overheat", 1.0),
                )
            )

        return anomalies
