# =====================================================================================
#                                      IMPORTS & SETUP
# =====================================================================================
import os
import sys
import time
from datetime import datetime

import altair as alt
import pandas as pd
from sklearn.preprocessing import StandardScaler

import streamlit as st
from emtp_anomaly_utils import db_client

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src"))
)
from emtp_anomaly_utils.constants import (OUTLIER_DETECTION_METHODS,
                                          OUTLIER_METHODS)
from emtp_anomaly_utils.dimensionality_reduction import reduce_data_pca
from emtp_anomaly_utils.outlier_detection_methods import detect_outliers

st.set_page_config(page_title="🔎 Outlier Detection")
st.title("🔎 Outlier Detection")

# --- Info Section Toggle ---
show_info = st.checkbox("ℹ️ Show Info about Outlier Detection", value=False)


def parse_date_range(date_range):
    start_ms, end_ms = map(int, date_range.split("-"))
    end_date = pd.to_datetime(end_ms, unit="ms").strftime("%Y-%m-%d")
    return end_date


# =====================================================================================
#                                      SIDEBAR FILTERS
# =====================================================================================
st.sidebar.header("Data Filters")
st.session_state.data_type = st.sidebar.selectbox(
    "💾 Select Data Type",
    ["prod", "demo"],
    index=0,
    help="Choose between production (real) or demo (sample) data for analysis.",
)

# ------------------ DATABASE CLIENT ------------------
print(
    f"[{datetime.now().strftime('%H:%M:%S')}] Starting database client initialization..."
)
start_time = time.time()

DB_PATH = f"db/{st.session_state.data_type}_data.db"
db_client = db_client.SqliteDbClient(DB_PATH)
data_dir = f"data/{st.session_state.data_type}_data_stats"

end_time = time.time()
print(
    f"[{datetime.now().strftime('%H:%M:%S')}] Database client initialization completed in {end_time - start_time:.2f}s"
)

if "group" not in st.session_state:
    st.session_state.group = "All"

# Use db_client method instead of direct database connection
print(f"[{datetime.now().strftime('%H:%M:%S')}] Getting all groups...")
start_time = time.time()
groups = db_client.get_all_groups()
end_time = time.time()
print(
    f"[{datetime.now().strftime('%H:%M:%S')}] Got {len(groups)} groups in {end_time - start_time:.2f}s"
)

group = st.sidebar.selectbox(
    "🏷️ Select Group",
    ["All"] + [str(g) for g in groups],
    index=(
        (["All"] + [str(g) for g in groups]).index(st.session_state.group)
        if st.session_state.group in (["All"] + [str(g) for g in groups])
        else 0
    ),
    help="Filter the data by a specific group. Select 'All' to include every group.",
)
st.session_state.group = group


# =====================================================================================
#                                      APP & METHOD SELECTION
# =====================================================================================
st.session_state.outlier_group_type = st.sidebar.selectbox(
    "Outlier Detection Type",
    ["Customer", "Time"],
    index=0,
    help="Choose how to group the outliers: by Customer or by Time.",
)

print(f"[{datetime.now().strftime('%H:%M:%S')}] Getting applications...")
start_time = time.time()
apps = db_client.get_applications()
end_time = time.time()
print(
    f"[{datetime.now().strftime('%H:%M:%S')}] Got {len(apps)} applications in {end_time - start_time:.2f}s"
)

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
    help="Pick the application dataset you want to analyze for outliers.",
)

st.session_state.selected_method = st.sidebar.selectbox(
    "🔍 Select Outlier Detection Method",
    OUTLIER_DETECTION_METHODS,
    index=0,
    help="Choose the statistical or machine learning method to detect outliers.",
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
        default=["z-score", "autoencoder"],
        help="Select two or more detection methods. Only data points flagged as outliers by all selected methods will be shown.",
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
    hyperparameters = get_hyperparameters_sidebar(
        st.session_state.selected_method, method_info
    )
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
                f"*{m}* — {OUTLIER_METHODS[m]['description']}" for m in selected_methods
            ]
            method_description = "<br>".join(descriptions)
        else:
            method_description = "No methods selected."
    else:
        method_description = OUTLIER_METHODS[st.session_state.selected_method][
            "description"
        ]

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

st.session_state.stats = None


