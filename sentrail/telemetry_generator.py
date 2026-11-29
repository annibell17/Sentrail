# -*- coding: utf-8 -*-
"""Synthetic vehicle telemetry generator.

The generator produces an infinite iterator of telemetry events.  Each event
is a plain Python ``dict`` with the fields required by the assignment.  The
implementation is deliberately lightweight – it uses only the standard
library and can be seeded for reproducible runs.

Typical usage::

    from sentrail.telemetry_generator import TelemetryGenerator

    gen = TelemetryGenerator(
        vehicle_count=5,
        event_rate_hz=2,
        seed=42,
        anomaly_rate=0.05,
    )
    for event in gen:
        # send to Kafka, run detector, …
        ...

Parameters
----------
vehicle_count: int
    Number of distinct vehicles that will be simulated.

event_rate_hz: float
    Approximate number of events per second *per vehicle*.

seed: int | None
    Random seed for reproducibility.  ``None`` uses system entropy.

anomaly_rate: float (0‑1)
    Fraction of events that will contain an *anomalous* value.  The actual
    anomaly type is chosen randomly from a small pool.
"""

from __future__ import annotations
import math
import random
import time
import itertools
from dataclasses import dataclass, field
from typing import Dict, Iterator, List


@dataclass
class VehicleState:
    """Internal mutable state for a single simulated vehicle."""

    vehicle_id: str
    latitude: float = 0.0
    longitude: float = 0.0
    speed: float = 0.0  # km/h
    heading: float = 0.0  # degrees, 0‑360
    engine_temp: float = 90.0  # Celsius, typical idle temperature
    # we keep the previous speed to compute acceleration later
    _prev_speed: float = field(default=0.0, init=False)

    def update(self, dt: float, rnd: random.Random) -> Dict:
        """Advance the vehicle state by *dt* seconds and return a telemetry dict.

        The movement model is extremely simple – a small random walk that
        respects ``heading`` and ``speed``.  This is sufficient for a demo
        generator and keeps the code dependency‑free.
        """
        # Update heading a little (random drift)
        self.heading = (self.heading + rnd.uniform(-5, 5)) % 360
        # Update position using a naive equirectangular approximation –
        # accurate enough for the small distances we simulate.
        distance_km = self.speed * dt / 3600.0  # km travelled in dt seconds
        # Approximate 1 degree lat ~ 111 km, 1 degree lon ~ 111*cos(lat)
        deg_per_km_lat = 1.0 / 111.0
        deg_per_km_lon = 1.0 / (111.0 * max(0.0001, math.cos(math.radians(self.latitude))))
        rad = math.radians(self.heading)
        self.latitude += distance_km * math.cos(rad) * deg_per_km_lat
        self.longitude += distance_km * math.sin(rad) * deg_per_km_lon
        # Add small random jitter to speed (simulate driver behaviour)
        self._prev_speed = self.speed
        self.speed = max(0.0, self.speed + rnd.uniform(-2, 2))
        # Engine temperature drifts slowly towards a baseline plus a factor of speed
        target_temp = 80 + 0.05 * self.speed
        self.engine_temp += (target_temp - self.engine_temp) * 0.1
        # Build the event dict
        event = {
            "vehicle_id": self.vehicle_id,
            "timestamp": int(time.time() * 1000),  # epoch ms
            "latitude": round(self.latitude, 6),
            "longitude": round(self.longitude, 6),
            "speed": float(round(self.speed, 2)),
            "acceleration": float(round((self.speed - self._prev_speed) / dt, 2)),
            "braking_intensity": float(round(max(0, - (self.speed - self._prev_speed) / dt), 2)),
            "engine_temperature": float(round(self.engine_temp, 1)),
            "synthetic": True,
        }
        return event
        self.heading = (self.heading + random.uniform(-5, 5)) % 360
        # Update position using a naive equirectangular approximation –
        # accurate enough for the small distances we simulate.
        distance_km = self.speed * dt / 3600.0  # km travelled in dt seconds
        # Approximate 1 degree lat ~ 111 km, 1 degree lon ~ 111*cos(lat)
        deg_per_km_lat = 1.0 / 111.0
        deg_per_km_lon = 1.0 / (111.0 * max(0.0001, math.cos(math.radians(self.latitude))))
        rad = math.radians(self.heading)
        self.latitude += distance_km * math.cos(rad) * deg_per_km_lat
        self.longitude += distance_km * math.sin(rad) * deg_per_km_lon
        # Add small random jitter to speed (simulate driver behaviour)
        self._prev_speed = self.speed
        self.speed = max(0.0, self.speed + random.uniform(-2, 2))
        # Engine temperature drifts slowly towards a baseline plus a factor of speed
        target_temp = 80 + 0.05 * self.speed
        self.engine_temp += (target_temp - self.engine_temp) * 0.1
        # Build the event dict
        event = {
            "vehicle_id": self.vehicle_id,
            "timestamp": int(time.time() * 1000),  # epoch ms
            "latitude": round(self.latitude, 6),
            "longitude": round(self.longitude, 6),
            "speed": round(self.speed, 2),
            "acceleration": round((self.speed - self._prev_speed) / dt, 2),
            "braking_intensity": round(max(0, - (self.speed - self._prev_speed) / dt), 2),
            "engine_temperature": round(self.engine_temp, 1),
            "synthetic": True,
        }
        return event


