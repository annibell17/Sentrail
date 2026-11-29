import streamlit as st
import pandas as pd
from dashboard.demo import get_event_stream
from dashboard.overview import render_overview
from dashboard.telemetry_table import render_telemetry_table
from dashboard.risk_table import render_risk_table
from dashboard.alerts_table import render_alerts_table
from dashboard.risk_map import render_risk_map

st.set_page_config(page_title="SENTRAIL Dashboard", layout="wide")

# Demo mode banner
def demo_banner():
    st.markdown("<h2 style='color:red; text-align:center;'>DEMO MODE</h2>", unsafe_allow_html=True)

demo_banner()

# Overview metrics
render_overview()

# Generate telemetry DataFrame (deterministic small sample)
telemetry_df = get_event_stream(max_events=30)

st.subheader("Live Telemetry")
render_telemetry_table(telemetry_df)

st.subheader("Risk Engine Results")
render_risk_table(telemetry_df)

st.subheader("Active Alerts")
render_alerts_table(telemetry_df)

st.subheader("Risk Map")
render_risk_map(telemetry_df)
