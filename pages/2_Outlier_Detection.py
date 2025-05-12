import streamlit as st
import sqlite3
import pandas as pd
import os
from src.openai_utils import query
from src.constants import ACTIONS_LIST, METRICS_LIST, APPLICATIONS_LIST
from src.outlier_detection_methods import (
    detect_outliers_zscore,
    detect_outliers_iqr,
    detect_outliers_centroid_distance,
    detect_outliers_isolation_forest,
    detect_outliers_svm,
)

st.set_page_config(page_title="🔎 Outlier Detection")
st.title("🔎 Outlier Detection")

DB_PATH = "db/app_data.db"

@st.cache_data
def get_applications():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';",
        conn,
    )
    conn.close()
    return sorted(df["name"].tolist())

OUTLIER_DETECTION_METHODS = {
    "z-score": detect_outliers_zscore,
    "iqr": detect_outliers_iqr,
    "centroid_distance": detect_outliers_centroid_distance,
    "isolation_forest": detect_outliers_isolation_forest,
    "svm": detect_outliers_svm,
}

apps = get_applications()

# Initialize st.session_state.application if it doesn't exist
if "application" not in st.session_state:
    st.session_state.application = "carbon-border-adjustment-mechanism"

# ------------------ SIDEBAR FILTERS ------------------
st.sidebar.header("Data Filters")

# Select application
default_app = (
    st.session_state.application
    if st.session_state.application in apps
    else "carbon-border-adjustment-mechanism"
)

app = st.sidebar.selectbox(
    "📦 Select Application",
    [""] + apps,
    index=([""] + apps).index(default_app),
)

# Select method
selected_method = st.sidebar.selectbox(
    "🔍 Select Outlier Detection Method",
    list(OUTLIER_DETECTION_METHODS.keys()),
    index=0,  # Default to the first method
)

# Dynamically display hyperparameter fields based on the selected method
hyperparameters = {}
if selected_method == "z-score":
    threshold = st.sidebar.number_input(
        "Threshold (z-score)", min_value=0.0, value=3.0, step=0.5
    )
    hyperparameters["threshold"] = threshold
elif selected_method == "iqr":
    multiplier = st.sidebar.number_input(
        "Multiplier (Interquartile Range)",
        min_value=0.0,
        value=3.0,
        step=0.5,
    )
    hyperparameters["multiplier"] = multiplier
elif selected_method == "centroid_distance":
    threshold = st.sidebar.number_input(
        "Threshold (Centroid Distance)",
        min_value=0.0,
        value=3.0,
        step=0.5,
    )
    hyperparameters["threshold"] = threshold
elif selected_method == "isolation_forest":
    n_estimators = st.sidebar.number_input(
        "Number of Estimators",
        min_value=1,
        value=100,
        step=1,
    )
    max_samples = st.sidebar.number_input(
        "Max Samples",
        min_value=1,
        value=256,
        step=1,
    )
    hyperparameters["n_estimators"] = n_estimators
    hyperparameters["max_samples"] = max_samples
elif selected_method == "svm":
    kernel = st.sidebar.selectbox(
        "Kernel",
        ["linear", "poly", "rbf", "sigmoid"],
        index=2,
    )
    gamma = st.sidebar.number_input(
        "Gamma",
        min_value=0.0,
        value=0.1,
        step=0.1,
    )
    hyperparameters["kernel"] = kernel
    hyperparameters["gamma"] = gamma

# ------------------ OUTLIER DETECTION ------------------

def detect_outliers(params):
    method = params["method"]
    hyperparameters = params["hyperparameters"]

    customer_outliers = []
    data_dir = "data/stats"

    stats = pd.read_csv(os.path.join(data_dir, f"{app}.csv"))
    for metric in METRICS_LIST:
        for action in ACTIONS_LIST:
            filtered_df = stats[
                (stats["Metric"] == metric) & (stats["Action"] == action)
            ]
            customer_mean_df = filtered_df[["CustomerName", "mean"]].copy()
            customer_mean_dict = customer_mean_df.set_index("CustomerName")[
                "mean"
            ].to_dict()

            detection_function = OUTLIER_DETECTION_METHODS.get(method)
            if not detection_function:
                raise ValueError(f"Unsupported method: {method}")

            detected_outliers = detection_function(
                customer_mean_dict, **hyperparameters
            )
            detected_outliers_df = pd.DataFrame(
                detected_outliers.items(), columns=["CustomerName", "Outlier"]
            )

            customer_outliers.append(
                {
                    "Metric": metric,
                    "Action": action,
                    "Customers": detected_outliers_df["CustomerName"].tolist(),
                }
            )

    customer_outliers_df = pd.DataFrame(customer_outliers)
    exploded_df = customer_outliers_df.explode("Customers")
    exploded_df = exploded_df.rename(columns={"Customers": "CustomerName"})
    grouped_df = (
        exploded_df.groupby("CustomerName")
        .apply(lambda x: list(zip(x["Metric"], x["Action"])))
        .reset_index(name="Metric and Action causing Outlier")
    )

    return grouped_df

params = {
    "method": selected_method,
    "hyperparameters": hyperparameters,
}

grouped_outliers = detect_outliers(params)

# Add a column to count the number of metric_action pairs for each customer
grouped_outliers["Metric_Action_Count"] = grouped_outliers[
    "Metric and Action causing Outlier"
].apply(len)

grouped_outliers = grouped_outliers.sort_values(
    by="Metric_Action_Count", ascending=False
)

st.subheader("Customer Outliers")

for _, row in grouped_outliers.iterrows():
    customer_name = row["CustomerName"]
    metrics_actions = row["Metric and Action causing Outlier"]
    metric_action_count = len(metrics_actions)

    with st.expander(f"{customer_name} ({metric_action_count})"):
        num_columns = 3
        columns = st.columns(num_columns)

        for idx, (metric, action) in enumerate(metrics_actions):
            col = columns[idx % num_columns]
            with col:
                if st.button(
                    f"{metric} - {action}", key=f"{customer_name}_{metric}_{action}"
                ):
                    st.session_state.application = app
                    st.session_state.customer = "All"
                    st.session_state.metric = metric
                    st.session_state.action = action
                    st.session_state.group_by = "CustomerName"
                    st.session_state.customer_to_highlight = customer_name
                    st.switch_page("pages/1_Data_Visualization.py")
