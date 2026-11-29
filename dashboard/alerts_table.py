import streamlit as st
import pandas as pd
from sentrail.anomaly_detector import AnomalyDetector


def render_alerts_table(df: pd.DataFrame):
    """Detect and display all anomalies in telemetry events."""

    if df.empty:
        st.info("No telemetry data.")
        return

    detector = AnomalyDetector()
    alerts = []

    for _, row in df.iterrows():
        event = row.to_dict()

        try:
            anomalies = detector.detect(event)
        except (ValueError, TypeError, KeyError) as exc:
            st.warning(f"Could not process an event: {exc}")
            continue

        for anomaly in anomalies:
            alerts.append({
                "vehicle_id": anomaly.get("vehicle_id"),
                "timestamp": anomaly.get("timestamp"),
                "type": anomaly.get("type", "unknown"),
                "severity": anomaly.get("severity", 0),
                "value": anomaly.get("value"),
                "threshold": anomaly.get("threshold"),
                "explanation": anomaly.get("explanation", ""),
            })

    if not alerts:
        st.info("No anomalies detected in the current telemetry batch.")
        return

    alerts_df = pd.DataFrame(alerts)
    st.dataframe(alerts_df, use_container_width=True)
