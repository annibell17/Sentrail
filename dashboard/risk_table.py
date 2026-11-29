import streamlit as st
import pandas as pd
from sentrail.risk_engine import RiskEngine
from sentrail.anomaly_detector import AnomalyDetector


def render_risk_table(df: pd.DataFrame):
    """Run telemetry through the anomaly detector and risk engine."""

    if df.empty:
        st.info("No telemetry data available.")
        return

    detector = AnomalyDetector()
    engine = RiskEngine()
    anomaly_count = 0

    for _, row in df.iterrows():
        event = row.to_dict()
        anomalies = detector.detect(event)

        for anomaly in anomalies:
            engine.ingest(anomaly)
            anomaly_count += 1

    st.caption(
        f"{anomaly_count} anomalies detected "
        f"from {len(df)} telemetry events."
    )

    risks = engine.current_risks()

    if not risks:
        st.info("No active risk-level changes detected.")
        return

    risk_df = pd.DataFrame(risks)
    risk_df = risk_df.rename(columns={
        "segment_center": "Segment coordinates",
        "score": "Risk score",
        "risk": "Risk level",
        "last_update": "Last update (ms)",
        "vehicle_count": "Vehicles affected",
    })

    st.dataframe(risk_df, use_container_width=True)
