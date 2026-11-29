import unittest
from sentrail.anomaly_detector import AnomalyDetector, AnomalyConfig

class TestAnomalyDetector(unittest.TestCase):
    def setUp(self):
        # Use low thresholds for easy testing
        self.cfg = AnomalyConfig(
            overspeed_kph=100,
            harsh_brake_mps2=4,
            high_accel_mps2=3,
            engine_temp_c=90,
        )
        self.detector = AnomalyDetector(self.cfg)
        self.base_event = {
            "vehicle_id": "veh-0001",
            "timestamp": 1_700_000_000_000,
            "latitude": 0.0,
            "longitude": 0.0,
            "speed": 0.0,
            "braking_intensity": 0.0,
            "acceleration": 0.0,
            "engine_temperature": 80.0,
        }

    def test_overspeed_detection(self):
        ev = self.base_event.copy()
        ev["speed"] = 120.0  # above 100
        anomalies = self.detector.detect(ev)
        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["type"], "overspeed")
        self.assertGreater(anomalies[0]["severity"], 0)

    def test_harsh_braking_detection(self):
        ev = self.base_event.copy()
        ev["braking_intensity"] = 5.0  # above 4
        anomalies = self.detector.detect(ev)
        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["type"], "harsh_braking")

    def test_high_acceleration_detection(self):
        ev = self.base_event.copy()
        ev["acceleration"] = 4.0  # above 3
        anomalies = self.detector.detect(ev)
        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["type"], "high_acceleration")

    def test_engine_overheat_detection(self):
        ev = self.base_event.copy()
        ev["engine_temperature"] = 100.0  # above 90
        anomalies = self.detector.detect(ev)
        self.assertEqual(len(anomalies), 1)
        self.assertEqual(anomalies[0]["type"], "engine_overheat")

    def test_multiple_anomalies(self):
        ev = self.base_event.copy()
        ev.update({"speed": 150, "braking_intensity": 6, "acceleration": 5, "engine_temperature": 120})
        anomalies = self.detector.detect(ev)
        self.assertEqual(len(anomalies), 4)
        types = {a["type"] for a in anomalies}
        self.assertSetEqual(types, {"overspeed", "harsh_braking", "high_acceleration", "engine_overheat"})

    def test_boundary_conditions(self):
        # values exactly on thresholds should trigger
        ev = self.base_event.copy()
        ev["speed"] = self.cfg.overspeed_kph
        ev["braking_intensity"] = self.cfg.harsh_brake_mps2
        ev["acceleration"] = self.cfg.high_accel_mps2
        ev["engine_temperature"] = self.cfg.engine_temp_c
        anomalies = self.detector.detect(ev)
        self.assertEqual(len(anomalies), 4)

    def test_no_anomalies_below_threshold(self):
        ev = self.base_event.copy()
        ev["speed"] = self.cfg.overspeed_kph - 0.1
        ev["braking_intensity"] = self.cfg.harsh_brake_mps2 - 0.1
        ev["acceleration"] = self.cfg.high_accel_mps2 - 0.1
        ev["engine_temperature"] = self.cfg.engine_temp_c - 0.1
        anomalies = self.detector.detect(ev)
        self.assertEqual(anomalies, [])

    def test_missing_fields_raises(self):
        ev = {"vehicle_id": "v1"}  # missing many fields
        with self.assertRaises(ValueError):
            self.detector.detect(ev)

    def test_invalid_type_raises(self):
        ev = self.base_event.copy()
        ev["speed"] = "fast"
        with self.assertRaises(ValueError):
            self.detector.detect(ev)

if __name__ == "__main__":
    unittest.main()
