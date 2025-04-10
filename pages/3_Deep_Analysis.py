import streamlit as st
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import norm
import plotly.express as px

st.write("""
# EMTP Osapiens Outlier Detection  
Visualize and analyze customer activity metrics and detect outliers.
""")

# Path to your SQLite database
db_path = "./db/app_data.db"

@st.cache_data
def get_application_names():
    conn = sqlite3.connect(db_path)
    df = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';", conn)
    conn.close()
    return sorted(df["name"].tolist())

@st.cache_data
def get_customers(application):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql(f"SELECT DISTINCT CustomerName FROM `{application}`", conn)
    conn.close()
    return sorted(df["CustomerName"].dropna().tolist())

@st.cache_data
def get_activities(application, customer=None):
    conn = sqlite3.connect(db_path)
    if customer and customer != "All":
        df = pd.read_sql(f"SELECT DISTINCT Action FROM `{application}` WHERE CustomerName = ?", conn, params=(customer,))
    else:
        df = pd.read_sql(f"SELECT DISTINCT Action FROM `{application}`", conn)
    conn.close()
    return sorted(df["Action"].dropna().tolist())

@st.cache_data
def load_filtered_data(application, customer="All", activity="All"):
    conn = sqlite3.connect(db_path)
    query = f"SELECT * FROM `{application}` WHERE 1=1"
    params = []
    if customer != "All":
        query += " AND CustomerName = ?"
        params.append(customer)
    if activity != "All":
        query += " AND Action = ?"
        params.append(activity)
    df = pd.read_sql(query, conn, params=params)
    conn.close()
    return df

@st.cache_data
def get_available_metrics(df):
    return [col for col in ['CallCount', 'ExecutionTime', 'ObjectCount', 'ObjectSize'] if col in df.columns]

def extract_start_time(time_range_str):
    try:
        start_ms = int(time_range_str.split("-")[0])
        return pd.to_datetime(start_ms, unit='ms')
    except:
        return pd.NaT

# --- SIDEBAR ---
st.sidebar.header("Data Filters")
apps = get_application_names()
selected_app = st.sidebar.selectbox("Select Application", [""] + apps)

if selected_app:
    customers = get_customers(selected_app)
    selected_customer = st.sidebar.selectbox("Select Customer", ["All"] + customers)

    activities = get_activities(selected_app, selected_customer)
    selected_activity = st.sidebar.selectbox("Select Activity", ["All"] + activities)

    scale_option = st.sidebar.radio("Y-axis Scale", ["linear", "log"])
    detect_outliers = st.sidebar.checkbox("Detect Outliers", value=False)

    if detect_outliers:
        conf_percent = st.sidebar.slider("Confidence Interval (%)", 50, 99, 95)
        z_score = norm.ppf((1 + conf_percent / 100) / 2)

    # Load full data based on filter
    with st.spinner("Loading data..."):
        df = load_filtered_data(selected_app, selected_customer, selected_activity)

    if not df.empty:
        st.subheader("Data Summary")
        st.write(f"✅ {len(df)} records loaded")

        metrics = get_available_metrics(df)
        selected_metric = st.selectbox("Select a Metric", metrics)

        df[selected_metric] = pd.to_numeric(df[selected_metric], errors="coerce")
        df = df.dropna(subset=[selected_metric])

        mu, sigma = df[selected_metric].mean(), df[selected_metric].std()

        if detect_outliers:
            lower = mu - z_score * sigma
            upper = mu + z_score * sigma
            df["Outlier"] = (df[selected_metric] < lower) | (df[selected_metric] > upper)
            st.info(f"Outliers = outside {mu:.2f} ± {z_score:.2f} × {sigma:.2f}")

        # --- HISTOGRAM ---
        fig, ax = plt.subplots(figsize=(10, 6))
        sns.histplot(df[selected_metric], kde=True, ax=ax)
        ax.set_yscale(scale_option)

        x = np.linspace(df[selected_metric].min(), df[selected_metric].max(), 100)
        y = (1 / (np.sqrt(2 * np.pi) * sigma)) * np.exp(-0.5 * ((x - mu) / sigma) ** 2)
        y_scaled = y * len(df[selected_metric]) * (df[selected_metric].max() - df[selected_metric].min()) / 10
        ax.plot(x, y_scaled, 'r--', linewidth=2, label="Normal Dist.")

        if detect_outliers:
            ax.axvline(lower, color='red', linestyle='--', label='Lower Bound')
            ax.axvline(upper, color='red', linestyle='--', label='Upper Bound')

        ax.set_title(f"Distribution of {selected_metric}")
        ax.set_xlabel(selected_metric)
        ax.set_ylabel(f"Frequency ({scale_option} scale)")
        ax.legend()
        st.pyplot(fig)

        # --- TIME SERIES ---
        st.subheader("Metric Over Time")
        df["Date"] = df["TimeRange"].apply(extract_start_time)
        time_df = df.dropna(subset=["Date", selected_metric])

        if detect_outliers:
            fig_outlier = px.scatter(
                time_df,
                x="Date",
                y=selected_metric,
                color="Outlier",
                symbol="Outlier",
                hover_data=["CustomerName", "Action"],
                title=f"{selected_metric} Over Time (Outliers Highlighted)"
            )
            st.plotly_chart(fig_outlier, use_container_width=True)
        else:
            fig2, ax2 = plt.subplots(figsize=(10, 5))
            sns.lineplot(data=time_df, x="Date", y=selected_metric, ax=ax2, ci=95)
            ax2.set_title(f"{selected_metric} Over Time")
            ax2.set_xlabel("Date")
            ax2.set_ylabel(selected_metric)
            st.pyplot(fig2)

        if st.checkbox("Show raw data"):
            st.dataframe(df)
    else:
        st.warning("No data found for selected filters.")