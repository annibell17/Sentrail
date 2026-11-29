
import unittest
from unittest.mock import patch

from sentrail.telemetry_generator import TelemetryGenerator


class TestTelemetryGenerator(unittest.TestCase):

    def test_seed_reproducibility(self):
        """Generators with the same seed and timestamp should produce identical events."""
        ts0 = 1_700_000_000_000

        gen1 = TelemetryGenerator(
            vehicle_count=3,
            event_rate_hz=2,
            seed=123,
            anomaly_rate=0.0,
            start_timestamp_ms=ts0,
        )

        gen2 = TelemetryGenerator(
            vehicle_count=3,
            event_rate_hz=2,
            seed=123,
            anomaly_rate=0.0,
            start_timestamp_ms=ts0,
        )

        with patch("sentrail.telemetry_generator.time.sleep"):
            events1 = [next(gen1) for _ in range(5)]
            events2 = [next(gen2) for _ in range(5)]

        self.assertEqual(events1, events2)

    def test_event_fields_and_types(self):
        """Each generated event should contain the expected fields and valid values."""
        generator = TelemetryGenerator(
            vehicle_count=2,
            event_rate_hz=2,
            seed=42,
            anomaly_rate=0.0,
            start_timestamp_ms=1_700_000_000_000,
        )

        with patch("sentrail.telemetry_generator.time.sleep"):
            event = next(generator)

        expected_fields = {
            "vehicle_id",
            "timestamp",
            "latitude",
            "longitude",
            "speed",
            "acceleration",
            "braking_intensity",
            "engine_temperature",
            "synthetic",
        }

        self.assertTrue(expected_fields.issubset(event.keys()))
        self.assertIsInstance(event["vehicle_id"], str)
        self.assertIsInstance(event["timestamp"], int)
        self.assertIsInstance(event["latitude"], (int, float))
        self.assertIsInstance(event["longitude"], (int, float))
        self.assertIsInstance(event["speed"], (int, float))
        self.assertIsInstance(event["acceleration"], (int, float))
        self.assertIsInstance(event["braking_intensity"], (int, float))
        self.assertIsInstance(event["engine_temperature"], (int, float))
        self.assertIs(event["synthetic"], True)

    def test_round_robin_vehicle_generation(self):
        """Events should cycle through the configured vehicles."""
        generator = TelemetryGenerator(
            vehicle_count=3,
            event_rate_hz=2,
            seed=42,
            anomaly_rate=0.0,
            start_timestamp_ms=1_700_000_000_000,
        )

        with patch("sentrail.telemetry_generator.time.sleep"):
            vehicle_ids = [next(generator)["vehicle_id"] for _ in range(6)]

        self.assertEqual(
            vehicle_ids,
            [
                "veh-0001",
                "veh-0002",
                "veh-0003",
                "veh-0001",
                "veh-0002",
                "veh-0003",
            ],
        )

    def test_anomaly_injection(self):
        """An anomaly should be injected when anomaly_rate is 1.0."""
        generator = TelemetryGenerator(
            vehicle_count=1,
            event_rate_hz=2,
            seed=42,
            anomaly_rate=1.0,
            start_timestamp_ms=1_700_000_000_000,
        )

        with patch("sentrail.telemetry_generator.time.sleep"):
            event = next(generator)

        self.assertIn("anomaly_injected", event)
        self.assertIs(event["anomaly_injected"], True)

    def test_fixed_timestamps_advance_by_event_interval(self):
        """At 2 Hz, successive event timestamps should be 500 ms apart."""
        ts0 = 1_700_000_000_000

        generator = TelemetryGenerator(
            vehicle_count=2,
            event_rate_hz=2,
            seed=42,
            anomaly_rate=0.0,
            start_timestamp_ms=ts0,
        )

        with patch("sentrail.telemetry_generator.time.sleep"):
            timestamps = [next(generator)["timestamp"] for _ in range(4)]

        self.assertEqual(
            timestamps,
            [ts0, ts0 + 500, ts0 + 1000, ts0 + 1500],
        )


if __name__ == "__main__":
    unittest.main()
