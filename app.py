
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# Konfigurasi halaman
st.set_page_config(
    page_title="Earthquake Monitoring",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 Global Earthquake Monitoring Dashboard")
st.caption("Pemantauan data gempa bumi menggunakan USGS API dan Supabase")

# Koneksi ke Supabase
@st.cache_resource
def get_engine():
    url = URL.create(
        drivername="postgresql+psycopg2",
        username=st.secrets["SUPABASE_USER"],
        password=st.secrets["SUPABASE_PASSWORD"],
        host=st.secrets["SUPABASE_HOST"],
        port=int(st.secrets["SUPABASE_PORT"]),
        database=st.secrets["SUPABASE_DB"],
        query={"sslmode": "require"}
    )
    return create_engine(url)

# Mengambil data dari database
@st.cache_data(ttl=60)
def load_data():
    engine = get_engine()

    with engine.connect() as conn:
        clean = pd.read_sql(
            text("""
                SELECT * FROM public.earthquakes_clean
                ORDER BY event_time DESC
            """),
            conn
        )

        summary = pd.read_sql(
            text("""
                SELECT * FROM public.earthquakes_summary
            """),
            conn
        )

    return clean, summary

try:
    df, summary = load_data()

    if df.empty:
        st.warning("Belum ada data gempa di database.")
        st.stop()

    # Mengubah waktu menjadi format datetime
    df["event_time"] = pd.to_datetime(
        df["event_time"], utc=True
    )

    # Kategori magnitudo
    df["magnitude_category"] = pd.cut(
        df["magnitude"],
        bins=[-float("inf"), 3, 4, 5, float("inf")],
        labels=["Minor", "Light", "Moderate", "Strong"],
        right=False
    )

    # Kategori kedalaman
    df["depth_category"] = pd.cut(
        df["depth_km"],
        bins=[-float("inf"), 70, 300, float("inf")],
        labels=["Shallow", "Intermediate", "Deep"],
        right=False
    )

    # Filter dashboard
    st.sidebar.header("Filter Data")

    categories = ["All"] + sorted(
        df["magnitude_category"].dropna().astype(str).unique().tolist()
    )

    selected_category = st.sidebar.selectbox(
        "Magnitude Category",
        categories
    )

    if selected_category != "All":
        filtered = df[
            df["magnitude_category"].astype(str) == selected_category
        ].copy()
    else:
        filtered = df.copy()

    # KPI
    st.subheader("Earthquake Statistics")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Events", f"{len(filtered):,}")

    avg_mag = filtered["magnitude"].mean()
    col2.metric(
        "Average Magnitude",
        f"{avg_mag:.2f}" if pd.notna(avg_mag) else "-"
    )

    max_mag = filtered["magnitude"].max()
    col3.metric(
        "Maximum Magnitude",
        f"{max_mag:.2f}" if pd.notna(max_mag) else "-"
    )

    tsunami_count = (
        filtered["tsunami"].fillna(0).astype(int) == 1
    ).sum()
    col4.metric("Tsunami Alerts", f"{tsunami_count:,}")

    st.divider()

    # Grafik magnitudo
    st.subheader("Magnitude Distribution")

    magnitude_chart = (
        filtered["magnitude_category"]
        .value_counts()
        .reindex(["Minor", "Light", "Moderate", "Strong"], fill_value=0)
        .rename_axis("Category")
        .reset_index(name="Total Events")
    )

    fig_mag = px.bar(
        magnitude_chart,
        x="Category",
        y="Total Events",
        color="Category",
        title="Earthquake by Magnitude Category"
    )

    st.plotly_chart(fig_mag, use_container_width=True)

    # Grafik kedalaman
    st.subheader("Depth Distribution")

    depth_chart = (
        filtered["depth_category"]
        .value_counts()
        .reindex(["Shallow", "Intermediate", "Deep"], fill_value=0)
        .rename_axis("Depth Category")
        .reset_index(name="Total Events")
    )

    fig_depth = px.bar(
        depth_chart,
        x="Depth Category",
        y="Total Events",
        color="Depth Category",
        title="Earthquake by Depth Category"
    )

    st.plotly_chart(fig_depth, use_container_width=True)

    # Peta gempa
    st.subheader("Earthquake Location Map")

    map_data = filtered.dropna(
        subset=["latitude", "longitude"]
    )

    if not map_data.empty:
        st.map(
            map_data.rename(
                columns={
                    "latitude": "lat",
                    "longitude": "lon"
                }
            ),
            latitude="lat",
            longitude="lon",
            size="magnitude"
        )
    else:
        st.info("Tidak ada koordinat yang tersedia.")

    # Statistik kedalaman
    st.subheader("Depth Statistics")

    depth_summary = (
        filtered.dropna(subset=["depth_category"])
        .groupby("depth_category", observed=False)
        .agg(
            total_events=("id", "count"),
            average_magnitude=("magnitude", "mean")
        )
        .reset_index()
    )

    depth_summary["average_magnitude"] = (
        depth_summary["average_magnitude"].round(2)
    )

    st.dataframe(
        depth_summary,
        use_container_width=True,
        hide_index=True
    )

    # Tabel data gempa
    st.subheader("Earthquake Data")

    st.dataframe(
        filtered.sort_values(
            "event_time", ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        f"Data ditampilkan: {len(filtered)} records | "
        "Source: USGS Earthquake API"
    )

except Exception as e:
    st.error(f"Gagal memuat dashboard: {e}")
    st.info(
        "Pastikan konfigurasi Secrets Supabase sudah benar."
    )