def st_detect_outliers(params):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Starting data loading and preparation...")
    start_time = time.time()

    method = params["method"]
    hyperparameters = params["hyperparameters"]
    # Select the correct stats file based on grouping type
    if st.session_state.outlier_group_type == "Customer":
        stats_file = os.path.join(data_dir, "by_customer", f"{app}.csv")
    else:
        stats_file = os.path.join(data_dir, "by_time", f"{app}.csv")
    stats = pd.read_csv(stats_file)

    end_time = time.time()
    print(
        f"[{datetime.now().strftime('%H:%M:%S')}] Data loading completed in {end_time - start_time:.2f}s. Loaded {len(stats)} rows."
    )

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Starting data transformation...")
    start_time = time.time()

    # Transform data from wide format to long format
    # Determine the grouping column: 'CustomerName' or 'Date'
    if st.session_state.outlier_group_type == "Customer":
        id_vars = ["CustomerName", "Action"]
        group_col = "CustomerName"
    else:
        id_vars = ["Date", "Action"]
        group_col = "Date"

    # Check if the required grouping column exists, if not use available columns
    if group_col not in stats.columns:
        if "CustomerName" in stats.columns:
            id_vars = ["CustomerName", "Action"]
        elif "Date" in stats.columns:
            id_vars = ["Date", "Action"]
        else:
            raise ValueError(
                f"Expected column '{group_col}' not found in data. Available columns: {list(stats.columns)}"
            )

    # Melt the dataframe to convert metrics from columns to rows
    value_vars = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
    stats_long = pd.melt(
        stats,
        id_vars=id_vars,
        value_vars=value_vars,
        var_name="Metric",
        value_name="mean",
    )

    st.session_state.stats = stats_long

    end_time = time.time()
    print(
        f"[{datetime.now().strftime('%H:%M:%S')}] Data transformation completed in {end_time - start_time:.2f}s. Transformed to {len(stats_long)} rows."
    )

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Starting outlier detection using method: {method}...")
    start_time = time.time()

    # If using autoencoder, add app_name to hyperparameters
    if method == "autoencoder":
        hyperparameters = dict(hyperparameters)
        hyperparameters["app_name"] = app
        hyperparameters["data_type"] = st.session_state.data_type
    outliers = detect_outliers(stats_long, method, hyperparameters)

    end_time = time.time()
    print(
        f"[{datetime.now().strftime('%H:%M:%S')}] Outlier detection completed in {end_time - start_time:.2f}s. Detected {len(outliers)} outliers."
    )

    return outliers


print(f"[{datetime.now().strftime('%H:%M:%S')}] Starting outlier detection process...")
overall_start_time = time.time()

if app:
    with st.spinner("Detecting outliers..."):
        outliers = st_detect_outliers(params)
else:
    outliers = []

overall_end_time = time.time()
print(
    f"[{datetime.now().strftime('%H:%M:%S')}] Overall outlier detection process completed in {overall_end_time - overall_start_time:.2f}s"
)

# =====================================================================================
#                                OUTLIER DISPLAY HELPERS
# =====================================================================================
def display_univariate_outliers(customer_to_reasons, app, expander=True, method=None):
    """Display univariate outliers as metric-action buttons grouped by customer or by time."""
    sorted_keys = sorted(
        customer_to_reasons.items(), key=lambda x: len(x[1]), reverse=True
    )
    # Determine grouping type: Customer or Time
    group_type = st.session_state.get("outlier_group_type", "Customer")
    for group_key, reasons in sorted_keys:
        metric_action_count = len(reasons)
        if group_type == "Time":
            # Use parse_date_range to display readable time
            try:
                display_key = parse_date_range(str(group_key))
            except Exception:
                display_key = str(group_key)
        else:
            display_key = str(group_key)
        if expander:
            with st.expander(f"{display_key} ({metric_action_count})"):
                _display_univariate_buttons(
                    group_key, reasons, app, method=method, group_type=group_type
                )
        else:
            _display_univariate_buttons(
                group_key, reasons, app, method=method, group_type=group_type
            )


def _display_univariate_buttons(
    group_key, reasons, app, method=None, group_type="Customer"
):
    num_columns = 3
    columns = st.columns(num_columns)
    for idx, metric_action in enumerate(reasons):
        col = columns[idx % num_columns]
        metric = metric_action.split("-")[0]
        action = metric_action.split("-")[1]
        key = f"{group_key}_{metric}_{action}"
        if method is not None:
            key = f"{group_key}_{method}_{metric}_{action}"
        with col:
            if st.button(
                f"{metric} - {action}",
                key=key,
            ):
                st.session_state.application = app
                st.session_state.metric = metric
                st.session_state.action = action
                if group_type == "Time":
                    st.session_state.group_by = "Date"
                    st.session_state.time_to_highlight = group_key
                else:
                    st.session_state.customer = "All"
                    st.session_state.group_by = "CustomerName"
                    st.session_state.customer_to_highlight = group_key
                st.switch_page("pages/1_Data_Visualization.py")


