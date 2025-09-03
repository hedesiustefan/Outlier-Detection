import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import polars as pl
import seaborn as sns
from scipy.stats import binom, lognorm, norm, poisson

import streamlit as st
from emtp_anomaly_utils import db_client
from emtp_anomaly_utils.constants import ACTIONS_LIST

st.set_page_config(page_title="🔬 Deep Analysis", layout="wide")
st.title("🔬 Deep Analysis")

# ------------------ UI: Data Type Selection ------------------

with st.sidebar:
    st.sidebar.header("Data Filters")
    data_type_options = ["prod", "demo"]
    # Use session_state.data_type if present, else default to 0
    default_data_type = (
        data_type_options.index(st.session_state.data_type)
        if "data_type" in st.session_state
        and st.session_state.data_type in data_type_options
        else 0
    )
    st.session_state.data_type = st.selectbox(
        "💾 Select Data Type", data_type_options, index=default_data_type
    )

# ------------------ DATABASE CLIENT ------------------
if st.session_state.data_type == "prod":
    DB_PATH = "db/prod_data.db"
else:
    DB_PATH = "db/demo_data.db"

db_client = db_client.SqliteDbClient(DB_PATH)

# ------------------ SESSION STATE INITIALIZATION ------------------

# Initialize session state for selectbox defaults
if "application" not in st.session_state:
    st.session_state.application = ""
if "customer" not in st.session_state:
    st.session_state.customer = "All"
if "action" not in st.session_state:
    st.session_state.action = "All"
if "group" not in st.session_state:
    st.session_state.group = "All"
if "time_range" not in st.session_state:
    st.session_state.time_range = None
if "metric" not in st.session_state:
    st.session_state.metric = "CallCount"


# --- Utility functions ---
@st.cache_data
def get_available_metrics(df):
    return [
        col
        for col in ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
        if col in df.columns
    ]


# ------------------ UI ------------------

with st.sidebar:
    apps = db_client.get_applications()
    app = st.selectbox(
        "📦 Select Application",
        [""] + apps,
        index=(
            ([""] + apps).index(st.session_state.application)
            if st.session_state.application in ([""] + apps)
            else 0
        ),
    )

    if app:
        st.session_state.application = app

        # Use get_groups for the selected application
        groups = db_client.get_groups(app)
        group = st.selectbox(
            "🏷️ Select Group",
            ["All"] + [str(g) for g in groups],
            index=(
                (["All"] + [str(g) for g in groups]).index(st.session_state.group)
                if st.session_state.group in (["All"] + [str(g) for g in groups])
                else 0
            ),
        )
        st.session_state.group = group

        st.session_state.min_date_str, st.session_state.max_date_str = (
            db_client.get_min_max_date(app)
        )
        # Parse 'yyyy-mm-dd' to pandas Timestamp
        st.session_state.min_date = pd.to_datetime(
            st.session_state.min_date_str, format="%Y-%m-%d"
        )
        st.session_state.max_date = pd.to_datetime(
            st.session_state.max_date_str, format="%Y-%m-%d"
        )

        time_range = st.date_input(
            "📅 Select Date Range",
            value=(st.session_state.min_date, st.session_state.max_date),
            min_value=st.session_state.min_date,
            max_value=st.session_state.max_date,
            help="Select a date range to filter the data",
        )

        if len(time_range) == 2:
            start_date, end_date = time_range
            start_ms = int(pd.Timestamp(start_date).timestamp() * 1000)
            end_ms = int(pd.Timestamp(end_date).timestamp() * 1000)
            st.session_state.time_range = (start_ms, end_ms)
        else:
            st.session_state.time_range = None

        customers = db_client.get_customers(app)
        customer = st.selectbox(
            "👤 Select Customer",
            ["All"] + customers,
            index=(
                (["All"] + customers).index(st.session_state.customer)
                if st.session_state.customer in (["All"] + customers)
                else 0
            ),
        )
        st.session_state.customer = customer

        actions = ACTIONS_LIST
        action = st.selectbox(
            "⚙️ Select Action",
            ["All"] + actions,
            index=(
                (["All"] + actions).index(st.session_state.action)
                if st.session_state.action in (["All"] + actions)
                else 0
            ),
        )
        st.session_state.action = action

        # Load data to get available metrics for sidebar selection
        with st.spinner("Loading data..."):
            df = db_client.load_data(
                app=app,
                customer=customer if customer != "All" else None,
                action=action if action != "All" else None,
                group=group if group != "All" else None,
            )

            # Apply time range filter if specified
            if st.session_state.time_range is not None:
                start_ms, end_ms = st.session_state.time_range
                start_date_str = pd.to_datetime(start_ms, unit="ms").strftime(
                    "%Y-%m-%d"
                )
                end_date_str = pd.to_datetime(end_ms, unit="ms").strftime("%Y-%m-%d")

                # Filter by date range using Polars syntax
                df = df.filter(
                    (pl.col("Date") >= start_date_str) & (pl.col("Date") <= end_date_str)
                )

        if not df.is_empty():
            metrics = get_available_metrics(df)
            selected_metric = st.selectbox(
                "📐 Select Metric",
                metrics,
                index=(
                    metrics.index(st.session_state.metric)
                    if st.session_state.metric in metrics
                    else 0
                ),
            )
            st.session_state.metric = selected_metric

            # Analysis mode selection in sidebar
            mode = st.selectbox("🔬 Analysis Mode", ["Basic", "Advanced"], index=0)
            is_advanced = mode == "Advanced"

            if is_advanced:
                st.subheader("⚙️ Advanced Options")
                key_prefix = f"{selected_metric}_distribution"

                # Advanced options in sidebar
                remove_zeros = st.checkbox(
                    "🚫 Exclude zero values",
                    value=True,
                    key=f"{key_prefix}_remove_zeros",
                )

                use_kde = st.checkbox(
                    "📈 Use KDE", value=False, key=f"{key_prefix}_kde"
                )

                log_x = st.checkbox(
                    "🔍 Log scale X", value=False, key=f"{key_prefix}_log_x"
                )

                dist_choice = st.selectbox(
                    "📊 Distribution Type",
                    ["Normal", "Exponential", "Poisson", "Log-Normal", "Binomial"],
                    index=0,
                    key=f"{key_prefix}_dist",
                )

                use_sample = st.checkbox(
                    "⚡ Use sample", value=True, key=f"{key_prefix}_sample"
                )

                sample_size = st.number_input(
                    "🔢 Sample Size",
                    min_value=100,
                    max_value=len(df),
                    value=min(1000, len(df)),
                    step=100,
                    key=f"{key_prefix}_sample_size",
                )

                # Figure size options
                fig_width = st.number_input(
                    "📏 Figure Width",
                    min_value=4,
                    max_value=20,
                    value=8,
                    step=1,
                    key="fig_width",
                )

                fig_height = st.number_input(
                    "📐 Figure Height",
                    min_value=2,
                    max_value=10,
                    value=4,
                    step=1,
                    key="fig_height",
                )
            else:
                # Default values for basic mode
                remove_zeros = True
                use_kde = False
                log_x = False
                dist_choice = {
                    "CallCount": "Poisson",
                    "ObjectCount": "Poisson",
                    "ExecutionTime": "Log-Normal",
                    "ObjectSize": "Log-Normal",
                }.get(selected_metric, "Normal")
                use_sample = True
                sample_size = min(1000, len(df))
                fig_width = 8
                fig_height = 4

