import streamlit as st
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import norm, poisson, lognorm, binom
import plotly.express as px
import os
from src.ssh_utils import fetch_remote_db

st.set_page_config(page_title="🔬 Deep Analysis", layout="wide")
st.write(
    """
# 🔬 Deep Analysis
"""
)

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

# Select data type
data_type = st.sidebar.selectbox("💾 Select Data Type", ["prod", "demo"], index=0)
st.session_state.data_type = data_type
if data_type == "prod":
    if not os.path.exists(LOCAL_PROD_DB):
        status = st.empty()

        def status_callback(msg):
            status.info(msg)

        try:
            fetch_remote_db(
                REMOTE_PROD_DB,
                LOCAL_PROD_DB,
                SSH_HOST,
                SSH_USER,
                ssh_password=SSH_PASSWORD,
                status_callback=status_callback,
            )
            status.success(f"Downloaded {LOCAL_PROD_DB}")
        except Exception as e:
            status.error(f"Download failed: {e}")
    db_path = LOCAL_PROD_DB
    data_dir = "prod_data_stats"
else:
    if not os.path.exists(LOCAL_DEMO_DB):
        status = st.empty()

        def status_callback(msg):
            status.info(msg)

        try:
            fetch_remote_db(
                REMOTE_DEMO_DB,
                LOCAL_DEMO_DB,
                SSH_HOST,
                SSH_USER,
                ssh_password=SSH_PASSWORD,
                status_callback=status_callback,
            )
            status.success(f"Downloaded {LOCAL_DEMO_DB}")
        except Exception as e:
            status.error(f"Download failed: {e}")
    db_path = LOCAL_DEMO_DB
    data_dir = "demo_data_stats"

# Initialize session state for group if not exists
if "group" not in st.session_state:
    st.session_state.group = "All"


@st.cache_data
def get_application_names(db_path):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';",
        conn,
    )
    conn.close()
    return sorted(df["name"].tolist())


@st.cache_data
def get_time_range(app, db_path):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql(
        f"SELECT MIN(TimeRange) as min_time, MAX(TimeRange) as max_time FROM `{app}`",
        conn,
    )
    conn.close()
    min_time = int(df["min_time"].iloc[0].split("-")[0])
    max_time = int(df["max_time"].iloc[0].split("-")[1])
    return min_time, max_time


# Get all groups from all applications
conn = sqlite3.connect(db_path)
all_groups = set()
for app in get_application_names(db_path):
    df = pd.read_sql(f"SELECT DISTINCT `Group` FROM `{app}` ORDER BY `Group`", conn)
    all_groups.update(df["Group"].tolist())
conn.close()
groups = sorted(list(all_groups))

group = st.sidebar.selectbox(
    "🏷️ Select Group",
    ["All"] + [str(g) for g in groups],
    index=(
        (["All"] + [str(g) for g in groups]).index(st.session_state.group)
        if st.session_state.group in (["All"] + [str(g) for g in groups])
        else 0
    ),
)
st.session_state.group = group


@st.cache_data
def get_customers_for_application(application, db_path):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql(f"SELECT DISTINCT CustomerName FROM `{application}`", conn)
    conn.close()
    return sorted(df["CustomerName"].tolist())


@st.cache_data
def get_activities(application, db_path, customer=None):
    conn = sqlite3.connect(db_path)
    if customer and customer != "All":
        query = f"SELECT DISTINCT Action FROM `{application}` WHERE CustomerName = ?"
        df = pd.read_sql(query, conn, params=(customer,))
    else:
        df = pd.read_sql(f"SELECT DISTINCT Action FROM `{application}`", conn)
    conn.close()
    return sorted(df["Action"].tolist())


@st.cache_data
def get_groups(application, db_path):
    conn = sqlite3.connect(db_path)
    df = pd.read_sql(
        f"SELECT DISTINCT `Group` FROM `{application}` ORDER BY `Group`", conn
    )
    conn.close()
    return sorted(df["Group"].tolist())


@st.cache_data
def load_filtered_data(
    application, db_path, customer="All", activity="All", group="All", time_range=None
):
    conn = sqlite3.connect(db_path)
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
    return [
        col
        for col in ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
        if col in df.columns
    ]


def extract_start_time(time_range_str):
    try:
        start_ms = int(time_range_str.split("-")[0])
        return pd.to_datetime(start_ms, unit="ms")
    except:
        return pd.NaT