def normalize_and_reduce_data(stats):
    idx = "Date" if st.session_state.outlier_group_type == "Time" else "CustomerName"
    pivot = stats.pivot_table(index=idx, columns=["Metric", "Action"], values="mean")
    pivot_filled = pivot.fillna(0)
    scaler = StandardScaler()
    pivot_scaled = scaler.fit_transform(pivot_filled)
    pivot_scaled_df = pd.DataFrame(
        pivot_scaled, index=pivot_filled.index, columns=pivot_filled.columns
    )
    reduced_df = reduce_data_pca(pivot_scaled_df, n_components=2)
    return reduced_df


def visualize_multivariate_outliers(outliers_sorted, annotate=False):
    outlier_names = [outlier.Outlier for outlier in outliers_sorted]
    reduced_df = normalize_and_reduce_data(st.session_state.stats)
    reduced_df = reduced_df.copy()
    reduced_df["Outlier"] = reduced_df.index.isin(outlier_names)
    reduced_df = reduced_df.rename(
        columns={reduced_df.columns[0]: "PC1", reduced_df.columns[1]: "PC2"}
    )

    # Determine the correct index column name based on grouping type
    index_col = (
        "Date" if st.session_state.outlier_group_type == "Time" else "CustomerName"
    )

    # Reset index to make it a column and rename appropriately
    reduced_df = reduced_df.reset_index()
    reduced_df = reduced_df.rename(columns={reduced_df.columns[0]: index_col})

    chart = (
        alt.Chart(reduced_df)
        .mark_circle(size=60)
        .encode(
            x="PC1",
            y="PC2",
            color=alt.condition("datum.Outlier", alt.value("red"), alt.value("blue")),
            tooltip=[index_col, "PC1", "PC2", "Outlier"],
        )
        .properties(width=600, height=400)
    )
    st.altair_chart(chart, use_container_width=True)


def display_multivariate_outliers(outliers_sorted):
    """Display multivariate outliers as difference values grouped by customer."""
    group_type = st.session_state.get("outlier_group_type", "Customer")

    group_type_display = "CustomerName" if group_type == "Customer" else "Date"
    st.text(
        f"Out of {len(st.session_state.stats.groupby(group_type_display).count())} customers, {len(outliers_sorted)} are considered outliers by your current settings."
    )
    visualize_multivariate_outliers(outliers_sorted)
    for record in outliers_sorted:
        group_name = getattr(record, "Outlier", None)
        if group_name is None:
            group_name = getattr(record, "CustomerName", None)
        display_key = str(group_name)
        if group_type == "Time":
            try:
                display_key = parse_date_range(str(group_name))
            except Exception:
                display_key = str(group_name)
        dif = record.Reason
        try:
            dif_val = float(dif)
            st.markdown(
                f"**{display_key}**: Difference between allowed and actual values: `{dif_val:.4f}`"
            )
        except Exception:
            st.markdown(f"**{display_key}**: {dif}")


def display_intersection_outliers(outliers, app):
    outliers_sorted = sorted(
        outliers,
        key=lambda r: len(r.Reason.split("; ")) if isinstance(r.Reason, str) else 0,
        reverse=True,
    )
    group_type = st.session_state.get("outlier_group_type", "Customer")
    for record in outliers_sorted:
        group_name = getattr(record, "Outlier", None)
        if group_name is None:
            group_name = getattr(record, "CustomerName", None)
        display_key = str(group_name)
        if group_type == "Time":
            try:
                display_key = parse_date_range(str(group_name))
            except Exception:
                display_key = str(group_name)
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
        method_count = len(method_to_explanations)
        with st.expander(f"{display_key} ({method_count})"):
            for method, details in method_to_explanations.items():
                st.markdown(f"### {method}")
                method_mode = OUTLIER_METHODS.get(method, {}).get("mode", "univariate")
                if method_mode == "univariate":
                    group_to_reasons = {display_key: details}
                    display_univariate_outliers(
                        group_to_reasons, app, expander=False, method=method
                    )
                elif method_mode == "multivariate":

                    class DummyRecord:
                        def __init__(self, Outlier, Reason):
                            self.Outlier = Outlier
                            self.Reason = Reason

                    outliers_sorted_method = [
                        DummyRecord(display_key, d) for d in details
                    ]
                    display_multivariate_outliers(outliers_sorted_method)
                else:
                    st.markdown(f"### {method}")
                    for detail in details:
                        st.markdown(f"- {detail}")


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

        group_to_reasons = defaultdict(list)
        for record in outliers:
            group_to_reasons[getattr(record, "Outlier", None)].append(record.Reason)
        display_univariate_outliers(group_to_reasons, app)
    elif mode == "multivariate":
        outliers_sorted = sorted(outliers, key=lambda r: r.Reason, reverse=True)
        display_multivariate_outliers(outliers_sorted)
    elif mode == "intersection":
        display_intersection_outliers(outliers, app)
    else:
        st.error(
            "Unsupported method for outlier detection. Please select a valid method."
        )
