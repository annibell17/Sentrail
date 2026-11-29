import time
import pandas as pd
from sentrail.telemetry_generator import TelemetryGenerator


def get_event_stream(max_events: int = 20) -> pd.DataFrame:
    """Generate recent, reproducible synthetic telemetry for demo purposes."""

    gen = TelemetryGenerator(
        seed=12345,
        event_rate_hz=10,
        anomaly_rate=0.25,
        start_timestamp_ms=int(time.time() * 1000),
    )

    rows = []
    for _ in range(max_events):
        rows.append(next(gen))

    return pd.DataFrame(rows)
