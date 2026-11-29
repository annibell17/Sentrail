import streamlit as st
import pandas as pd

def render_telemetry_table(df: pd.DataFrame):
    """Display a subset of telemetry columns in a table."""
    if df.empty:
        st.write("No telemetry data.")
        return
    # Choose common columns
    cols = [c for c in ["vehicle_id", "timestamp", "speed", "engine_temperature", "latitude", "longitude"] if c in df.columns]
    st.dataframe(df[cols])
