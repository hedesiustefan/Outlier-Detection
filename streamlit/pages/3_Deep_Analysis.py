import streamlit as st
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import norm, poisson, lognorm, binom
import plotly.express as px
import os

st.set_page_config(page_title="🔬 Deep Analysis", layout="wide")
st.write("""
# 🔬 Deep Analysis
""")

# Set project root and local DB paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_PROD_DB = os.path.join(PROJECT_ROOT, os.getenv("LOCAL_PROD_DB", "db/prod.db"))
LOCAL_DEMO_DB = os.path.join(PROJECT_ROOT, os.getenv("LOCAL_DEMO_DB", "db/demo.db"))
REMOTE_PROD_DB = os.getenv("REMOTE_PROD_DB")
REMOTE_DEMO_DB = os.getenv("REMOTE_DEMO_DB")
SSH_HOST = os.getenv("SSH_HOST")
SSH_USER = os.getenv("SSH_USER")
SSH_PASSWORD = os.getenv("SSH_PASSWORD")

# ------------------ SIDEBAR FILTERS ------------------
st.sidebar.header("Data Filters")

st.session_state.data_type = st.sidebar.selectbox(
    "💾 Select Data Type", ["prod", "demo"], index=0
)
if st.session_state.data_type == "prod":
    DB_PATH = "db/prod_data.db"
    data_dir = "data/prod_data_stats"
else:
    DB_PATH = "db/demo_data.db"
    data_dir = "data/demo_data_stats"

# Initialize session state for group if not exists
if "group" not in st.session_state:
    st.session_state.group = "All"

