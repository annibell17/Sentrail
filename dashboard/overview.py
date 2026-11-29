import streamlit as st
import pandas as pd

def render_overview():
    """Render static overview metrics for demo mode.
    In a real deployment these would be driven by live aggregates.
    """
    # Generate a small sample to compute deterministic placeholders
    from dashboard.demo import get_event_stream
    df = get_event_stream(max_events=10)
    vehicle_count = df["vehicle_id"].nunique() if "vehicle_id" in df.columns else 0
    event_count = len(df)
    # Simple anomaly count placeholder (none in synthetic data)
    anomaly_count = 0
    # High risk count placeholder (none)
    high_risk = 0
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="Vehicles monitored", value=vehicle_count)
    with col2:
        st.metric(label="Telemetry events (last 10)", value=event_count)
    with col3:
        st.metric(label="Active anomalies", value=anomaly_count)
    with col4:
        st.metric(label="High‑risk segments", value=high_risk)
