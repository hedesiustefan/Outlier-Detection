import streamlit as st
import sqlite3
import pandas as pd
import os
from src.constants import ACTIONS_LIST, METRICS_LIST
from src.outlier_detection_methods import (
    detect_outliers_zscore,
    detect_outliers_iqr,
    detect_outliers_centroid_distance,
    detect_outliers_isolation_forest,
    detect_outliers_svm,
    detect_outliers_intersection
)
from src.ssh_utils import fetch_remote_db

st.set_page_config(page_title="🔎 Outlier Detection")
st.title("🔎 Outlier Detection")

# Set project root and local DB paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_PROD_DB = os.path.join(PROJECT_ROOT, os.getenv("LOCAL_PROD_DB", "db/prod.db"))
LOCAL_DEMO_DB = os.path.join(PROJECT_ROOT, os.getenv("LOCAL_DEMO_DB", "db/demo.db"))
REMOTE_PROD_DB = os.getenv("REMOTE_PROD_DB")
REMOTE_DEMO_DB = os.getenv("REMOTE_DEMO_DB")
SSH_HOST = os.getenv("SSH_HOST")
SSH_USER = os.getenv("SSH_USER")
SSH_PASSWORD = os.getenv("SSH_PASSWORD")

# Remove the re-fetch button logic from this page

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
    DB_PATH = LOCAL_PROD_DB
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
    DB_PATH = LOCAL_DEMO_DB
    data_dir = "demo_data_stats"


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


OUTLIER_DETECTION_METHODS = {
    "Z-Score": detect_outliers_zscore,
    "IQR": detect_outliers_iqr,
    "Centroid Distance": detect_outliers_centroid_distance,
    "Isolation Forest": detect_outliers_isolation_forest,
    "SVM": detect_outliers_svm,
    "Intersection": detect_outliers_intersection,
}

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
if selected_method == "Z-Score":
    threshold = st.sidebar.number_input(
        "Threshold (z-score)",
        min_value=0.0,
        value=3.0,
        step=0.5,
        help="Higher values result in fewer outliers being detected, as only more extreme deviations are flagged."
    )
    hyperparameters["threshold"] = threshold

elif selected_method == "IQR":
    multiplier = st.sidebar.number_input(
        "Multiplier (Interquartile Range)",
        min_value=0.0,
        value=3.0,
        step=0.5,
        help="A higher multiplier increases the IQR range, reducing the number of outliers detected."
    )
    hyperparameters["multiplier"] = multiplier

elif selected_method == "Centroid Distance":
    n_clusters = int(
        st.sidebar.number_input(
            "N_Clusters (Centroid Distance)",
            min_value=1.0,
            value=3.0,
            step=1.0,
            help="More clusters allow finer separation of groups, which can reduce false positives but may overfit."
        )
    )
    hyperparameters["n_clusters"] = n_clusters

elif selected_method == "Isolation Forest":
    contamination = st.sidebar.number_input(
        "Contamination",
        min_value=0.0,
        value=0.1,
        step=0.01,
        help="Higher values classify more data points as outliers. Represents the expected proportion of anomalies."
    )
    hyperparameters["contamination"] = contamination

elif selected_method == "SVM":
    nu = st.sidebar.number_input(
        "Nu (SVM)",
        min_value=0.0,
        value=0.5,
        step=0.01,
        help="Controls the trade-off between false positives and missed outliers. Higher values detect more outliers."
    )
    kernel = st.sidebar.selectbox(
        "Kernel",
        ["linear", "poly", "rbf", "sigmoid"],
        index=2,
        help="Defines the shape of the decision boundary. 'rbf' is effective for non-linear patterns in the data."
    )
    hyperparameters["nu"] = nu
    hyperparameters["kernel"] = kernel

elif selected_method == "Intersection":
    # Get the selected methods for intersection
    selected_methods = st.sidebar.multiselect(
        "Select Methods for Intersection",
        list(OUTLIER_DETECTION_METHODS.keys()),
        default=["Z-Score", "IQR"],
        help="Select multiple methods to find common outliers."
    )
    hyperparameters["selected_methods"] = selected_methods
    
    # Collect hyperparameters for each selected method
    method_params = {}
    for method in selected_methods:
        if method == "Z-Score":
            method_params[method] = {"threshold": st.sidebar.number_input(
                f"Threshold (z-score) for {method}",
                min_value=0.0,
                value=3.0,
                step=0.5,
                help="Higher values result in fewer outliers being detected."
            )}
        elif method == "IQR":
            method_params[method] = {"multiplier": st.sidebar.number_input(
                f"Multiplier (IQR) for {method}",
                min_value=0.0,
                value=3.0,
                step=0.5,
                help="A higher multiplier increases the IQR range."
            )}
        elif method == "Centroid Distance":
            method_params[method] = {"n_clusters": int(st.sidebar.number_input(
                f"N_Clusters for {method}",
                min_value=1.0,
                value=3.0,
                step=1.0,
                help="More clusters allow finer separation of groups."
            ))}
        elif method == "Isolation Forest":
            method_params[method] = {"contamination": st.sidebar.number_input(
                f"Contamination for {method}",
                min_value=0.0,
                value=0.1,
                step=0.01,
                help="Higher values classify more data points as outliers."
            )}
        elif method == "SVM":
            method_params[method] = {
                "nu": st.sidebar.number_input(
                    f"Nu (SVM) for {method}",
                    min_value=0.0,
                    value=0.5,
                    step=0.01,
                    help="Controls the trade-off between false positives and missed outliers."
                ),
                "kernel": st.sidebar.selectbox(
                    f"Kernel for {method}",
                    ["linear", "poly", "rbf", "sigmoid"],
                    index=2,
                    help="Defines the shape of the decision boundary."
                )
            }
    hyperparameters["method_params"] = method_params
# ------------------ OUTLIER DETECTION ------------------


def detect_outliers(params):
    method = params["method"]
    hyperparameters = params["hyperparameters"]

    customer_outliers = []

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

            if method == "Intersection":
                detected_outliers = detection_function(
                    customer_mean_dict,
                    methods_to_use=hyperparameters["selected_methods"],
                    params=hyperparameters["method_params"]
                )
            else:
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

    # Check if there are any outliers
    if exploded_df.empty:
        return pd.DataFrame(
            columns=["CustomerName", "Metric and Action causing Outlier"]
        )

    exploded_df = exploded_df.rename(columns={"Customers": "CustomerName"})

    # Create the Metric and Action pairs directly during grouping
    grouped_df = exploded_df.groupby("CustomerName", as_index=False).apply(
        lambda x: pd.Series(
            {"Metric and Action causing Outlier": list(zip(x["Metric"], x["Action"]))}
        )
    )

    return grouped_df


params = {
    "method": selected_method,
    "hyperparameters": hyperparameters,
}

grouped_outliers = detect_outliers(params)

# Check if there are any outliers
if grouped_outliers.empty:
    st.info(
        "No outliers detected with the current parameters. Try adjusting the detection method or its parameters."
    )
else:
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