applications = get_application_names(db_path)
selected_app = st.sidebar.selectbox("📦 Select Application", [""] + applications)

if selected_app:
    # Add time range filter
    min_time, max_time = get_time_range(selected_app, db_path)
    min_date = pd.to_datetime(min_time, unit="ms")
    max_date = pd.to_datetime(max_time, unit="ms")

    time_range = st.sidebar.date_input(
        "📅 Select Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        help="Select a date range to filter the data",
    )

    time_range_filter = None
    if len(time_range) == 2:
        start_date, end_date = time_range
        start_ms = int(pd.Timestamp(start_date).timestamp() * 1000)
        end_ms = int(pd.Timestamp(end_date).timestamp() * 1000)
        time_range_filter = (start_ms, end_ms)

    customers = get_customers_for_application(selected_app, db_path)
    selected_customer = st.sidebar.selectbox("👤 Select Customer", ["All"] + customers)

    activities = get_activities(selected_app, db_path, selected_customer)
    selected_activity = st.sidebar.selectbox("⚙️ Select Action", ["All"] + activities)

    # Get available metrics and add metric selection
    with st.spinner("Loading data..."):
        df = load_filtered_data(
            selected_app,
            db_path,
            selected_customer,
            selected_activity,
            group,
            time_range_filter,
        )

    if not df.empty:
        metrics = get_available_metrics(df)
        if metrics:
            selected_metric = st.sidebar.selectbox("📐 Select Metric", metrics)

    scale_option = st.sidebar.radio("Y-axis Scale", ["linear", "log"], index=0)
    dist_choice = st.sidebar.selectbox(
        "📊 Distribution Type",
        ["Normal", "Exponential", "Poisson", "Log-Normal", "Binomial"],
    )
    apply_outlier_detection = st.sidebar.checkbox("Detect Outliers", value=False)
    confidence_percent = None
    z_score = None
    if apply_outlier_detection:
        confidence_percent = st.sidebar.slider("Confidence Interval (%)", 50, 99, 95)
        z_score = norm.ppf((1 + confidence_percent / 100) / 2)

    if not df.empty:
        st.subheader("Data Summary")
        st.write(f"✅ {len(df)} records loaded")

        if metrics:
            df[selected_metric] = pd.to_numeric(df[selected_metric], errors="coerce")
            df = df.dropna(subset=[selected_metric])
            metric_data = df[selected_metric]

            if len(metric_data) > 0:
                mu, sigma = metric_data.mean(), metric_data.std()
                outliers = pd.Series(
                    [False] * len(metric_data), index=metric_data.index
                )

                if apply_outlier_detection:
                    lower_bound = mu - z_score * sigma
                    upper_bound = mu + z_score * sigma
                    outliers = (metric_data < lower_bound) | (metric_data > upper_bound)
                    st.info(
                        f"Outliers = values outside {mu:.2f} ± {z_score:.2f} × {sigma:.2f} ({confidence_percent}% CI)"
                    )
                    st.write(f"📌 Outliers detected: {outliers.sum()}")

                df["Date"] = df["TimeRange"].apply(extract_start_time)
                time_df = df.dropna(subset=["Date", selected_metric])
                time_df = time_df.sort_values(by="Date")

                col1, col2 = st.columns(2)

                with col1:
                    st.subheader("Distribution")
                    fig, ax = plt.subplots(figsize=(6, 4))
                    sns.histplot(
                        metric_data,
                        kde=False,
                        ax=ax,
                        bins=20,
                        color="skyblue",
                        stat="density",
                        label="Histogram",
                    )
                    ax.set_yscale(scale_option)

                    if dist_choice == "Normal":
                        x = np.linspace(metric_data.min(), metric_data.max(), 200)
                        y = norm.pdf(x, mu, sigma)
                        ax.plot(
                            x,
                            y,
                            color="red",
                            linewidth=2,
                            label=f"Normal (μ={mu:.2f}, σ={sigma:.2f})",
                        )

                    elif dist_choice == "Exponential":
                        x = np.linspace(metric_data.min(), metric_data.max(), 200)
                        loc = metric_data.min()
                        scale = max(mu - loc, 1e-6)
                        y = (1 / scale) * np.exp(-(x - loc) / scale)
                        y[x < loc] = 0
                        ax.plot(
                            x,
                            y,
                            color="green",
                            linewidth=2,
                            label=f"Exponential (λ={1/scale:.2f})",
                        )

                    elif dist_choice == "Poisson":
                        metric_data_int = (
                            metric_data[metric_data >= 0].round().astype(int)
                        )
                        lambda_poisson = metric_data_int.mean()
                        x = np.arange(0, int(metric_data_int.max()) + 1)
                        y = poisson.pmf(x, mu=lambda_poisson)
                        ax.vlines(
                            x,
                            0,
                            y,
                            colors="purple",
                            lw=2,
                            label=f"Poisson (λ={lambda_poisson:.2f})",
                        )

                    elif dist_choice == "Log-Normal":
                        positive_data = metric_data[metric_data > 0]
                        if len(positive_data) > 0:
                            shape, loc, scale = lognorm.fit(positive_data, floc=0)
                            x = np.linspace(
                                positive_data.min(), positive_data.max(), 200
                            )
                            y = lognorm.pdf(x, shape, loc=loc, scale=scale)
                            ax.plot(
                                x,
                                y,
                                color="orange",
                                linewidth=2,
                                label=f"Log-Normal (σ={shape:.2f})",
                            )
                        else:
                            st.warning(
                                "Log-Normal distribution requires strictly positive values."
                            )

                    elif dist_choice == "Binomial":
                        metric_data_int = (
                            metric_data[metric_data >= 0].round().astype(int)
                        )
                        n_trials = int(metric_data_int.max())
                        mean = metric_data_int.mean()
                        p = min(mean / n_trials, 1.0) if n_trials > 0 else 0
                        x = np.arange(0, n_trials + 1)
                        y = binom.pmf(x, n_trials, p)
                        ax.vlines(
                            x,
                            0,
                            y,
                            colors="blue",
                            lw=2,
                            label=f"Binomial (n={n_trials}, p={p:.2f})",
                        )

                    if apply_outlier_detection and dist_choice == "Normal":
                        ax.axvline(
                            lower_bound,
                            color="red",
                            linestyle="--",
                            label="Lower Bound",
                        )
                        ax.axvline(
                            upper_bound,
                            color="red",
                            linestyle="--",
                            label="Upper Bound",
                        )

                    ax.set_title(f"Distribution of {selected_metric}")
                    ax.set_xlabel(selected_metric)
                    ax.set_ylabel(f"Density ({scale_option} scale)")
                    ax.legend()
                    st.pyplot(fig)

                with col2:
                    st.subheader("Metric Over Time")
                    if apply_outlier_detection:
                        time_df["Outlier"] = (
                            time_df[selected_metric] < lower_bound
                        ) | (time_df[selected_metric] > upper_bound)
                        fig_outlier = px.scatter(
                            time_df,
                            x="Date",
                            y=selected_metric,
                            color="Outlier",
                            symbol="Outlier",
                            color_discrete_map={True: "red", False: "blue"},
                            symbol_map={True: "x", False: "circle"},
                            hover_data=["CustomerName", "Action"],
                            title=f"{selected_metric} Over Time (Outliers Highlighted)",
                            labels={
                                "Outlier": "Is Outlier",
                                selected_metric: selected_metric,
                                "Date": "Date",
                            },
                        )
                        fig_outlier.update_layout(
                            legend_title_text="Legend",
                            legend=dict(
                                itemsizing="constant",
                                orientation="v",
                                x=1.02,
                                xanchor="left",
                            ),
                        )
                        st.plotly_chart(fig_outlier, use_container_width=True)
                    else:
                        fig2, ax2 = plt.subplots(figsize=(6, 4))
                        sns.lineplot(
                            data=time_df,
                            x="Date",
                            y=selected_metric,
                            ax=ax2,
                            ci=95,
                            label="Metric Value",
                        )
                        ax2.set_title(f"{selected_metric} Over Time")
                        ax2.set_xlabel("Date")
                        ax2.set_ylabel(selected_metric)
                        ax2.legend()
                        st.pyplot(fig2)

                if st.checkbox("Show raw data"):
                    st.dataframe(df)
            else:
                st.warning(f"No valid data found for metric '{selected_metric}'")
        else:
            st.warning("No numerical metrics found in the data.")
    else:
        st.warning("No data found for the selected filters.")