@st.cache_data
def get_application_names(DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';", conn)
    conn.close()
    return sorted(df["name"].tolist())

@st.cache_data
def get_time_range(app, DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(f"SELECT MIN(TimeRange) as min_time, MAX(TimeRange) as max_time FROM `{app}`", conn)
    conn.close()
    min_time = int(df["min_time"].iloc[0].split("-")[0])
    max_time = int(df["max_time"].iloc[0].split("-")[1])
    return min_time, max_time

@st.cache_data
def get_customers_for_application(application, DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(f"SELECT DISTINCT CustomerName FROM `{application}`", conn)
    conn.close()
    return sorted(df["CustomerName"].tolist())

@st.cache_data
def get_activities(application, DB_PATH, customer=None):
    conn = sqlite3.connect(DB_PATH)
    if customer and customer != "All":
        query = f"SELECT DISTINCT Action FROM `{application}` WHERE CustomerName = ?"
        df = pd.read_sql(query, conn, params=(customer,))
    else:
        df = pd.read_sql(f"SELECT DISTINCT Action FROM `{application}`", conn)
    conn.close()
    return sorted(df["Action"].tolist())

@st.cache_data
def load_filtered_data(application, DB_PATH, customer="All", activity="All", group="All", time_range=None):
    conn = sqlite3.connect(DB_PATH)
    query = f"SELECT * FROM `{application}` WHERE 1=1"
    params = []
    if customer != "All":
        query += " AND CustomerName = ?"
        params.append(customer)
    if activity != "All":
        query += " AND Action = ?"
        params.append(activity)
    if group != "All":
        query += " AND `Group` = ?"
        params.append(group)
    if time_range:
        start_time, end_time = time_range
        query += " AND CAST(SUBSTR(TimeRange, 1, INSTR(TimeRange, '-')-1) AS INTEGER) >= ? AND CAST(SUBSTR(TimeRange, INSTR(TimeRange, '-')+1) AS INTEGER) <= ?"
        params.extend([start_time, end_time])
    df = pd.read_sql(query, conn, params=params)
    conn.close()
    return df

@st.cache_data
def get_available_metrics(df):
    return [col for col in ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"] if col in df.columns]

# (Existing unchanged code above remains intact)

# Load data and check before proceeding
applications = get_application_names(DB_PATH)
selected_app = st.sidebar.selectbox("📦 Select Application", [""] + applications)

if selected_app:
    min_time, max_time = get_time_range(selected_app, DB_PATH)
    min_date = pd.to_datetime(min_time, unit="ms")
    max_date = pd.to_datetime(max_time, unit="ms")
    time_range = st.sidebar.date_input("📅 Select Date Range", value=(min_date, max_date), min_value=min_date, max_value=max_date, help="Select a date range to filter the data")
    time_range_filter = None
    if len(time_range) == 2:
        start_date, end_date = time_range
        start_ms = int(pd.Timestamp(start_date).timestamp() * 1000)
        end_ms = int(pd.Timestamp(end_date).timestamp() * 1000)
        time_range_filter = (start_ms, end_ms)

    customers = get_customers_for_application(selected_app, DB_PATH)
    selected_customer = st.sidebar.selectbox("👤 Select Customer", ["All"] + customers)

    activities = get_activities(selected_app, DB_PATH, selected_customer)
    selected_activity = st.sidebar.selectbox("⚙️ Select Action", ["All"] + activities)

    group = st.session_state.group
    df = load_filtered_data(selected_app, DB_PATH, selected_customer, selected_activity, group, time_range_filter)

    if not df.empty:
        metrics = get_available_metrics(df)
        if metrics:
            selected_metric = st.sidebar.selectbox("📐 Select Metric", metrics)

            df[selected_metric] = pd.to_numeric(df[selected_metric], errors="coerce")
            df = df.dropna(subset=[selected_metric])
            metric_data = df[selected_metric]

            # Optional: Use sample for faster plotting
            #use_sample = st.sidebar.checkbox("⚡ Use sample for faster plotting", value=True, key="use_sample_checkbox")
           # if use_sample and len(metric_data) > 1000:
               # metric_data = metric_data.sample(1000, random_state=42)


            if len(metric_data) > 0:
                    # ============================
                    # Basic vs. Advanced UI Toggle
                    # ============================
                    mode = st.sidebar.selectbox("Distribution Settings Mode", ["Basic", "Advanced"], index=0, key="distribution_mode")
                    advanced_mode = mode == "Advanced"

                    # Use metric name as key prefix to avoid duplicate keys
                    key_prefix = f"{selected_metric}_distribution"

                    # === Default settings for basic mode ===
                    use_sample = True
                    remove_zeros = True
                    use_kde = False
                    log_x = False
                    dist_choice = {
                        "CallCount": "Poisson",
                        "ObjectCount": "Poisson",
                        "ExecutionTime": "Log-Normal",
                        "ObjectSize": "Log-Normal"
                    }.get(selected_metric, "Normal")

                    # === Advanced mode: show all toggles (reordered) ===
                    if advanced_mode:
                        remove_zeros = st.sidebar.checkbox("🚫 Exclude zero values from plot", value=True, key=f"{key_prefix}_exclude_zeros")
                        use_kde = st.sidebar.checkbox("📈 Use KDE (smooth curve)", value=True, key=f"{key_prefix}_use_kde")
                        log_x = st.sidebar.checkbox("🔍 Log X-axis", value=True, key=f"{key_prefix}_log_x")
                        dist_choice = st.sidebar.selectbox(
                            "📊 Distribution Type",
                            ["Normal", "Exponential", "Poisson", "Log-Normal", "Binomial"],
                            index=["Normal", "Exponential", "Poisson", "Log-Normal", "Binomial"].index(dist_choice),
                            key=f"{key_prefix}_dist_choice"
                        )
                        use_sample = st.sidebar.checkbox("⚡ Use sample for faster plotting", value=True, key=f"{key_prefix}_use_sample")


                    # === Prepare data ===
                    plot_data = metric_data.copy()
                    if remove_zeros:
                        plot_data = plot_data[plot_data > 0]

                    if use_sample and len(plot_data) > 1000:
                        plot_data = plot_data.sample(1000, random_state=42)

                    mu, sigma = plot_data.mean(), plot_data.std()

                    # === Clip for plotting ===
                    clip_data = plot_data.copy()
                    q_low, q_high = clip_data.quantile([0.01, 0.99])
                    clip_data = clip_data[(clip_data >= q_low) & (clip_data <= q_high)]

                    # === Plotting ===
                    st.subheader("Distribution")
                    fig, ax = plt.subplots(figsize=(8, 4))

                    if use_kde:
                        sns.kdeplot(clip_data, ax=ax, fill=True, color="skyblue", label="KDE")
                    else:
                        sns.histplot(clip_data, kde=False, ax=ax, bins=30, color="skyblue", stat="density", label="Histogram")

                    if log_x:
                        ax.set_xscale("log")

                    x = np.linspace(clip_data.min(), clip_data.max(), 200)

                    # === Distribution Overlays ===
                    if dist_choice == "Normal":
                        y = norm.pdf(x, mu, sigma)
                        ax.plot(x, y, color="red", linewidth=2, label=f"Normal (μ={mu:.2f}, σ={sigma:.2f})")

                    elif dist_choice == "Exponential":
                        loc = clip_data.min()
                        scale = max(mu - loc, 1e-6)
                        y = (1 / scale) * np.exp(-(x - loc) / scale)
                        y[x < loc] = 0
                        ax.plot(x, y, color="green", linewidth=2, label=f"Exponential (λ={1/scale:.2f})")

                    elif dist_choice == "Poisson":
                        plot_data_int = plot_data.round().astype(int)
                        lambda_poisson = plot_data_int.mean()
                        x = np.arange(0, min(int(plot_data_int.max()), 500) + 1)
                        y = poisson.pmf(x, mu=lambda_poisson)
                        ax.vlines(x, 0, y, colors="purple", lw=2, label=f"Poisson (λ={lambda_poisson:.2f})")

                    elif dist_choice == "Log-Normal":
                        positive_data = clip_data[clip_data > 0]
                        if len(positive_data) > 0:
                            shape, loc, scale = lognorm.fit(positive_data, floc=0)
                            x = np.linspace(positive_data.min(), positive_data.max(), 200)
                            y = lognorm.pdf(x, shape, loc=loc, scale=scale)
                            ax.plot(x, y, color="orange", linewidth=2, label=f"Log-Normal (σ={shape:.2f})")
                        else:
                            st.warning("Log-Normal requires strictly positive values.")

                    elif dist_choice == "Binomial":
                        plot_data_int = plot_data.round().astype(int)
                        n_trials = int(plot_data_int.max())
                        mean = plot_data_int.mean()
                        p = min(mean / n_trials, 1.0) if n_trials > 0 else 0
                        x = np.arange(0, n_trials + 1)
                        y = binom.pmf(x, n_trials, p)
                        ax.vlines(x, 0, y, colors="blue", lw=2, label=f"Binomial (n={n_trials}, p={p:.2f})")

                    # Final styling
                    ax.set_title(f"Distribution of {selected_metric}")
                    ax.set_xlabel(selected_metric)
                    ax.set_ylabel("Density")
                    ax.legend()
                    st.pyplot(fig)
