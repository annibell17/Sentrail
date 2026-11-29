import unittest
import time
from unittest.mock import patch

from sentrail.risk_engine import RiskEngine

class TestRiskEngine(unittest.TestCase):
    def setUp(self):
        # Use a small window for easy expiry testing and a known decay factor.
        self.engine = RiskEngine(grid_resolution_deg=0.01, window_seconds=2, decay_factor=0.5)
        # Fixed base timestamp in ms (e.g., epoch 1_600_000_000_000)
        self.base_ts = int(time.time() * 1000)

    def _make_anomaly(self, vehicle_id, lat, lon, severity=1.0, ts_offset=0):
        return {
            "vehicle_id": vehicle_id,
            "timestamp": self.base_ts + ts_offset,
            "severity": severity,
            "latitude": lat,
            "longitude": lon,
        }

    def test_default_initialization(self):
        default_engine = RiskEngine()
        self.assertEqual(default_engine.grid_res, 0.01)
        self.assertEqual(default_engine.window_ms, 300_000)  # 300s * 1000
        self.assertEqual(default_engine.decay, 0.9)
        self.assertDictEqual(default_engine.thresholds, {"LOW": 0, "MODERATE": 5, "HIGH": 15, "CRITICAL": 30})

    def test_grid_bucketing_same_segment(self):
        # Two events within the same grid cell should be aggregated.
        a1 = self._make_anomaly("veh-1", 10.001, 20.001, severity=2.0)
        a2 = self._make_anomaly("veh-2", 10.0015, 20.0015, severity=3.0)
        self.engine.ingest(a1)
        self.engine.ingest(a2)
        risks = self.engine.current_risks()
        self.assertEqual(len(risks), 1)
        risk = risks[0]
        # severity sum should be 5.0
        self.assertAlmostEqual(risk["score"], 5.0)
        # distinct vehicle count should be 2
        self.assertEqual(risk["vehicle_count"], 2)

    def test_grid_bucketing_separate_segments(self):
        a1 = self._make_anomaly("veh-1", 0.0, 0.0)
        a2 = self._make_anomaly("veh-2", 0.02, 0.02)  # beyond 0.01 grid
        self.engine.ingest(a1)
        self.engine.ingest(a2)
        risks = self.engine.current_risks()
        self.assertEqual(len(risks), 2)
        # each segment should have its own vehicle count of 1
        self.assertCountEqual([r["vehicle_count"] for r in risks], [1, 1])

    def test_distinct_vehicle_count(self):
        a1 = self._make_anomaly("veh-1", 5.0, 5.0, severity=1.0)
        a2 = self._make_anomaly("veh-1", 5.0, 5.0, severity=2.0)  # same vehicle, same segment
        self.engine.ingest(a1)
        self.engine.ingest(a2)
        risks = self.engine.current_risks()
        self.assertEqual(len(risks), 1)
        self.assertEqual(risks[0]["vehicle_count"], 1)
        self.assertAlmostEqual(risks[0]["score"], 3.0)

    def test_risk_classification(self):
        # Score 6 should be MODERATE (threshold 5), 16 should be HIGH, 31 CRITICAL.
        a1 = self._make_anomaly("v1", 1.0, 1.0, severity=6.0)
        self.engine.ingest(a1)
        risks = self.engine.current_risks()
        self.assertEqual(risks[0]["risk"], "MODERATE")
        # Add more severity to cross HIGH threshold.
        a2 = self._make_anomaly("v2", 1.0, 1.0, severity=10.0)
        self.engine.ingest(a2)
        risks = self.engine.current_risks()
        self.assertEqual(risks[0]["risk"], "HIGH")
        # Add to cross CRITICAL.
        a3 = self._make_anomaly("v3", 1.0, 1.0, severity=15.0)
        self.engine.ingest(a3)
        risks = self.engine.current_risks()
        self.assertEqual(risks[0]["risk"], "CRITICAL")

    def test_time_window_expiry(self):
        # Use a small window of 1 second (1000 ms) for the test.
        small_engine = RiskEngine(grid_resolution_deg=0.01, window_seconds=1, decay_factor=0.9)
        # Current mocked time = base_ts / 1000 seconds.
        with patch('time.time', return_value=self.base_ts / 1000):
            a1 = self._make_anomaly("v1", 0.0, 0.0, severity=5.0, ts_offset=0)
            small_engine.ingest(a1)
            # First call returns the risk.
            risks = small_engine.current_risks()
            self.assertEqual(len(risks), 1)
        # Advance time beyond window (2 seconds later).
        with patch('time.time', return_value=(self.base_ts + 3000) / 1000):
            # No new events; calling current_risks should prune the old one.
            risks = small_engine.current_risks()
            # After pruning the stale event, the segment decays (0.9 factor) but remains
            # because the lowest threshold is 0. Expect a single LOW‑risk entry.
            self.assertEqual(len(risks), 1)
            self.assertEqual(risks[0]["risk"], "LOW")

    def test_decay_of_empty_segment(self):
        # Create engine with a fast decay to observe effect.
        decay_engine = RiskEngine(grid_resolution_deg=0.01, window_seconds=1, decay_factor=0.5)
        with patch('time.time', return_value=self.base_ts / 1000):
            a = self._make_anomaly("v1", 0.0, 0.0, severity=20.0)
            decay_engine.ingest(a)
            # First risk should be HIGH (threshold 15).
            self.assertEqual(decay_engine.current_risks()[0]["risk"], "HIGH")
        # Advance time beyond window so the segment becomes empty.
        with patch('time.time', return_value=(self.base_ts + 2000) / 1000):
            # Call current_risks again – this triggers decay.
            risks = decay_engine.current_risks()
            # After decay (0.5 factor) the score becomes 10 which maps to MODERATE.
            self.assertEqual(risks[0]["risk"], "MODERATE")

    def test_alert_generation_and_duplicate_suppression(self):
        a = self._make_anomaly("v1", 0.0, 0.0, severity=6.0)
        self.engine.ingest(a)
        # First call should emit an alert.
        first = self.engine.current_risks()
        self.assertEqual(len(first), 1)
        # Second call without new data should emit nothing (duplicate suppressed).
        second = self.engine.current_risks()
        self.assertEqual(second, [])
        # Inject another anomaly that raises risk level.
        a2 = self._make_anomaly("v2", 0.0, 0.0, severity=10.0)
        self.engine.ingest(a2)
        third = self.engine.current_risks()
        self.assertEqual(len(third), 1)
        self.assertNotEqual(third[0]["risk"], first[0]["risk"])  # level changed

    def test_handling_of_empty_input(self):
        # No ingest – current_risks should simply return empty list.
        self.assertEqual(self.engine.current_risks(), [])

    def test_malformed_event_is_ignored(self):
        # Missing latitude/lon – engine should skip without raising.
        malformed = {"vehicle_id": "v1", "timestamp": self.base_ts, "severity": 5}
        # Should not raise.
        self.engine.ingest(malformed)
        self.assertEqual(self.engine.current_risks(), [])

if __name__ == "__main__":
    unittest.main()

