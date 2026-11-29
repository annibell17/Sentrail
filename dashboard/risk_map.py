import streamlit as st
import pandas as pd
import pydeck as pdk

def render_risk_map(df: pd.DataFrame):
    """Render a simple map showing vehicle positions.
    In a full implementation we would aggregate risk per road segment;
    for the demo we just plot the vehicle locations as points.
    """
    if df.empty:
        st.write("No telemetry data for map.")
        return
    # Expect latitude and longitude columns
    if not ({"latitude", "longitude"} <= set(df.columns)):
        st.write("Telemetry lacks location data.")
        return
    # Create a pydeck layer of points
    data = df[["latitude", "longitude"]].dropna()
    layer = pdk.Layer(
        "ScatterplotLayer",
        data=data,
        get_position="[longitude, latitude]",
        get_fill_color=[255, 0, 0, 140],
        get_radius=200,
        pickable=True,
    )
    view_state = pdk.ViewState(latitude=data["latitude"].mean(), longitude=data["longitude"].mean(), zoom=10)
    r = pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip={"text": "Lat: {latitude}\nLon: {longitude}"})
    st.pydeck_chart(r)
