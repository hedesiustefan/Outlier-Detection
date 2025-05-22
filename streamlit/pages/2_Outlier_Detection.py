import streamlit as st
import sqlite3
import pandas as pd
import os
import sys

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src"))
)

from emtp_anomaly_utils.outlier_utils import OUTLIER_DETECTION_METHODS, find_outliers
from emtp_anomaly_utils.constants import SEPARATE_METHODS, AGGREGATE_METHODS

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
    list(OUTLIER_DETECTION_METHODS.keys()),
    index=0,  # Default to the first method
)

# Dynamically display hyperparameter fields based on the selected method
hyperparameters = {}
if selected_method == "z-score":
    threshold = st.sidebar.number_input(
        "Threshold (z-score)",
        min_value=0.0,
        value=3.0,
        step=0.5,
        help="Higher values result in fewer outliers being detected, as only more extreme deviations are flagged.",
    )
    hyperparameters["threshold"] = threshold

elif selected_method == "iqr":
    multiplier = st.sidebar.number_input(
        "Multiplier (Interquartile Range)",
        min_value=0.0,
        value=3.0,
        step=0.5,
        help="A higher multiplier increases the IQR range, reducing the number of outliers detected.",
    )
    hyperparameters["multiplier"] = multiplier

elif selected_method == "centroid":
    n_clusters = int(
        st.sidebar.number_input(
            "N_Clusters (Centroid Distance)",
            min_value=1.0,
            value=3.0,
            step=1.0,
            help="More clusters allow finer separation of groups, which can reduce false positives but may overfit.",
        )
    )
    hyperparameters["n_clusters"] = n_clusters

elif selected_method == "isolation_forest":
    contamination = st.sidebar.number_input(
        "Contamination",
        min_value=0.0,
        value=0.1,
        step=0.01,
        help="Higher values classify more data points as outliers. Represents the expected proportion of anomalies.",
    )
    hyperparameters["contamination"] = contamination

elif selected_method == "svm":
    nu = st.sidebar.number_input(
        "Nu (SVM)",
        min_value=0.0,
        value=0.5,
        step=0.01,
        help="Controls the trade-off between false positives and missed outliers. Higher values detect more outliers.",
    )
    kernel = st.sidebar.selectbox(
        "Kernel",
        ["linear", "poly", "rbf", "sigmoid"],
        index=2,
        help="Defines the shape of the decision boundary. 'rbf' is effective for non-linear patterns in the data.",
    )
    hyperparameters["nu"] = nu
    hyperparameters["kernel"] = kernel

elif selected_method == "autoencoder":
    threshold = st.sidebar.number_input(
        f"Reconstruction Error Threshold",
        min_value=0.0,
        value=2.0,
        step=0.01,
        help="Higher values result in fewer outliers being detected by the autoencoder.",
    )
    hyperparameters["threshold"] = threshold

elif selected_method == "intersection":
    # Get the selected methods for intersection
    selected_methods = st.sidebar.multiselect(
        "Select Methods for Intersection",
        list(OUTLIER_DETECTION_METHODS.keys()),
        default=["z-score", "iqr"],
        help="Select multiple methods to find common outliers.",
    )
    hyperparameters["selected_methods"] = selected_methods

    # Collect hyperparameters for each selected method
    method_params = {}
    for method in selected_methods:
        if method == "z-score":
            method_params[method] = {
                "threshold": st.sidebar.number_input(
                    f"Threshold (z-score) for {method}",
                    min_value=0.0,
                    value=3.0,
                    step=0.5,
                    help="Higher values result in fewer outliers being detected.",
                )
            }
        elif method == "iqr":
            method_params[method] = {
                "multiplier": st.sidebar.number_input(
                    f"Multiplier (IQR) for {method}",
                    min_value=0.0,
                    value=3.0,
                    step=0.5,
                    help="A higher multiplier increases the IQR range.",
                )
            }
        elif method == "centroid":
            method_params[method] = {
                "n_clusters": int(
                    st.sidebar.number_input(
                        f"N_Clusters for {method}",
                        min_value=1.0,
                        value=3.0,
                        step=1.0,
                        help="More clusters allow finer separation of groups.",
                    )
                )
            }
        elif method == "isolation_forest":
            method_params[method] = {
                "contamination": st.sidebar.number_input(
                    f"Contamination for {method}",
                    min_value=0.0,
                    value=0.1,
                    step=0.01,
                    help="Higher values classify more data points as outliers.",
                )
            }
        elif method == "svm":
            method_params[method] = {
                "nu": st.sidebar.number_input(
                    f"Nu (SVM) for {method}",
                    min_value=0.0,
                    value=0.5,
                    step=0.01,
                    help="Controls the trade-off between false positives and missed outliers.",
                ),
                "kernel": st.sidebar.selectbox(
                    f"Kernel for {method}",
                    ["linear", "poly", "rbf", "sigmoid"],
                    index=2,
                    help="Defines the shape of the decision boundary.",
                ),
            }
        elif method == "autoencoder":
            method_params[method] = {
                "threshold": st.sidebar.number_input(
                    f"Reconstruction Error Threshold for {method}",
                    min_value=0.0,
                    value=2.0,
                    step=0.01,
                    help="Higher values result in fewer outliers being detected by the autoencoder.",
                ),
                "epochs": st.sidebar.number_input(
                    f"Epochs for {method}",
                    min_value=1,
                    value=100,
                    step=1,
                    help="Number of training epochs for the autoencoder.",
                ),
                "learning_rate": st.sidebar.number_input(
                    f"Learning Rate for {method}",
                    min_value=0.0001,
                    value=0.01,
                    step=0.0001,
                    format="%.4f",
                    help="Learning rate for the optimizer.",
                ),
                "hidden_dim": st.sidebar.number_input(
                    f"Hidden Dimension for {method}",
                    min_value=1,
                    value=8,
                    step=1,
                    help="Number of hidden units in the autoencoder.",
                ),
            }
    hyperparameters["method_params"] = method_params

logging.debug(f"Selected method: {selected_method}")
logging.debug(f"Hyperparameters: {hyperparameters}")

params = {
    "method": selected_method,
    "hyperparameters": hyperparameters,
}

# ------------------ OUTLIER DETECTION ------------------


def detect_outliers(params):
    method = params["method"]
    hyperparameters = params["hyperparameters"]
    stats = pd.read_csv(os.path.join(data_dir, f"{app}.csv"))
    reasons, customer_records, _ = find_outliers(
        stats, method, hyperparameters, None, app, None
    )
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

reasons, grouped_outliers = detect_outliers(params)

# Check if there are any outliers
if grouped_outliers.empty:
    st.info(
        "No outliers detected with the current parameters. Try adjusting the detection method or its parameters."
    )
else:
    st.subheader("Customer Outliers")
    if selected_method in SEPARATE_METHODS:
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
    elif selected_method in AGGREGATE_METHODS:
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
