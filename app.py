import os
import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st
from etl_pipeline import DB_NAME, run_etl

st.set_page_config(page_title="Weather BI Dashboard", page_icon="📊", layout="wide")
st.title("📊 Automated ETL Pipeline & Regional Weather BI Dashboard")

# Initialize database only if it doesn't exist yet
if not os.path.exists(DB_NAME):
    with st.spinner("Running initial ETL pipeline..."):
        run_etl()

if st.button("🔄 Run ETL Pipeline Now"):
    with st.spinner("Extracting, transforming, and loading latest data..."):
        run_etl()
    st.success("Star-schema warehouse updated!")

# Query Star Schema (JOIN Fact and Dimension tables)
conn = sqlite3.connect(DB_NAME, timeout=20)
query = """
    SELECT 
        c.city_name,
        f.date,
        f.temp_max,
        f.temp_min,
        f.temp_range,
        f.rolling_3d_max,
        f.precipitation
    FROM fact_daily_weather f
    JOIN dim_cities c ON f.city_id = c.city_id
    ORDER BY f.date ASC
"""
df = pd.read_sql_query(query, conn)
conn.close()

# Sidebar City Filter
cities = st.sidebar.multiselect(
    "Filter Cities",
    options=df["city_name"].unique(),
    default=df["city_name"].unique(),
)
filtered_df = df[df["city_name"].isin(cities)]

# Top KPI Cards
col1, col2, col3, col4 = st.columns(4)
col1.metric("Peak High Temp", f"{filtered_df['temp_max'].max():.1f} °F")
col2.metric("Lowest Temp", f"{filtered_df['temp_min'].min():.1f} °F")
col3.metric("Avg Daily Swing", f"{filtered_df['temp_range'].mean():.1f} °F")
col4.metric("Total Precip", f"{filtered_df['precipitation'].sum():.2f} in")

# Interactive Plotly Charts
st.subheader("Daily Max Temperature & 3-Day Rolling Average")
fig_temp = px.line(
    filtered_df,
    x="date",
    y="temp_max",
    color="city_name",
    markers=True,
    labels={"date": "Date", "temp_max": "Max Temp (°F)", "city_name": "City"},
)
st.plotly_chart(fig_temp, use_container_width=True)

st.subheader("Precipitation Comparison by City")
fig_precip = px.bar(
    filtered_df,
    x="date",
    y="precipitation",
    color="city_name",
    barmode="group",
    labels={"date": "Date", "precipitation": "Precipitation (in)", "city_name": "City"},
)
st.plotly_chart(fig_precip, use_container_width=True)

with st.expander("View Star-Schema Warehouse Records"):
    st.dataframe(filtered_df, use_container_width=True)
