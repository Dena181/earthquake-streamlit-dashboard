
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
import os

# Konfigurasi halaman
st.set_page_config(
    page_title="Earthquake Monitoring",
    page_icon="🌍",
    layout="wide"
)

# Koneksi Supabase
try:
    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=os.environ["SUPABASE_USER"],
        password=os.environ["SUPABASE_PASSWORD"],
        host=os.environ["SUPABASE_HOST"],
        port=int(os.environ["SUPABASE_PORT"]),
        database=os.environ["SUPABASE_DB"]
    )

    engine = create_engine(connection_url)

    # Mengambil data gempa
    df = pd.read_sql(
        text("SELECT * FROM public.earthquakes_clean"),
        engine
    )

    df_summary = pd.read_sql(
        text("SELECT * FROM public.earthquakes_summary"),
        engine
    )

except Exception as e:
    st.error(f"Gagal mengambil data dari Supabase: {e}")
    st.stop()

# Mengolah data
df["magnitude"] = pd.to_numeric(
    df["magnitude"], errors="coerce"
)

df["depth_km"] = pd.to_numeric(
    df["depth_km"], errors="coerce"
)

df["place"] = df["place"].fillna("Unknown")

# Filter dashboard
st.sidebar.header("Filter Data")

categories = ["All"] + sorted(
    df["magnitude_category"]
    .dropna()
    .astype(str)
    .unique()
    .tolist()
)

selected_category = st.sidebar.selectbox(
    "Magnitude Category",
    categories
)

# Search lokasi
search_place = st.sidebar.text_input(
    "Search Location",
    placeholder="Contoh: Alaska, Japan, Indonesia"
)

# Filter data
filtered = df.copy()

if selected_category != "All":
    filtered = filtered[
        filtered["magnitude_category"].astype(str)
        == selected_category
    ]

if search_place:
    filtered = filtered[
        filtered["place"].str.contains(
            search_place,
            case=False,
            na=False
        )
    ]

# Judul dashboard
st.title("🌍 Global Earthquake Monitoring Dashboard")
st.caption(
    "Pemantauan data gempa bumi menggunakan USGS API dan Supabase"
)

# Statistik
st.header("Earthquake Statistics")

col1, col2, col3, col4 = st.columns(4)

total = len(filtered)

average = (
    filtered["magnitude"].mean()
    if total > 0 else 0
)

maximum = (
    filtered["magnitude"].max()
    if total > 0 else 0
)

tsunami = (
    filtered["tsunami"].fillna(0).astype(int).sum()
    if total > 0 else 0
)

col1.metric("Total Events", total)
col2.metric("Average Magnitude", f"{average:.2f}")
col3.metric("Maximum Magnitude", f"{maximum:.2f}")
col4.metric("Tsunami Alerts", tsunami)

st.divider()

# Distribusi magnitudo
st.header("Magnitude Distribution")

if not filtered.empty:
    fig1 = px.histogram(
        filtered,
        x="magnitude",
        color="magnitude_category",
        title="Earthquake by Magnitude",
        nbins=20
    )
    st.plotly_chart(fig1, use_container_width=True)

    # Distribusi kedalaman
    st.header("Depth Distribution")

    fig2 = px.histogram(
        filtered,
        x="depth_km",
        title="Earthquake by Depth",
        nbins=20
    )
    st.plotly_chart(fig2, use_container_width=True)

    # Peta lokasi gempa
    st.header("Earthquake Location Map")

    map_data = filtered.dropna(
        subset=["latitude", "longitude"]
    ).copy()

    if not map_data.empty:
        fig3 = px.scatter_geo(
            map_data,
            lat="latitude",
            lon="longitude",
            color="magnitude_category",
            size="magnitude",
            hover_name="place",
            hover_data=["magnitude", "depth_km"],
            title="Global Earthquake Locations"
        )

        st.plotly_chart(
            fig3,
            use_container_width=True
        )

    # Tabel data
    st.header("Earthquake Data")

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

else:
    st.warning("Tidak ada data gempa yang sesuai dengan filter.")

# Ringkasan kategori
st.header("Earthquake Summary")

if not df_summary.empty:
    st.dataframe(
        df_summary,
        use_container_width=True,
        hide_index=True
    )

st.caption("Data bersumber dari USGS Earthquake API.")
