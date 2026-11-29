
# -*- coding: utf-8 -*-
"""Collective road-risk intelligence engine."""

from __future__ import annotations

import math
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass
class SegmentState:
    """State maintained for one geographic road segment."""

    vehicles: set = field(default_factory=set)
    severity_sum: float = 0.0
    last_update: int = 0
    last_risk: str | None = None
    events: List[Tuple[int, str, float]] = field(default_factory=list)

    def prune(self, cutoff_ms: int) -> None:
        """Remove expired events while retaining residual risk for decay."""
        previous_score = self.severity_sum

        self.events = [
            (ts, vid, severity)
            for ts, vid, severity in self.events
            if ts >= cutoff_ms
        ]

        if self.events:
            self.vehicles = {vid for _, vid, _ in self.events}
            self.severity_sum = sum(
                severity for _, _, severity in self.events
            )
            self.last_update = max(
                ts for ts, _, _ in self.events
            )
        else:
            self.vehicles.clear()
            self.severity_sum = previous_score


class RiskEngine:
    """Aggregate vehicle anomalies into geographic road-risk scores."""

    def __init__(
        self,
        grid_resolution_deg: float = 0.01,
        window_seconds: int = 300,
        decay_factor: float = 0.9,
        risk_thresholds: Dict[str, float] | None = None,
    ) -> None:

        if grid_resolution_deg <= 0:
            raise ValueError("grid_resolution_deg must be > 0")

        if window_seconds <= 0:
            raise ValueError("window_seconds must be > 0")

        if not 0 < decay_factor <= 1:
            raise ValueError("decay_factor must be in (0, 1]")

        self.grid_res = grid_resolution_deg
        self.window_ms = window_seconds * 1000
        self.decay = decay_factor

        self.segments: Dict[
            Tuple[int, int], SegmentState
        ] = defaultdict(SegmentState)

        self.thresholds = risk_thresholds or {
            "LOW": 0,
            "MODERATE": 5,
            "HIGH": 15,
            "CRITICAL": 30,
        }

    def _grid_key(self, lat: float, lon: float) -> Tuple[int, int]:
        """Convert coordinates into a geographic grid cell."""
        return (
            math.floor(lat / self.grid_res),
            math.floor(lon / self.grid_res),
        )

    def _center_of(self, key: Tuple[int, int]) -> Tuple[float, float]:
        """Return the geographic center of a grid cell."""
        lat_index, lon_index = key

        return (
            (lat_index + 0.5) * self.grid_res,
            (lon_index + 0.5) * self.grid_res,
        )

    def _classify(self, score: float) -> str:
        """Classify a numeric risk score."""
        if score < self.thresholds["MODERATE"]:
            return "LOW"

        if score < self.thresholds["HIGH"]:
            return "MODERATE"

        if score < self.thresholds["CRITICAL"]:
            return "HIGH"

        return "CRITICAL"

    def ingest(self, anomaly: dict) -> None:
        """Add one detected anomaly to its geographic segment."""
        if not isinstance(anomaly, dict):
            return

        try:
            lat = float(anomaly["latitude"])
            lon = float(anomaly["longitude"])
            vehicle_id = anomaly["vehicle_id"]
            severity = float(anomaly.get("severity", 1.0))
            timestamp = int(
                anomaly.get("timestamp", time.time() * 1000)
            )

            if not math.isfinite(lat) or not math.isfinite(lon):
                return

            if not math.isfinite(severity) or severity < 0:
                return

            if vehicle_id is None:
                return

        except (KeyError, TypeError, ValueError, OverflowError):
            return

        key = self._grid_key(lat, lon)
        segment = self.segments[key]

        segment.events.append(
            (timestamp, str(vehicle_id), severity)
        )
        segment.vehicles.add(str(vehicle_id))
        segment.severity_sum += severity
        segment.last_update = max(segment.last_update, timestamp)

    def _expire_and_decay(self) -> None:
        """Expire old observations and decay residual segment risk."""
        now = int(time.time() * 1000)
        cutoff = now - self.window_ms

        for key in list(self.segments.keys()):
            segment = self.segments[key]
            had_events = bool(segment.events)

            segment.prune(cutoff)

            if not segment.events:
                if had_events or segment.severity_sum > 0:
                    segment.severity_sum *= self.decay

                if segment.severity_sum <= 1e-9:
                    del self.segments[key]

    def current_risks(self) -> List[dict]:
        """Return risk alerts for segments whose risk level changed."""
        self._expire_and_decay()

        risks = []

        for key, segment in self.segments.items():
            score = segment.severity_sum
            risk_level = self._classify(score)

            # Suppress repeated alerts at the same risk level.
            if segment.last_risk == risk_level:
                continue

            segment.last_risk = risk_level
            center_lat, center_lon = self._center_of(key)

            risks.append({
                "segment_center": (center_lat, center_lon),
                "score": round(score, 2),
                "risk": risk_level,
                "last_update": segment.last_update,
                "vehicle_count": len(segment.vehicles),
            })

        risks.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        return risks
