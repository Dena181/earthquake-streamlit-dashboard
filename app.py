
import streamlit as st
import pandas as pd
import plotly.express as px

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# ==========================================
# 1. KONFIGURASI HALAMAN
# ==========================================

st.set_page_config(
    page_title="Global Earthquake Monitoring",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 Global Earthquake Monitoring Dashboard")
st.caption(
    "Pemantauan data gempa bumi menggunakan USGS API dan Supabase"
)


# ==========================================
# 2. KONEKSI DATABASE SUPABASE
# ==========================================

@st.cache_resource
def get_connection():

    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=st.secrets["SUPABASE_USER"],
        password=st.secrets["SUPABASE_PASSWORD"],
        host=st.secrets["SUPABASE_HOST"],
        port=int(st.secrets["SUPABASE_PORT"]),
        database=st.secrets["SUPABASE_DB"],
        query={"sslmode": "require"}
    )

    engine = create_engine(connection_url)

    return engine


# ==========================================
# 3. MENGAMBIL DATA DARI SUPABASE
# ==========================================

@st.cache_data(ttl=60)
def load_data():

    engine = get_connection()

    query = """
        SELECT
            id,
            magnitude,
            place,
            event_time,
            longitude,
            latitude,
            depth_km,
            magnitude_type,
            alert,
            tsunami,
            significance,
            event_type
        FROM public.earthquakes_clean
        ORDER BY event_time DESC
    """

    with engine.connect() as conn:
        df = pd.read_sql(text(query), conn)

    return df


try:
    df = load_data()

except Exception as e:
    st.error("Gagal menghubungkan ke database Supabase.")
    st.exception(e)
    st.stop()


# ==========================================
# 4. DATA PREPROCESSING
# ==========================================

df["magnitude"] = pd.to_numeric(
    df["magnitude"], errors="coerce"
)

df["depth_km"] = pd.to_numeric(
    df["depth_km"], errors="coerce"
)

df["longitude"] = pd.to_numeric(
    df["longitude"], errors="coerce"
)

df["latitude"] = pd.to_numeric(
    df["latitude"], errors="coerce"
)

df["place"] = df["place"].fillna("Unknown")


# Membuat kategori magnitudo

def categorize_magnitude(magnitude):

    if pd.isna(magnitude):
        return None

    elif magnitude < 3:
        return "Minor"

    elif magnitude < 4:
        return "Light"

    elif magnitude < 5:
        return "Moderate"

    else:
        return "Strong"


df["magnitude_category"] = df["magnitude"].apply(
    categorize_magnitude
)


# Mengubah waktu menjadi format datetime

df["event_time"] = pd.to_datetime(
    df["event_time"],
    errors="coerce",
    utc=True
)


# ==========================================
# 5. FILTER DAN SEARCH
# ==========================================

st.sidebar.header("Filter Data")

categories = ["All"] + sorted(
    df["magnitude_category"]
    .dropna()
    .unique()
    .tolist()
)

selected_category = st.sidebar.selectbox(
    "Magnitude Category",
    categories
)

search_place = st.sidebar.text_input(
    "Search Location",
    placeholder="Contoh: Alaska, Japan, Indonesia"
)

# Filter berdasarkan kategori

filtered = df.copy()

if selected_category != "All":

    filtered = filtered[
        filtered["magnitude_category"] == selected_category
    ].copy()


# Search berdasarkan lokasi

if search_place:

    filtered = filtered[
        filtered["place"].str.contains(
            search_place,
            case=False,
            na=False
        )
    ].copy()


st.sidebar.markdown("---")
st.sidebar.write(
    f"Total data ditemukan: {len(filtered)}"
)


# ==========================================
# 6. STATISTIK GEMPA
# ==========================================

st.header("Earthquake Statistics")

if len(filtered) > 0:

    total_events = len(filtered)

    average_magnitude = filtered["magnitude"].mean()

    maximum_magnitude = filtered["magnitude"].max()

    tsunami_alerts = (
        pd.to_numeric(
            filtered["tsunami"], errors="coerce"
        ).fillna(0).sum()
    )

else:

    total_events = 0
    average_magnitude = 0
    maximum_magnitude = 0
    tsunami_alerts = 0


col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Events",
    f"{total_events:,}"
)

col2.metric(
    "Average Magnitude",
    f"{average_magnitude:.2f}"
)

col3.metric(
    "Maximum Magnitude",
    f"{maximum_magnitude:.2f}"
)

col4.metric(
    "Tsunami Alerts",
    f"{int(tsunami_alerts)}"
)


st.divider()


# ==========================================
# 7. DISTRIBUSI MAGNITUDO
# ==========================================

st.header("Magnitude Distribution")

if not filtered.empty:

    category_count = (
        filtered["magnitude_category"]
        .value_counts()
        .reindex(
            ["Minor", "Light", "Moderate", "Strong"],
            fill_value=0
        )
        .reset_index()
    )

    category_count.columns = [
        "Magnitude Category",
        "Total Events"
    ]

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Earthquake by Magnitude Category")

        fig_category = px.bar(
            category_count,
            x="Magnitude Category",
            y="Total Events",
            color="Magnitude Category",
            text="Total Events",
            title="Earthquake Category Distribution"
        )

        st.plotly_chart(
            fig_category,
            use_container_width=True
        )

    with col2:

        st.subheader("Magnitude Distribution")

        fig_hist = px.histogram(
            filtered,
            x="magnitude",
            nbins=20,
            title="Earthquake Magnitude Frequency",
            labels={
                "magnitude": "Magnitude",
                "count": "Total Events"
            }
        )

        st.plotly_chart(
            fig_hist,
            use_container_width=True
        )

else:

    st.info("Tidak ada data untuk ditampilkan.")


st.divider()


# ==========================================
# 8. PETA PERSEBARAN GEMPA
# ==========================================

st.header("Earthquake Location Map")

map_data = filtered.dropna(
    subset=["latitude", "longitude"]
)

if not map_data.empty:

    fig_map = px.scatter_geo(
        map_data,
        lat="latitude",
        lon="longitude",
        color="magnitude_category",
        size="magnitude",
        hover_name="place",
        hover_data=[
            "magnitude",
            "depth_km",
            "event_time"
        ],
        projection="natural earth",
        title="Global Earthquake Distribution"
    )

    st.plotly_chart(
        fig_map,
        use_container_width=True
    )

else:

    st.info("Tidak ada koordinat gempa yang tersedia.")


st.divider()


# ==========================================
# 9. TABEL DATA GEMPA
# ==========================================

st.header("Earthquake Data")

if not filtered.empty:

    display_columns = [
        "id",
        "magnitude",
        "magnitude_category",
        "place",
        "event_time",
        "depth_km",
        "latitude",
        "longitude",
        "tsunami"
    ]

    st.dataframe(
        filtered[display_columns],
        use_container_width=True,
        hide_index=True
    )

    # Download data

    csv = filtered.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Data CSV",
        data=csv,
        file_name="earthquake_data.csv",
        mime="text/csv"
    )

else:

    st.warning("Data gempa tidak ditemukan.")


# ==========================================
# 10. FOOTER
# ==========================================

st.divider()

st.caption(
    "Global Earthquake Monitoring Dashboard | "
    "Data Source: USGS API | Database: Supabase"
)