# ------------------ MAIN CONTENT AREA ------------------

if app:
    if not df.is_empty():
        # Convert to pandas for statistical analysis
        df_pandas = df.to_pandas()
        
        # Convert metric to numeric
        df_pandas[selected_metric] = pd.to_numeric(df_pandas[selected_metric], errors="coerce")
        df_pandas = df_pandas.dropna(subset=[selected_metric])
        data = df_pandas[selected_metric]

        if len(data) > 0:
            # Process data
            if remove_zeros:
                data = data[data > 0]

            if use_sample and len(data) > sample_size:
                data = data.sample(sample_size, random_state=42)

            if len(data) > 0:
                mu, sigma = data.mean(), data.std()

                # Clip outliers for visualization
                clip_data = data.copy()
                q_low, q_high = clip_data.quantile([0.01, 0.99])
                clip_data = clip_data[(clip_data >= q_low) & (clip_data <= q_high)]

                # Create the plot
                fig, ax = plt.subplots(figsize=(fig_width, fig_height))

                if use_kde:
                    sns.kdeplot(clip_data, ax=ax, fill=True, label="KDE")
                else:
                    sns.histplot(
                        clip_data,
                        ax=ax,
                        bins=30,
                        stat="density",
                        color="skyblue",
                        label="Histogram",
                    )

                if log_x and clip_data.min() > 0:
                    ax.set_xscale("log")

                # Fit distribution
                x = np.linspace(clip_data.min(), clip_data.max(), 200)

                try:
                    if dist_choice == "Normal":
                        y = norm.pdf(x, mu, sigma)
                        ax.plot(
                            x,
                            y,
                            color="red",
                            label=f"Normal (μ={mu:.2f}, σ={sigma:.2f})",
                        )
                    elif dist_choice == "Poisson":
                        lam = data.round().astype(int).mean()
                        x_p = np.arange(0, min(int(data.max()) + 1, 100))
                        y = poisson.pmf(x_p, lam)
                        ax.vlines(
                            x_p,
                            0,
                            y,
                            colors="green",
                            lw=2,
                            label=f"Poisson (λ={lam:.2f})",
                        )
                    elif dist_choice == "Log-Normal":
                        positive_data = clip_data[clip_data > 0]
                        if len(positive_data) > 0:
                            shape, loc, scale = lognorm.fit(positive_data, floc=0)
                            y = lognorm.pdf(x, shape, loc=loc, scale=scale)
                            ax.plot(
                                x,
                                y,
                                color="orange",
                                label=f"Log-Normal (σ={shape:.2f})",
                            )
                    elif dist_choice == "Binomial":
                        data_int = data.round().astype(int)
                        trials = min(int(data_int.max()), 100)
                        mean = data_int.mean()
                        p = min(mean / trials, 1.0) if trials > 0 else 0
                        x_b = np.arange(0, trials + 1)
                        y = binom.pmf(x_b, trials, p)
                        ax.vlines(
                            x_b,
                            0,
                            y,
                            colors="blue",
                            lw=2,
                            label=f"Binomial (n={trials}, p={p:.2f})",
                        )
                except Exception as e:
                    st.warning(f"Distribution fit failed: {e}")

                filters_info = f"Customer={customer}, Action={action}"
                ax.set_title(f"Distribution of {selected_metric} ({filters_info})")
                ax.set_xlabel(selected_metric)
                ax.set_ylabel("Density")
                ax.legend()

                st.pyplot(fig)

            else:
                st.warning("No data available after filtering.")
        else:
            st.warning("No valid numeric data available for the selected metric.")
    else:
        st.warning("No data available for selected filters.")
else:
    st.info("Please select an application to begin analysis.")