class TelemetryGenerator(Iterator[Dict]):
    """Iterates over synthetic telemetry events.

    The iterator yields events continuously; the caller decides when to stop.
    ``event_rate_hz`` controls the average inter‑event interval per vehicle.
    """

    def __init__(
        self,
        vehicle_count: int = 10,
        event_rate_hz: float = 1.0,
              seed: int | None = None,
        anomaly_rate: float = 0.0,
        start_timestamp_ms: int | None = None,
    ) -> None:
        if vehicle_count <= 0:
            raise ValueError("vehicle_count must be > 0")
        if event_rate_hz <= 0:
            raise ValueError("event_rate_hz must be > 0")
        if not (0.0 <= anomaly_rate <= 1.0):
            raise ValueError("anomaly_rate must be between 0 and 1")
        self._rand = random.Random(seed)
        self.vehicle_count = vehicle_count
        self.event_interval = 1.0 / event_rate_hz
        self.anomaly_rate = anomaly_rate
        self._current_timestamp_ms = (
            float(start_timestamp_ms) if start_timestamp_ms is not None else None
        )
        # Initialise a list of VehicleState objects with random start positions.
        self.vehicles: List[VehicleState] = []
        for i in range(vehicle_count):
            v = VehicleState(
                vehicle_id=f"veh-{i+1:04d}",
                latitude=self._rand.uniform(-90, 90),
                longitude=self._rand.uniform(-180, 180),
                speed=self._rand.uniform(0, 30),
                heading=self._rand.uniform(0, 360),
                engine_temp=self._rand.uniform(80, 100),
            )
            self.vehicles.append(v)
        # Pre‑compute an infinite cycle of vehicle indices so that each vehicle
        # gets a turn in round‑robin order.
        self._vehicle_cycle = itertools.cycle(self.vehicles)

    # ---------------------------------------------------------------------
    # Iterator protocol
    # ---------------------------------------------------------------------
    def __iter__(self) -> "TelemetryGenerator":
        return self

    def __next__(self) -> Dict:
        # Sleep the appropriate interval (real‑time simulation).  In a test
        # environment the caller can monkey‑patch ``time.sleep`` to speed up.
        time.sleep(self.event_interval)
        vehicle = next(self._vehicle_cycle)
        event = vehicle.update(self.event_interval, self._rand)
        if self._current_timestamp_ms is not None:
            event["timestamp"] = int(round(self._current_timestamp_ms))
            self._current_timestamp_ms += self.event_interval * 1000
        # Possibly inject an anomalous value according to ``anomaly_rate``.
        if self._rand.random() < self.anomaly_rate:
            event = self._inject_anomaly(event)
        return event

    # ---------------------------------------------------------------------
    # Anomaly injection – used only for the synthetic generator, not for the
    # detection engine.
    # ---------------------------------------------------------------------
    def _inject_anomaly(self, event: Dict) -> Dict:
        anomaly_type = self._rand.choice(
            ["harsh_braking", "overspeed", "high_acceleration", "engine_overheat"]
        )
        if anomaly_type == "harsh_braking":
            event["braking_intensity"] = self._rand.uniform(5, 12)  # m/s²
        elif anomaly_type == "overspeed":
            event["speed"] = self._rand.uniform(130, 180)  # km/h
        elif anomaly_type == "high_acceleration":
            event["acceleration"] = self._rand.uniform(5, 12)
        elif anomaly_type == "engine_overheat":
            event["engine_temperature"] = self._rand.uniform(110, 130)
        # Mark the event – the downstream detector can still treat it normally.
        event["anomaly_injected"] = True
        return event
