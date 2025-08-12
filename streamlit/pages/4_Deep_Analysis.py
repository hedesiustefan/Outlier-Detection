import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import norm, poisson, lognorm, binom
import os
import sys

# Add src to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src")))
from emtp_anomaly_utils.db_client import SqliteDbClient

st.set_page_config(page_title="🔬 Deep Analysis", layout="wide")
st.title("🔬 Deep Analysis")

# --- Setup ---
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = "db/prod_data.db" if st.sidebar.selectbox("💾 Select Data Type", ["prod", "demo"], index=0) == "prod" else "db/demo_data.db"
db_client = SqliteDbClient(DB_PATH)

if "group" not in st.session_state:
    st.session_state.group = "All"

# --- Utility functions ---
@st.cache_data
def get_available_metrics(df):
    return [col for col in ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"] if col in df.columns]

# --- Sidebar ---
applications = db_client.get_applications()
selected_app = st.sidebar.selectbox("📦 Select Application", [""] + applications)

if selected_app:
    min_time, max_time = db_client.get_time_range(selected_app)
    if min_time and max_time:
        min_date = pd.to_datetime(min_time, unit="ms")
        max_date = pd.to_datetime(max_time, unit="ms")
        date_range = st.sidebar.date_input("📅 Select Date Range", (min_date, max_date))
        if len(date_range) == 2:
            start_ms = int(pd.Timestamp(date_range[0]).timestamp() * 1000)
            end_ms = int(pd.Timestamp(date_range[1]).timestamp() * 1000)
            time_range = (start_ms, end_ms)
        else:
            time_range = None

        customers = db_client.get_customers(selected_app)
        selected_customer = st.sidebar.selectbox("👤 Select Customer", ["All"] + customers)

        actions = db_client.get_actions(selected_app, selected_customer)
        selected_action = st.sidebar.selectbox("⚙️ Select Action", ["All"] + actions)

        group = st.session_state.group
        df = db_client.get_filtered_data_with_time_range(
            selected_app, selected_customer, selected_action, group, time_range
        )

        if not df.empty:
            metrics = get_available_metrics(df)
            selected_metric = st.sidebar.selectbox("📐 Select Metric", metrics)

            df[selected_metric] = pd.to_numeric(df[selected_metric], errors="coerce")
            df = df.dropna(subset=[selected_metric])
            data = df[selected_metric]

            mode = st.sidebar.selectbox("Mode", ["Basic", "Advanced"], index=0)
            is_advanced = mode == "Advanced"

            key_prefix = f"{selected_metric}_distribution"

            remove_zeros = st.sidebar.checkbox("🚫 Exclude zero values", value=True, key=f"{key_prefix}_remove_zeros") if is_advanced else True
            use_kde = st.sidebar.checkbox("📈 Use KDE", value=True, key=f"{key_prefix}_kde") if is_advanced else False
            log_x = st.sidebar.checkbox("🔍 Log scale X", value=True, key=f"{key_prefix}_log_x") if is_advanced else False

            dist_choice = st.sidebar.selectbox(
                "📊 Distribution Type",
                ["Normal", "Exponential", "Poisson", "Log-Normal", "Binomial"],
                index=0,
                key=f"{key_prefix}_dist"
            ) if is_advanced else {"CallCount": "Poisson", "ObjectCount": "Poisson", "ExecutionTime": "Log-Normal", "ObjectSize": "Log-Normal"}.get(selected_metric, "Normal")

            use_sample = st.sidebar.checkbox("⚡ Use sample", value=True, key=f"{key_prefix}_sample") if is_advanced else True

            if remove_zeros:
                data = data[data > 0]

            sample_size = st.sidebar.number_input("🔢 Sample Size", min_value=100, max_value=len(data), value=min(1000, len(data)), step=100, key=f"{key_prefix}_sample_size")
            if use_sample and len(data) > sample_size:
                data = data.sample(sample_size, random_state=42)

            mu, sigma = data.mean(), data.std()

            clip_data = data.copy()
            q_low, q_high = clip_data.quantile([0.01, 0.99])
            clip_data = clip_data[(clip_data >= q_low) & (clip_data <= q_high)]

            fig_width = st.sidebar.number_input("📏 Figure Width", min_value=4, max_value=20, value=8, step=1, key="fig_width")
            fig_height = st.sidebar.number_input("📐 Figure Height", min_value=2, max_value=10, value=4, step=1, key="fig_height")
            fig, ax = plt.subplots(figsize=(fig_width, fig_height))

            if use_kde:
                sns.kdeplot(clip_data, ax=ax, fill=True, label="KDE")
            else:
                sns.histplot(clip_data, ax=ax, bins=30, stat="density", color="skyblue", label="Histogram")

            if log_x:
                ax.set_xscale("log")

            x = np.linspace(clip_data.min(), clip_data.max(), 200)

            if dist_choice == "Normal":
                y = norm.pdf(x, mu, sigma)
                ax.plot(x, y, color="red", label=f"Normal (μ={mu:.2f}, σ={sigma:.2f})")
            elif dist_choice == "Poisson":
                lam = data.round().astype(int).mean()
                x_p = np.arange(0, data.max() + 1)
                y = poisson.pmf(x_p, lam)
                ax.vlines(x_p, 0, y, colors="green", lw=2, label=f"Poisson (λ={lam:.2f})")
            elif dist_choice == "Log-Normal":
                positive_data = clip_data[clip_data > 0]
                try:
                    shape, loc, scale = lognorm.fit(positive_data, floc=0)
                    y = lognorm.pdf(x, shape, loc=loc, scale=scale)
                    ax.plot(x, y, color="orange", label=f"Log-Normal (σ={shape:.2f})")
                except Exception as e:
                    st.warning(f"Log-Normal fit failed: {e}")
            elif dist_choice == "Binomial":
                data_int = data.round().astype(int)
                trials = min(int(data_int.max()), 100)
                mean = data_int.mean()
                p = min(mean / trials, 1.0) if trials > 0 else 0
                x_b = np.arange(0, trials + 1)
                y = binom.pmf(x_b, trials, p)
                ax.vlines(x_b, 0, y, colors="blue", lw=2, label=f"Binomial (n={trials}, p={p:.2f})")

            filters_info = f"Customer={selected_customer}, Action={selected_action}"
            ax.set_title(f"Distribution of {selected_metric} ({filters_info})")
            ax.set_xlabel(selected_metric)
            ax.set_ylabel("Density")
            ax.legend()
            st.pyplot(fig)
        else:
            st.warning("No data available with current filters.")
