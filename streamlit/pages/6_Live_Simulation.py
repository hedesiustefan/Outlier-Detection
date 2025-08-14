import sqlite3
import os
import sys

# Disable PyTorch features that conflict with Streamlit
os.environ["TORCH_DISABLE_CUDA_MEMORY_CACHING"] = "1"
os.environ["PYTORCH_DISABLE_WARNINGS"] = "1"

# Suppress PyTorch warnings that conflict with Streamlit
import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="torch")
warnings.filterwarnings("ignore", category=RuntimeWarning, module="torch")

import altair as alt
import pandas as pd

import streamlit as st
from streamlit_autorefresh import st_autorefresh

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src"))
)
from emtp_anomaly_utils.constants import (OUTLIER_DETECTION_METHODS,
                                          OUTLIER_METHODS,
                                          METRICS_LIST)
from emtp_anomaly_utils.outlier_detection_methods import detect_outliers

st.set_page_config(page_title="🟢 Live Simulation", layout="wide")
st.title("🟢 Live Simulation")

# --- Data type selection (must come first!) ---
data_type_options = ["prod", "demo"]
default_data_type = (
    data_type_options.index(st.session_state.data_type)
    if "data_type" in st.session_state
    and st.session_state.data_type in data_type_options
    else 0
)

# Ensure data_type is initialized before use
if "data_type" not in st.session_state:
    st.session_state.data_type = "prod"  # or "demo" as your default

DB_PATH = f"db/{st.session_state.data_type}_data.db"

# ------------------ HELPERS ------------------

@st.cache_data
def get_applications(DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';",
        conn,
    )
    conn.close()
    return sorted(df["name"].tolist())

