# =====================================================================================
#                                      IMPORTS & SETUP
# =====================================================================================
import streamlit as st
import sqlite3
import pandas as pd
import os
import sys

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src"))
)
from emtp_anomaly_utils.outlier_detection_methods import detect_outliers
from emtp_anomaly_utils.constants import OUTLIER_METHODS, OUTLIER_DETECTION_METHODS

st.set_page_config(page_title="🔎 Outlier Detection")
st.title("🔎 Outlier Detection")

# =====================================================================================
#                                      SIDEBAR FILTERS
# =====================================================================================
st.sidebar.header("Data Filters")
st.session_state.data_type = st.sidebar.selectbox(
    "💾 Select Data Type", ["prod", "demo"], index=0
)
DB_PATH = f"db/{st.session_state.data_type}_data.db"
data_dir = f"data/{st.session_state.data_type}_data_stats"


@st.cache_data
def get_applications(DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';",
        conn,
    )
    conn.close()
    return sorted(df["name"].tolist())


if "group" not in st.session_state:
    st.session_state.group = "All"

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


# =====================================================================================
#                                      APP & METHOD SELECTION
# =====================================================================================
apps = get_applications(DB_PATH)

if "application" not in st.session_state:
    st.session_state.application = "carbon-border-adjustment-mechanism"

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

# Add option to select outlier grouping type
outlier_group_type = st.sidebar.radio(
    "Group Outlier Detection By",
    ("Customer", "TimeRange"),
    index=0,
    help="Choose whether to detect outliers by customer or by time range.",
)

selected_method = st.sidebar.selectbox(
    "🔍 Select Outlier Detection Method",
    OUTLIER_DETECTION_METHODS,
    index=0,
)

hyperparameters = {}
method_info = OUTLIER_METHODS[selected_method]
mode = method_info.get("mode")


def get_hyperparameters_sidebar(method, method_info, prefix=""):
    """Helper function to consolidate sidebar hyperparameter input logic"""
    params = {}
    for param, param_info in method_info["hyperparameters"].items():
        param_label = (
            f"{param_info['description']} for {method}"
            if prefix
            else param_info["description"]
        )
        key = f"{prefix}{method}_{param}_{param_info['type']}" if prefix else None
        if param_info["type"] == "float":
            value = st.sidebar.number_input(
                param_label,
                min_value=0.0,
                value=param_info["default"],
                step=0.1,
                key=key,
            )
        elif param_info["type"] == "int":
            value = st.sidebar.number_input(
                param_label,
                min_value=1,
                value=param_info["default"],
                step=1,
                key=key,
            )
        elif param_info["type"] == "str":
            value = st.sidebar.selectbox(param_label, [param_info["default"]], key=key)
        else:
            value = param_info["default"]
        params[param] = value
    return params


if selected_method == "intersection":
    selectable_methods = [m for m in OUTLIER_DETECTION_METHODS if m != "intersection"]
    selected_methods = st.sidebar.multiselect(
        "Select Methods for Intersection",
        selectable_methods,
        default=["z-score", "iqr"],
        help="Select multiple methods to find common outliers.",
    )
    # For each selected method, collect its hyperparameters as a nested dict
    method_params = {}
    for method in selected_methods:
        m_info = OUTLIER_METHODS[method]
        method_params[method] = get_hyperparameters_sidebar(
            method, m_info, prefix="intersection_"
        )
    params = {"method": "intersection", "hyperparameters": method_params}
else:
    hyperparameters = get_hyperparameters_sidebar(selected_method, method_info)
    params = {
        "method": selected_method,
        "hyperparameters": hyperparameters,
    }

# =====================================================================================
#                                      OUTLIER DETECTION
# =====================================================================================


def st_detect_outliers(params):
    method = params["method"]
    hyperparameters = params["hyperparameters"]
    # Select the correct stats file based on grouping type
    if outlier_group_type == "Customer":
        stats_file = os.path.join(data_dir, "by_customer", f"{app}.csv")
    else:
        stats_file = os.path.join(data_dir, "by_time", f"{app}.csv")
    stats = pd.read_csv(stats_file)
    # If using autoencoder, add app_name to hyperparameters
    if method == "autoencoder":
        hyperparameters = dict(hyperparameters)
        hyperparameters["app_name"] = app
    outliers = detect_outliers(stats, method, hyperparameters)
    return outliers


outliers = st_detect_outliers(params)

# =====================================================================================
#                                      DISPLAY RESULTS
# =====================================================================================
if not outliers:
    st.info(
        "No outliers detected with the current parameters. Try adjusting the detection method or its parameters."
    )
else:
    st.subheader("Customer Outliers")
    if mode == "univariate":
        from collections import defaultdict

        customer_to_reasons = defaultdict(list)
        for record in outliers:
            customer_to_reasons[record.CustomerName].append(record.Reason)
        # Sort by number of reasons
        sorted_customers = sorted(
            customer_to_reasons.items(), key=lambda x: len(x[1]), reverse=True
        )
        for customer_name, reasons in sorted_customers:
            metric_action_count = len(reasons)
            with st.expander(f"{customer_name} ({metric_action_count})"):
                num_columns = 3
                columns = st.columns(num_columns)
                for idx, metric_action in enumerate(reasons):
                    col = columns[idx % num_columns]
                    metric = metric_action.split("-")[0]
                    action = metric_action.split("-")[1]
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
        outliers_sorted = sorted(outliers, key=lambda r: r.Reason, reverse=True)
        st.markdown("---")
        for record in outliers_sorted:
            customer_name = record.CustomerName
            dif = record.Reason
            st.markdown(
                f"**{customer_name}**: Difference between allowed and actual values: `{dif:.4f}`"
            )
    elif mode == "intersection":
        outliers_sorted = sorted(
            outliers,
            key=lambda r: len(r.Reason.split("; ")) if isinstance(r.Reason, str) else 0,
            reverse=True,
        )
        for record in outliers_sorted:
            customer_name = record.CustomerName
            explanations = record.Reason
            explanation_list = (
                explanations.split("; ") if isinstance(explanations, str) else []
            )
            explanation_count = len(explanation_list)
            with st.expander(f"{customer_name} ({explanation_count})"):
                for explanation in explanation_list:
                    st.markdown(f"- {explanation}")
    else:
        st.error(
            "Unsupported method for outlier detection. Please select a valid method."
        )
