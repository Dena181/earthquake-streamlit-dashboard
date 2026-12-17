import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# Filter dashboard
st.sidebar.header("Filter Data")

# Filter kategori magnitudo
categories = ["All"] + sorted(
    df["magnitude_category"].dropna().astype(str).unique().tolist()
)

selected_category = st.sidebar.selectbox(
    "Magnitude Category",
    categories
)

# Search lokasi gempa
search_place = st.sidebar.text_input(
    "Search Location",
    placeholder="Contoh: Alaska, Japan, Indonesia"
)

# Filter data
filtered = df.copy()

if selected_category != "All":
    filtered = filtered[
        filtered["magnitude_category"].astype(str) == selected_category
    ].copy()

if search_place:
    filtered = filtered[
        filtered["place"].str.contains(
            search_place,
            case=False,
            na=False
        )
    ].copy()
