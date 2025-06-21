import streamlit as st
import sqlite3
import pandas as pd
import os
import sys

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src"))
)

from emtp_anomaly_utils.outlier_detection_methods import detect_outliers
from emtp_anomaly_utils.constants import (
    OUTLIER_METHODS,
    OUTLIER_DETECTION_METHODS,
)

st.set_page_config(page_title="🔎 Outlier Detection")
st.title("🔎 Outlier Detection")

# ------------------ SIDEBAR FILTERS ------------------
st.sidebar.header("Data Filters")

# Select data type
st.session_state.data_type = st.sidebar.selectbox(
    "💾 Select Data Type", ["prod", "demo"], index=0
)
if st.session_state.data_type == "prod":
    DB_PATH = "db/prod_data.db"
    data_dir = "data/prod_data_stats"
else:
    DB_PATH = "db/demo_data.db"
    data_dir = "data/demo_data_stats"


@st.cache_data
def get_applications(DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';",
        conn,
    )
    conn.close()
    return sorted(df["name"].tolist())


# Initialize session state for group if not exists
if "group" not in st.session_state:
    st.session_state.group = "All"

# Get all groups from all applications
conn = sqlite3.connect(DB_PATH)
all_groups = set()
for app in get_applications(DB_PATH):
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
def get_groups(app, DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(f"SELECT DISTINCT `Group` FROM `{app}` ORDER BY `Group`", conn)
    conn.close()
    return sorted(df["Group"].tolist())


@st.cache_data
def load_filtered_data(app, DB_PATH, customer=None, action=None, group=None):
    conn = sqlite3.connect(DB_PATH)
    query = f"SELECT * FROM `{app}` WHERE 1=1"
    params = []
    if customer and customer != "All":
        query += " AND CustomerName = ?"
        params.append(customer)
    if action and action != "All":
        query += " AND Action = ?"
        params.append(action)
    if group is not None and group != "All":
        query += " AND `Group` = ?"
        params.append(group)
    df = pd.read_sql(query, conn, params=params)
    conn.close()
    return df


apps = get_applications(DB_PATH)

# Initialize st.session_state.application if it doesn't exist
if "application" not in st.session_state:
    st.session_state.application = "carbon-border-adjustment-mechanism"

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

if app:
    # Remove the group selection from here since it's now at the top
    pass

# Select method
selected_method = st.sidebar.selectbox(
    "🔍 Select Outlier Detection Method",
    OUTLIER_DETECTION_METHODS,
    index=0,  # Default to the first method
)

# Dynamically display hyperparameter fields based on the selected method
hyperparameters = {}
method_info = OUTLIER_METHODS[selected_method]
mode = method_info.get("mode")

if selected_method == "intersection":
    # Get the selected methods for intersection
    selectable_methods = [m for m in OUTLIER_DETECTION_METHODS if m != "intersection"]
    selected_methods = st.sidebar.multiselect(
        "Select Methods for Intersection",
        selectable_methods,
        default=["z-score", "iqr"],
        help="Select multiple methods to find common outliers.",
    )
    hyperparameters["selected_methods"] = selected_methods
    # Collect hyperparameters for each selected method
    method_params = {}
    for method in selected_methods:
        m_info = OUTLIER_METHODS[method]
        for param, param_info in m_info["hyperparameters"].items():
            if param_info["type"] == "float":
                value = st.sidebar.number_input(
                    f"{param_info['description']} for {method}",
                    min_value=0.0,
                    value=param_info["default"],
                    step=0.01,
                )
            elif param_info["type"] == "int":
                value = st.sidebar.number_input(
                    f"{param_info['description']} for {method}",
                    min_value=1,
                    value=param_info["default"],
                    step=1,
                )
            elif param_info["type"] == "str":
                value = st.sidebar.selectbox(
                    f"{param_info['description']} for {method}",
                    [param_info["default"]],
                )
            else:
                value = param_info["default"]
            method_params.setdefault(method, {})[param] = value
    hyperparameters["method_params"] = method_params
else:
    for param, param_info in method_info["hyperparameters"].items():
        if param_info["type"] == "float":
            value = st.sidebar.number_input(
                param_info["description"],
                min_value=0.0,
                value=param_info["default"],
                step=0.01,
            )
        elif param_info["type"] == "int":
            value = st.sidebar.number_input(
                param_info["description"],
                min_value=1,
                value=param_info["default"],
                step=1,
            )
        elif param_info["type"] == "str":
            value = st.sidebar.selectbox(
                param_info["description"],
                [param_info["default"]],
            )
        else:
            value = param_info["default"]
        hyperparameters[param] = value

# ------------------ OUTLIER DETECTION ------------------


def st_detect_outliers(params):
    method = params["method"]
    hyperparameters = params["hyperparameters"]
    stats = pd.read_csv(os.path.join(data_dir, f"{app}.csv"))
    reasons, customer_records, _ = detect_outliers(stats, method, hyperparameters)
    if not customer_records:
        # Always return a tuple of DataFrames
        return (
            pd.DataFrame(columns=["CustomerName", "Metric and Action causing Outlier"]),
            pd.DataFrame(),
        )
    return pd.DataFrame(reasons), pd.DataFrame(customer_records)


params = {
    "method": selected_method,
    "hyperparameters": hyperparameters,
}

reasons, grouped_outliers = st_detect_outliers(params)

# Check if there are any outliers
if grouped_outliers.empty:
    st.info(
        "No outliers detected with the current parameters. Try adjusting the detection method or its parameters."
    )
else:
    st.subheader("Customer Outliers")
    if mode == "univariate":
        # Add a column to count the number of metric_action pairs for each customer
        grouped_outliers["Metric_Action_Count"] = grouped_outliers[
            "Metric_Action"
        ].apply(len)

        grouped_outliers = grouped_outliers.sort_values(
            by="Metric_Action_Count", ascending=False
        )

        for _, row in grouped_outliers.iterrows():
            customer_name = row["CustomerName"]
            metrics_actions = row["Metric_Action"]
            metric_action_count = len(metrics_actions)

            with st.expander(f"{customer_name} ({metric_action_count})"):
                num_columns = 3
                columns = st.columns(num_columns)

                for idx, (metric, action) in enumerate(metrics_actions):
                    col = columns[idx % num_columns]
                    with col:
                        if st.button(
                            f"{metric} - {action}",
                            key=f"{customer_name}_{metric}_{action}",
                        ):
                            st.session_state.application = app
                            st.session_state.customer = "All"
                            st.session_state.metric = metric
                            st.session_state.action = action
                            st.session_state.group_by = "CustomerName"
                            st.session_state.customer_to_highlight = customer_name
                            st.switch_page("pages/1_Data_Visualization.py")
    elif mode == "multivariate":
        # Calculate the difference between reconstruction error and threshold
        differences = reasons.iloc[:, 0] - reasons.iloc[:, 1]
        sorted_indices = differences.argsort()[::-1]  # Descending order
        st.markdown("---")
        for i in sorted_indices:
            row = grouped_outliers.iloc[i]
            rec_error = float(reasons.iloc[i][0])
            threshold = float(reasons.iloc[i][1])
            diff = rec_error - threshold
            st.markdown(f"### {row[0]}")
            st.markdown(f"**Reconstruction Error:** `{rec_error:.4f}`")
            st.markdown(f"**Threshold:** `{threshold:.4f}`")
            st.markdown(f"**Difference:** `{diff:.4f}`")
            st.markdown("---")
    else:
        st.error(
            "Unsupported method for outlier detection. Please select a valid method."
        )
