# =====================================================================================
#                                      IMPORTS & SETUP
# =====================================================================================
import os
import sqlite3
import sys

import pandas as pd

import streamlit as st

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src"))
)
from emtp_anomaly_utils.constants import (OUTLIER_DETECTION_METHODS,
                                          OUTLIER_METHODS)
from emtp_anomaly_utils.outlier_detection_methods import detect_outliers

st.set_page_config(page_title="🔎 Outlier Detection")
st.title("🔎 Outlier Detection")

# --- Info Section Toggle ---
show_info = st.checkbox("ℹ️ Show Info about Outlier Detection", value=False)

# =====================================================================================
#                                      SIDEBAR FILTERS
# =====================================================================================
st.sidebar.header("Data Filters")
st.session_state.data_type = st.sidebar.selectbox(
    "💾 Select Data Type",
    ["prod", "demo"],
    index=0,
    help="Choose between production (real) or demo (sample) data for analysis."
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
    help="Filter the data by a specific group. Select 'All' to include every group."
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
    help="Pick the application dataset you want to analyze for outliers."
)

st.session_state.selected_method = st.sidebar.selectbox(
    "🔍 Select Outlier Detection Method",
    OUTLIER_DETECTION_METHODS,
    index=0,
    help="Choose the statistical or machine learning method to detect outliers."
)

hyperparameters = {}
method_info = OUTLIER_METHODS[st.session_state.selected_method]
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


if st.session_state.selected_method == "intersection":
    selectable_methods = [m for m in OUTLIER_DETECTION_METHODS if m != "intersection"]
    st.session_state.selected_method = st.sidebar.multiselect(
        "Select Methods for Intersection",
        selectable_methods,
        default=["z-score", "iqr"],
        help="Select two or more detection methods. Only data points flagged as outliers by all selected methods will be shown."
    )
    # For each selected method, collect its hyperparameters as a nested dict
    method_params = {}
    for method in st.session_state.selected_method:
        m_info = OUTLIER_METHODS[method]
        method_params[method] = get_hyperparameters_sidebar(
            method, m_info, prefix="intersection_"
        )
    params = {"method": "intersection", "hyperparameters": method_params}
else:
    hyperparameters = get_hyperparameters_sidebar(st.session_state.selected_method, method_info)
    params = {
        "method": st.session_state.selected_method,
        "hyperparameters": hyperparameters,
    }

# =====================================================================================
#            MOVE INFO SECTION HERE, AFTER METHOD SELECTION
# =====================================================================================

if show_info:
    # Handle intersection (multiselect) case for info box
    if isinstance(st.session_state.selected_method, list):
        selected_methods = st.session_state.selected_method
        if selected_methods:
            descriptions = [
                f"*{m}* — {OUTLIER_METHODS[m]['description']}"
                for m in selected_methods
            ]
            method_description = "<br>".join(descriptions)
        else:
            method_description = "No methods selected."
    else:
        method_description = OUTLIER_METHODS[st.session_state.selected_method]["description"]

    st.info(
        f"""
        **Outlier Detection Page**
        (For a more comprehensive overview of data and outlier detection methods, see the [README](https://github.com/AdrianHagen/emtp-osapiens-outlier) file.)

        This page allows you to detect outliers using various statistical and machine learning methods.

        There exists two general types of outlier detection methods:
        - **Univariate**: Analyzes each metric-action pair independently. While this is faster and allows for better traceability
        of outliers (the specific metric-action pair is highlighted and can be further looked at by clicking on it), it may miss 
        outliers that are only visible when considering multiple metrics together because of its independence assumption.
        - Methods that fall into this category include:
            - Z-Score
            - IQR (Interquartile Range)
            - Centroid Distance
            - Isolation Forest
            - SVM (Support Vector Machine)
        - **Multivariate**: Considers all metrics together, which can capture more complex relationships and dependencies between metrics.
        However, it is slower and results are less traceable, as it simply highlights the customers that are outliers, without specifying which metric-action pair is responsible for the outlier.
        - Methods that fall into this category include:
            - Autoencoder
            - Mahalanobis Distance

        **Intersection: The Best of Both Worlds**  
        You can also select multiple methods to find the intersection of their outliers. This means that only data points flagged as outliers by all selected methods will be shown.  
        *By combining both univariate and multivariate methods in the intersection, you gain the traceability of univariate approaches and the comprehensive detection power of multivariate ones. This results in a robust, interpretable, and reliable set of outliers—offering the best of both worlds.*

        **Selected Method(s):**  
        *{st.session_state.selected_method}*: {method_description}
        """
    )

# =====================================================================================
#                                      OUTLIER DETECTION
# =====================================================================================


def st_detect_outliers(params):
    method = params["method"]
    hyperparameters = params["hyperparameters"]
    stats = pd.read_csv(os.path.join(data_dir, f"{app}.csv"))
    # If using autoencoder, add app_name to hyperparameters
    if method == "autoencoder":
        hyperparameters = dict(hyperparameters)
        hyperparameters["app_name"] = app
        hyperparameters["data_type"] = st.session_state.data_type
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
            # Group explanations by method
            method_to_explanations = {}
            for explanation in explanation_list:
                if ":" in explanation:
                    method, detail = explanation.split(":", 1)
                    method = method.strip()
                    detail = detail.strip()
                else:
                    method = "Unknown"
                    detail = explanation.strip()
                if method not in method_to_explanations:
                    method_to_explanations[method] = []
                method_to_explanations[method].append(detail)
            with st.expander(customer_name):
                for method, details in method_to_explanations.items():
                    method_mode = OUTLIER_METHODS.get(method, {}).get("mode", "univariate")
                    if method_mode == "univariate":
                        # Display as metric-action buttons (like above)
                        st.markdown(f"### {method}")
                        num_columns = 3
                        columns = st.columns(num_columns)
                        for idx, metric_action in enumerate(details):
                            col = columns[idx % num_columns]
                            if "-" in metric_action:
                                metric, action = metric_action.split("-", 1)
                            else:
                                metric, action = metric_action, ""
                            with col:
                                if st.button(
                                    f"{metric} - {action}",
                                    key=f"{customer_name}_{method}_{metric}_{action}",
                                ):
                                    st.session_state.application = app
                                    st.session_state.customer = "All"
                                    st.session_state.metric = metric
                                    st.session_state.action = action
                                    st.session_state.group_by = "CustomerName"
                                    st.session_state.customer_to_highlight = customer_name
                                    st.switch_page("pages/1_Data_Visualization.py")
                    elif method_mode == "multivariate":
                        st.markdown(f"### {method}")
                        for dif in details:
                            try:
                                dif_val = float(dif)
                                st.markdown(
                                    f"Difference between allowed and actual values: `{dif_val:.4f}`"
                                )
                            except Exception:
                                st.markdown(f"{dif}")
                    else:
                        st.markdown(f"### {method}")
                        for detail in details:
                            st.markdown(f"- {detail}")
    else:
        st.error(
            "Unsupported method for outlier detection. Please select a valid method."
        )
