import streamlit as st
import sqlite3
from src.openai_utils import query
import os
import pandas as pd
from src.constants import ACTIONS_LIST, METRICS_LIST, APPLICATIONS_LIST
from src.outlier_detection_methods import (
    detect_outliers_zscore,
    detect_outliers_iqr,
)

st.title("Outlier Detection")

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
}

apps = get_applications()

# Initialize st.session_state.application if it doesn't exist
if "application" not in st.session_state:
    st.session_state.application = "carbon-border-adjustment-mechanism"

default_app = (
    st.session_state.application
    if st.session_state.application in apps
    else "carbon-border-adjustment-mechanism"
)

app = st.selectbox(
    "📦 Select Application",
    [""] + apps,
    index=([""] + apps).index(default_app),
)

# Add a selection field for the outlier detection method
selected_method = st.selectbox(
    "🔍 Select Outlier Detection Method",
    list(OUTLIER_DETECTION_METHODS.keys()),
    index=0,  # Default to the first method
)

# Dynamically display hyperparameter fields based on the selected method
hyperparameters = {}
if selected_method == "z-score":
    threshold = st.number_input(
        "Threshold (z-score)", min_value=0.0, value=3.0, step=0.5
    )
    hyperparameters["threshold"] = threshold
elif selected_method == "iqr":
    multiplier = st.number_input(
        "Multiplier (Interquartile Range)",
        min_value=0.0,
        value=3.0,
        step=0.5,
    )
    hyperparameters["multiplier"] = multiplier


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

            # Select the appropriate outlier detection function
            detection_function = OUTLIER_DETECTION_METHODS.get(method)
            if not detection_function:
                raise ValueError(f"Unsupported method: {method}")

            # Call the selected function with the appropriate hyperparameters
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

    # Save grouped by customer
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

# Sort the customers by the number of metric_action pairs in descending order
grouped_outliers = grouped_outliers.sort_values(
    by="Metric_Action_Count", ascending=False
)

st.subheader("Customer Outliers")

# Display outliers with collapsible sections for each customer
for _, row in grouped_outliers.iterrows():
    customer_name = row["CustomerName"]
    metrics_actions = row["Metric and Action causing Outlier"]
    metric_action_count = len(metrics_actions)

    # Create a collapsible section for each customer, showing the count in brackets
    with st.expander(f"{customer_name} ({metric_action_count})"):
        num_columns = 3  # Adjust the number of columns as needed
        columns = st.columns(num_columns)

        for idx, (metric, action) in enumerate(metrics_actions):
            col = columns[idx % num_columns]  # Cycle through columns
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