@st.cache_data
def get_time_range(app, DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(
        f"SELECT MIN(TimeRange) as min_time, MAX(TimeRange) as max_time FROM `{app}`",
        conn,
    )
    conn.close()
    min_time = int(df["min_time"].iloc[0].split("-")[0])
    max_time = int(df["max_time"].iloc[0].split("-")[1])
    return min_time, max_time

@st.cache_data
def get_customers(app, DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(f"SELECT DISTINCT CustomerName FROM `{app}`", conn)
    conn.close()
    return sorted(df["CustomerName"].dropna().tolist())

@st.cache_data
def get_actions(app, DB_PATH, customer=None):
    conn = sqlite3.connect(DB_PATH)
    if customer and customer != "All":
        df = pd.read_sql(
            f"SELECT DISTINCT Action FROM `{app}` WHERE CustomerName = ?",
            conn,
            params=(customer,),
        )
    else:
        df = pd.read_sql(f"SELECT DISTINCT Action FROM `{app}`", conn)
    conn.close()
    return sorted(df["Action"].dropna().tolist())

@st.cache_data
def load_grouped_data(
    app,
    metric,
    group_by,
    DB_PATH,
    customer=None,
    action=None,
    group=None,
    time_range=None,
):
    conn = sqlite3.connect(DB_PATH)
    query = f"SELECT {group_by}, SUM(CAST({metric} AS REAL)) AS metric_sum FROM `{app}` WHERE 1=1"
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
    if time_range:
        start_time, end_time = time_range
        query += " AND CAST(SUBSTR(TimeRange, 1, INSTR(TimeRange, '-')-1) AS INTEGER) >= ? AND CAST(SUBSTR(TimeRange, INSTR(TimeRange, '-')+1) AS INTEGER) <= ?"
        params.extend([start_time, end_time])
    query += f" GROUP BY {group_by} ORDER BY {group_by}"
    df = pd.read_sql(query, conn, params=params)
    conn.close()
    return df.rename(columns={"metric_sum": metric})

def parse_date_range(date_range):
    start_ms, end_ms = map(int, date_range.split("-"))
    end_date = pd.to_datetime(end_ms, unit="ms").strftime("%Y-%m-%d")
    return end_date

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

def detect_outliers_for_plot(stats_data, method, hyperparameters, app):
    """Detect outliers for the plot visualization"""
    if method == "autoencoder":
        hyperparameters = dict(hyperparameters)
        hyperparameters["app_name"] = app
        hyperparameters["data_type"] = st.session_state.data_type
    outliers = detect_outliers(stats_data, method, hyperparameters)
    return outliers

def get_minimum_days_required(method):
    """Get the minimum number of days required for reliable outlier detection."""
    minimum_requirements = {
        "z-score": 5,
        "iqr": 7,
        "centroid_distance": 10,
        "isolation_forest": 5,
        "svm": 5,
        "autoencoder": 15,
        "mahalanobis": 5
    }
    return minimum_requirements.get(method, 5)

def check_data_sufficiency(data_count, method, detection_method, outlier_params=None):
    """Check if there's sufficient data for outlier detection and return warnings."""
    warnings = []
    
    # For intersection method, check the maximum minimum days required
    if method == "intersection" and outlier_params and "hyperparameters" in outlier_params:
        selected_methods = outlier_params["hyperparameters"].keys()
        min_days_list = [get_minimum_days_required(m) for m in selected_methods]
        min_required = max(min_days_list) if min_days_list else 5
    else:
        min_required = get_minimum_days_required(method)
    
    if detection_method == "Sliding Window":
        # For sliding window, we need at least the minimum days in each window
        if data_count < min_required:
            # Don't show warning, just return insufficient data flag
            return warnings, False  # (warnings, has_sufficient_data)
    elif detection_method == "Entire Dataset (Historical)":
        # For historical, we need the minimum days in the historical dataset
        if data_count < min_required:
            # Don't show warning, just return insufficient data flag
            return warnings, False  # (warnings, has_sufficient_data)
    elif detection_method == "Entire Dataset (Complete)":
        # For complete dataset, we need the minimum days in the complete dataset
        if data_count < min_required:
            # Don't show warning, just return insufficient data flag
            return warnings, False  # (warnings, has_sufficient_data)
    
    return warnings, True  # (warnings, has_sufficient_data)

# ------------------ UI ------------------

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
if "group_by" not in st.session_state:
    st.session_state.group_by = "TimeRange"
if "customer_to_highlight" not in st.session_state:
    st.session_state.customer_to_highlight = ""
if "sort_order" not in st.session_state:
    st.session_state.sort_order = "Time"
if "simulation_running" not in st.session_state:
    st.session_state.simulation_running = False
if "simulation_days_added" not in st.session_state:
    st.session_state.simulation_days_added = 0
if "last_update_time" not in st.session_state:
    st.session_state.last_update_time = None
if "window_size" not in st.session_state:
    st.session_state.window_size = 7

# Fixed values for this page
st.session_state.group_by = "TimeRange"
st.session_state.sort_order = "Time"

with st.sidebar:
    st.sidebar.header("Data Filters")
    # Data type selection should be first in the sidebar
    data_type_options = ["prod", "demo"]
    default_data_type = (
        data_type_options.index(st.session_state.data_type)
        if "data_type" in st.session_state
        and st.session_state.data_type in data_type_options
        else 0
    )
    st.session_state.data_type = st.selectbox(
        "💾 Select Data Type", data_type_options, index=default_data_type, key="data_type_selectbox"
    )

    # Application selection
    apps = get_applications(DB_PATH)
    app = st.selectbox(
        "📦 Select Application",
        [""] + apps,
        index=([""] + apps).index(st.session_state.application)
        if st.session_state.application in ([""] + apps)
        else 0,
    )
    if app:
        st.session_state.application = app

        # Simulation controls (instead of date range)
        min_time, max_time = get_time_range(app, DB_PATH)
        min_date = pd.to_datetime(min_time, unit="ms")
        max_date = pd.to_datetime(max_time, unit="ms")
        total_days = len(pd.date_range(min_date, max_date, freq='D'))
        days_to_remove = st.slider(
            "Days to remove from end",
            min_value=0,
            max_value=total_days - 1,
            value=min(30, total_days - 1),
            help="Number of days to remove from the end for simulation"
        )
        # Add a slider for simulation speed (seconds per day)
        simulation_interval = st.slider(
            "Seconds per simulated day",
            min_value=1,
            max_value=30,
            value=2,
            help="How many seconds to wait before adding the next day to the simulation"
        )
        col1, col2 = st.columns(2)
        with col1:
            if st.button("▶️ Start Simulation", disabled=st.session_state.simulation_running):
                st.session_state.simulation_running = True
                st.session_state.simulation_days_added = 0
                st.session_state.last_update_time = None
                st.session_state["alerted_outlier_days"] = set()  # Reset outlier alerts for new simulation
                if hasattr(st, "experimental_rerun"):
                    st.experimental_rerun()
                elif hasattr(st, "_rerun"):
                    st._rerun()
        with col2:
            if st.button("⏹️ Stop Simulation", disabled=not st.session_state.simulation_running):
                st.session_state.simulation_running = False
                st.session_state.simulation_days_added = 0
                st.session_state.last_update_time = None
                if hasattr(st, "experimental_rerun"):
                    st.experimental_rerun()
                elif hasattr(st, "_rerun"):
                    st._rerun()
        st.sidebar.write(f"Simulation running: {st.session_state.simulation_running}")
        st.sidebar.write(f"Days added: {st.session_state.simulation_days_added}")
        simulation_end_date = max_date - pd.Timedelta(days=days_to_remove)
        simulation_start_date = min_date
        if st.session_state.simulation_running:
            simulation_end_date = simulation_end_date + pd.Timedelta(days=st.session_state.simulation_days_added)
        start_ms = int(pd.Timestamp(simulation_start_date).timestamp() * 1000)
        end_ms = int(pd.Timestamp(simulation_end_date).timestamp() * 1000)
        st.session_state.time_range = (start_ms, end_ms)
        if st.session_state.simulation_running:
            count = st_autorefresh(interval=simulation_interval * 1000, key="live_simulation_autorefresh")
            import time
            current_time = time.time()
            if st.session_state.last_update_time is None:
                st.session_state.last_update_time = current_time
            if current_time - st.session_state.last_update_time >= simulation_interval - 0.5:
                st.session_state.simulation_days_added += 1
                st.session_state.last_update_time = current_time
                if hasattr(st, "experimental_rerun"):
                    st.experimental_rerun()
                elif hasattr(st, "_rerun"):
                    st._rerun()
        # Customer filter
        customers = get_customers(app, DB_PATH)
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
        # Action filter
        actions = get_actions(app, DB_PATH, customer)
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
        # Metric filter
        metrics = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
        metric = st.selectbox(
            "📏 Select Metric", metrics, index=metrics.index(st.session_state.metric)
        )
        st.session_state.metric = metric

    # Outlier Detection Section
    show_outliers = st.checkbox("Show Outliers", value=False, help="Enable outlier detection and highlight outliers in red")
    if show_outliers:
        # Add outlier detection method choice
        outlier_detection_method = st.radio(
            "Outlier Detection Method",
            ["Sliding Window", "Entire Dataset (Historical)", "Entire Dataset (Complete)"],
            index=0,
            help="Choose the approach: Sliding Window uses local context, Historical uses data up to simulation day, Complete uses all available data."
        )
        
        # Add sliding window size option (only show if sliding window is selected)
        if outlier_detection_method == "Sliding Window":
            window_size = st.slider(
                "Sliding Window Size (days)",
                min_value=3,
                max_value=30,
                value=st.session_state.window_size,
                help="Number of days to include in the sliding window for outlier detection. A larger window provides more context but may miss recent trends."
            )
            st.session_state.window_size = window_size # Update session state
        
        selected_method = st.selectbox(
            "Select Outlier Detection Method",
            OUTLIER_DETECTION_METHODS,
            index=0,
            help="Choose the statistical or machine learning method to detect outliers. Note: Multivariate methods (autoencoder, mahalanobis) require multiple actions or metrics."
        )
        method_info = OUTLIER_METHODS[selected_method]
        
        if selected_method == "intersection":
            selectable_methods = [m for m in OUTLIER_DETECTION_METHODS if m != "intersection"]
            selected_methods = st.multiselect(
                "Select Methods for Intersection",
                selectable_methods,
                default=["z-score", "autoencoder"],
                help="Select two or more detection methods. Only data points flagged as outliers by all selected methods will be shown."
            )
            method_params = {}
            for method in selected_methods:
                m_info = OUTLIER_METHODS[method]
                method_params[method] = get_hyperparameters_sidebar(
                    method, m_info, prefix="intersection_"
                )
            outlier_params = {"method": "intersection", "hyperparameters": method_params}
        else:
            hyperparameters = get_hyperparameters_sidebar(selected_method, method_info)
            outlier_params = {
                "method": selected_method,
                "hyperparameters": hyperparameters,
            }
        
        # Add data sufficiency information
        if show_outliers:
            st.sidebar.markdown("---")
            st.sidebar.subheader("📊 Data Requirements")
            
            if selected_method == "intersection":
                # For intersection, check all selected methods
                selected_methods = outlier_params["hyperparameters"].keys()
                min_days_list = [get_minimum_days_required(method) for method in selected_methods]
                max_min_days = max(min_days_list) if min_days_list else 5
                
                st.sidebar.info(f"**Intersection method** needs **{max_min_days} days** (maximum of all selected methods) for reliable outlier detection.")
                
                # Show requirements for each selected method
                with st.sidebar.expander("📋 Selected Methods Requirements"):
                    for method in selected_methods:
                        min_days = get_minimum_days_required(method)
                        st.markdown(f"• **{method}**: {min_days} days")
                    st.markdown(f"**→ Using maximum: {max_min_days} days**")
            else:
                min_days = get_minimum_days_required(selected_method)
                st.sidebar.info(f"**{selected_method}** typically needs **{min_days} days** of data for reliable outlier detection.")
            
            # Show recommendations based on detection method
            if outlier_detection_method == "Sliding Window":
                if selected_method == "intersection":
                    st.sidebar.warning(f"💡 **Recommendation**: Use a window size of at least {max_min_days} days for reliable detection.")
                else:
                    st.sidebar.warning(f"💡 **Recommendation**: Use a window size of at least {min_days} days for reliable detection.")
            elif outlier_detection_method == "Entire Dataset (Historical)":
                st.sidebar.info("💡 **Historical approach**: Outliers are detected based on data available up to each simulation day.")
            elif outlier_detection_method == "Entire Dataset (Complete)":
                st.sidebar.info("💡 **Complete dataset approach**: Uses all available data for comprehensive outlier detection.")
            
            # Show data requirements for all methods
            with st.sidebar.expander("📋 All Methods Data Requirements"):
                requirements = {
                    "z-score": 5,
                    "iqr": 7,
                    "centroid_distance": 10,
                    "isolation_forest": 5,
                    "svm": 5,
                    "autoencoder": 15,
                    "mahalanobis": 5
                }
                
                st.markdown("**Minimum days needed for reliable detection:**")
                for method, days in requirements.items():
                    if method == selected_method:
                        st.markdown(f"**• {method}**: {days} days ⭐ (selected)")
                    else:
                        st.markdown(f"• {method}: {days} days")
    else:
        outlier_params = None

# ------------------ UI: Data Type Selection ------------------

# ------------------ HELPERS ------------------

def get_db_path():
    data_type = st.session_state.get("data_type", "prod")
    # group_by is always TimeRange for this page
    return f"db/{data_type}_stats_time.db"

# Sidebar filters remain in the sidebar
# Main plot and analysis are shown in the main area

if st.session_state.application:
    group = st.session_state.group
    customer = st.session_state.customer
    action = st.session_state.action
    metric = st.session_state.metric
    group_by = "TimeRange"  # Fixed
    sort_order = "Time"      # Fixed
    with st.spinner("Loading data..."):
        grouped = load_grouped_data(
            st.session_state.application,
            metric,
            group_by,
            DB_PATH,
            customer=customer,
            action=action,
            group=group,
            time_range=st.session_state.time_range,
        )

    if not grouped.empty:
        grouped["TimeRange"] = grouped["TimeRange"].apply(parse_date_range)
        grouped["sort_key"] = grouped["TimeRange"].apply(lambda x: x.split(" to ")[0])
        grouped = grouped.sort_values(by="sort_key")
        grouped = grouped.drop(columns=["sort_key"])

        # Detect outliers if enabled
        outlier_days = set()
        if show_outliers and st.session_state.application:
            # For customer-specific data, load directly from the raw database
            # since the by_customer stats files don't have TimeRange information
            if customer != "All":
                # Load raw data from database and aggregate it for outlier detection
                conn = sqlite3.connect(DB_PATH)
                query = f"SELECT TimeRange, SUM(CAST({metric} AS REAL)) AS metric_sum FROM `{app}` WHERE CustomerName = ?"
                params = [customer]
                if action != "All":
                    query += " AND Action = ?"
                    params.append(action)
                if st.session_state.time_range:
                    start_time, end_time = st.session_state.time_range
                    query += " AND CAST(SUBSTR(TimeRange, 1, INSTR(TimeRange, '-')-1) AS INTEGER) >= ? AND CAST(SUBSTR(TimeRange, INSTR(TimeRange, '-')+1) AS INTEGER) <= ?"
                    params.extend([start_time, end_time])
                query += " GROUP BY TimeRange ORDER BY TimeRange"
                stats_data = pd.read_sql(query, conn, params=params)
                conn.close()
                if not stats_data.empty:
                    stats_data = stats_data.rename(columns={"metric_sum": "mean"})
                    # Add required columns for compatibility with outlier detection
                    stats_data["Action"] = action if action != "All" else "All"
                    stats_data["Metric"] = metric
            else:
                # For "All" customers, use the pre-aggregated by_time stats
                data_dir = f"data/{st.session_state.data_type}_data_stats"
                stats_file = os.path.join(data_dir, "by_time", f"{app}.csv")
                if os.path.exists(stats_file):
                    stats_data = pd.read_csv(stats_file)
                    if action != "All":
                        stats_data = stats_data[stats_data["Action"] == action]
                    stats_data = stats_data[stats_data["Metric"] == metric]
                else:
                    stats_data = pd.DataFrame()

            # Only proceed if TimeRange is present
            if not stats_data.empty and "TimeRange" in stats_data.columns:
                stats_data = stats_data.copy()
                stats_data["ParsedTime"] = stats_data["TimeRange"].apply(parse_date_range)
                # Convert ParsedTime to datetime for windowing
                stats_data["ParsedTime_dt"] = pd.to_datetime(stats_data["ParsedTime"])
                simulation_days = grouped["TimeRange"].tolist()
                outlier_days = set()
                
                # Validate data for the selected outlier detection method
                method_info = OUTLIER_METHODS[outlier_params["method"]]
                is_multivariate = method_info.get("mode") == "multivariate"
                
                # For multivariate methods, check if we have sufficient feature diversity
                if is_multivariate:
                    unique_actions = stats_data["Action"].nunique()
                    unique_metrics = stats_data["Metric"].nunique()
                    feature_count = unique_actions * unique_metrics
                    
                    if feature_count < 2:
                        st.warning(f"⚠️ {outlier_params['method']} requires multiple features (metrics/actions) but only {feature_count} feature(s) available. Try selecting 'All' actions or using a univariate method like z-score or IQR.")
                        outlier_days = set()
                        continue_outlier_detection = False
                    else:
                        continue_outlier_detection = True
                else:
                    continue_outlier_detection = True
                
                if not continue_outlier_detection:
                    outlier_days = set()
                elif outlier_detection_method == "Entire Dataset (Historical)":
                    # Use data up to each simulation day for outlier detection
                    for day in simulation_days:
                        day_dt = pd.to_datetime(day)
                        # Filter data to only include historical data up to this day
                        historical_data = stats_data[stats_data["ParsedTime_dt"] <= day_dt]
                        if not historical_data.empty:
                            # Check data sufficiency
                            data_count = len(historical_data)
                            warnings, has_sufficient_data = check_data_sufficiency(data_count, outlier_params["method"], outlier_detection_method, outlier_params)
                            if warnings:
                                st.warning(warnings[0])
                            
                            if has_sufficient_data:
                                try:
                                    outliers = detect_outliers(historical_data, outlier_params["method"], outlier_params["hyperparameters"])
                                    for outlier in outliers:
                                        if hasattr(outlier, "Outlier") and parse_date_range(str(outlier.Outlier)) == day:
                                            outlier_days.add(day)
                                except Exception as e:
                                    st.error(f"Outlier detection failed for {day}: {str(e)}. Try using a different method or parameters.")
                elif outlier_detection_method == "Entire Dataset (Complete)":
                    # Use the full dataset for outlier detection
                    # Check data sufficiency
                    data_count = len(stats_data)
                    warnings, has_sufficient_data = check_data_sufficiency(data_count, outlier_params["method"], outlier_detection_method, outlier_params)
                    if warnings:
                        st.warning(warnings[0])
                    
                    if has_sufficient_data:
                        try:
                            outliers = detect_outliers(stats_data, outlier_params["method"], outlier_params["hyperparameters"])
                            for outlier in outliers:
                                if hasattr(outlier, "Outlier"):
                                    outlier_day = parse_date_range(str(outlier.Outlier))
                                    if outlier_day in simulation_days:
                                        outlier_days.add(outlier_day)
                        except Exception as e:
                            st.error(f"Outlier detection failed: {str(e)}. Try using a different method or parameters.")
                else:
                    # Use sliding window approach
                    for day in simulation_days:
                        day_dt = pd.to_datetime(day)
                        window_start = day_dt - pd.Timedelta(days=window_size-1)
                        subset = stats_data[(stats_data["ParsedTime_dt"] >= window_start) & (stats_data["ParsedTime_dt"] <= day_dt)]
                        if not subset.empty:
                            # Check data sufficiency for sliding window
                            data_count = len(subset)
                            warnings, has_sufficient_data = check_data_sufficiency(data_count, outlier_params["method"], outlier_detection_method, outlier_params)
                            if warnings:
                                st.warning(warnings[0])
                            
                            if has_sufficient_data:
                                try:
                                    outliers = detect_outliers(subset, outlier_params["method"], outlier_params["hyperparameters"])
                                    for outlier in outliers:
                                        if hasattr(outlier, "Outlier") and parse_date_range(str(outlier.Outlier)) == day:
                                            outlier_days.add(day)
                                except Exception as e:
                                    st.error(f"Outlier detection failed for {day}: {str(e)}. Try using a different method or parameters.")
            else:
                outlier_days = set()
        else:
            outlier_days = set()

        # --- Outlier popup alert logic ---
        # Track which outlier days have already been alerted
        if "alerted_outlier_days" not in st.session_state:
            st.session_state["alerted_outlier_days"] = set()
        # Find the most recent day in the simulation
        if len(grouped) > 0:
            latest_day = grouped["TimeRange"].iloc[-1]
            # If the latest day is an outlier and hasn't been alerted, show a popup
            if latest_day in outlier_days and latest_day not in st.session_state["alerted_outlier_days"]:
                st.toast(f"🚨 Outlier detected: {latest_day} is recognized as an outlier!", icon="🚨")
                st.session_state["alerted_outlier_days"].add(latest_day)

        def highlight_func(x):
            # Check if this date is an outlier
            if x in outlier_days:
                return "Outlier"
            # Check if this date should be highlighted
            highlight_val = st.session_state.get("time_to_highlight", None)
            if highlight_val:
                try:
                    highlight_str = parse_date_range(str(highlight_val))
                    if x == highlight_str:
                        return "Highlighted"
                except Exception:
                    pass
            return "Normal"
        
        grouped["Highlight"] = grouped["TimeRange"].apply(highlight_func)

        # --- MAIN PAGE: Show the plot and analysis ---
        st.subheader(f"{metric} over Time")
        chart = (
            alt.Chart(grouped)
            .mark_bar()
            .encode(
                x=alt.X(
                    "TimeRange", title="TimeRange", sort=None
                ),
                y=alt.Y(metric, title=metric),
                color=alt.Color(
                    "Highlight:N",
                    scale=alt.Scale(domain=["Outlier", "Highlighted", "Normal"],
                                    range=["red", "orange", "steelblue"]),
                    legend=None
                ),
                tooltip=["TimeRange", metric, "Highlight"],
            )
            .properties(width="container", height=400)
        )
        st.altair_chart(chart, use_container_width=True)

        # Show outlier information if outliers are detected
        if show_outliers and outlier_days:
            st.subheader("🔍 Detected Outliers")
            outlier_df = grouped[grouped["TimeRange"].isin(outlier_days)]
            st.dataframe(
                outlier_df[["TimeRange", metric]], 
                hide_index=True, 
                use_container_width=True
            )
    else:
        st.warning("No data available for selected filters.") 