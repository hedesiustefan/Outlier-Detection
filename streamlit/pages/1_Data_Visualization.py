import time
from datetime import datetime

import altair as alt
import polars as pl

import streamlit as st
from emtp_anomaly_utils import db_client
from emtp_anomaly_utils.constants import ACTIONS_LIST

st.set_page_config(page_title="📊 Data Visualization", layout="wide")
st.title("📊 Data Visualization")

# ------------------ UI: Data Type Selection ------------------

with st.sidebar:
    st.sidebar.header("Data Filters")
    data_type_options = ["prod", "demo"]
    default_data_type = (
        data_type_options.index(st.session_state.data_type)
        if "data_type" in st.session_state
        and st.session_state.data_type in data_type_options
        else 0
    )
    st.session_state.data_type = st.selectbox(
        "💾 Select Data Type", data_type_options, index=default_data_type
    )

# ------------------ DATABASE CLIENT ------------------
# Removed completion time logging
if st.session_state.data_type == "prod":
    DB_PATH = "db/prod_data.db"
else:
    DB_PATH = "db/demo_data.db"

db_client = db_client.SqliteDbClient(DB_PATH)

# ------------------ UI ------------------

# Initialize session state for selectbox defaults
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
    st.session_state.group_by = "CustomerName"
if "customer_to_highlight" not in st.session_state:
    st.session_state.customer_to_highlight = ""
if "sort_order" not in st.session_state:
    st.session_state.sort_order = "Alphabetical"

with st.sidebar:
    apps = db_client.get_applications()

    # Use session state application as default if available
    default_app_index = 0
    if st.session_state.application and st.session_state.application in apps:
        default_app_index = apps.index(st.session_state.application) + 1  # +1 because of empty string at index 0

    app = st.selectbox(
        "📦 Select Application",
        [""] + apps,
        index=default_app_index,
        key="app_selector"
    )

    # Only reset dependent values if the app actually changed AND we're not coming from another page with preset values
    if app:
        # Check if this is a "natural" app change (user selected different app) vs coming from outlier detection
        is_coming_from_outlier_detection = (
            st.session_state.get("metric") is not None and
            st.session_state.get("action") is not None and
            st.session_state.get("customer_to_highlight", "") != ""
        )

        if app != st.session_state.get("application", "") and not is_coming_from_outlier_detection:
            st.session_state.application = app
            # Reset dependent session state values when app changes
            st.session_state.group = "All"
            st.session_state.customer = "All"
            st.session_state.action = "All"
            st.session_state.time_range = None
            st.session_state.customer_to_highlight = ""
        else:
            st.session_state.application = app
    else:
        st.session_state.application = ""

    if st.session_state.application:
        # Use get_groups for the selected application
        groups = db_client.get_groups(st.session_state.application)

        # Use session state group as default
        default_group_index = 0
        if st.session_state.group in (["All"] + [str(g) for g in groups]):
            default_group_index = (["All"] + [str(g) for g in groups]).index(st.session_state.group)

        group = st.selectbox(
            "🏷️ Select Group",
            ["All"] + [str(g) for g in groups],
            index=default_group_index,
            key="group_selector"
        )
        st.session_state.group = group

        st.session_state.min_date_str, st.session_state.max_date_str = (
            db_client.get_min_max_date(st.session_state.application)
        )
        # Parse 'yyyy-mm-dd' to datetime
        st.session_state.min_date = datetime.strptime(
            st.session_state.min_date_str, "%Y-%m-%d"
        )
        st.session_state.max_date = datetime.strptime(
            st.session_state.max_date_str, "%Y-%m-%d"
        )

        time_range = st.date_input(
            "📅 Select Date Range",
            value=(st.session_state.min_date, st.session_state.max_date),
            min_value=st.session_state.min_date,
            max_value=st.session_state.max_date,
            help="Select a date range to filter the data",
        )

        if len(time_range) == 2:
            start_date, end_date = time_range
            start_ms = int(
                datetime.combine(start_date, datetime.min.time()).timestamp() * 1000
            )
            end_ms = int(
                datetime.combine(end_date, datetime.min.time()).timestamp() * 1000
            )
            st.session_state.time_range = (start_ms, end_ms)
        else:
            st.session_state.time_range = None

        # Removed completion time logging
        customers = db_client.get_customers(st.session_state.application)

        # Use session state customer as default
        default_customer_index = 0
        if st.session_state.customer in (["All"] + customers):
            default_customer_index = (["All"] + customers).index(st.session_state.customer)

        customer = st.selectbox(
            "👤 Select Customer",
            ["All"] + customers,
            index=default_customer_index,
            key="customer_selector"
        )
        st.session_state.customer = customer

        actions = ACTIONS_LIST

        # Use session state action as default
        default_action_index = 0
        if st.session_state.action in (["All"] + actions):
            default_action_index = (["All"] + actions).index(st.session_state.action)

        action = st.selectbox(
            "⚙️ Select Action",
            ["All"] + actions,
            index=default_action_index,
            key="action_selector"
        )
        st.session_state.action = action

        metrics = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]

        # Use session state metric as default
        default_metric_index = 0
        if st.session_state.metric in metrics:
            default_metric_index = metrics.index(st.session_state.metric)

        metric = st.selectbox(
            "📐 Select Metric",
            metrics,
            index=default_metric_index,
            key="metric_selector"
        )
        st.session_state.metric = metric

        group_by_options = ["CustomerName", "Date"]

        # Use session state group_by as default
        default_group_by_index = 0
        if st.session_state.group_by in group_by_options:
            default_group_by_index = group_by_options.index(st.session_state.group_by)

        group_by = st.selectbox(
            "🧩 Group By",
            group_by_options,
            index=default_group_by_index,
            key="group_by_selector"
        )
        st.session_state.group_by = group_by

        # Update sort order options based on group_by
        sort_options = ["Alphabetical", "Ascending Values", "Descending Values"]
        if group_by == "Date":
            sort_options = ["Time Order", "Ascending Values", "Descending Values"]
            if st.session_state.sort_order not in sort_options:
                st.session_state.sort_order = "Time Order"
        else:
            if st.session_state.sort_order not in sort_options:
                st.session_state.sort_order = "Alphabetical"

        # Use session state sort_order as default
        default_sort_order_index = 0
        if st.session_state.sort_order in sort_options:
            default_sort_order_index = sort_options.index(st.session_state.sort_order)

        sort_order = st.selectbox(
            "📊 Sort Order",
            sort_options,
            index=default_sort_order_index,
            key="sort_order_selector"
        )
        st.session_state.sort_order = sort_order

if app:
    # Convert time_range from timestamps to date strings if needed
    time_range_for_db = None
    if st.session_state.time_range:
        start_ms, end_ms = st.session_state.time_range
        start_date = datetime.fromtimestamp(start_ms / 1000).strftime("%Y-%m-%d")
        end_date = datetime.fromtimestamp(end_ms / 1000).strftime("%Y-%m-%d")
        time_range_for_db = (start_date, end_date)

    # Data loading
    with st.spinner("Loading data..."):
        if group_by in ["CustomerName", "Date"]:
            grouped = db_client.load_data(
                app=app,
                metric=metric,
                group_by=group_by,
                customer=customer,
                action=action,
                group=group,
                time_range=time_range_for_db,
            )
        else:
            print("ERROR: Group by must be either CustomerName or Date")
            grouped = pl.DataFrame()

    if not grouped.is_empty():
        # Data processing
        # Sort the data based on the selected sort order
        if group_by == "Date" and st.session_state.sort_order == "Time Order":
            grouped = (
                grouped.with_columns(
                    pl.col("Date")
                    .str.strptime(pl.Date, "%Y-%m-%d")
                    .alias("Date_parsed")
                )
                .sort("Date_parsed")
                .with_columns(
                    pl.col("Date_parsed")
                    .dt.strftime("%Y-%m-%d")
                    .alias("Date")
                )
                .drop("Date_parsed")
            )
        elif st.session_state.sort_order == "Alphabetical":
            grouped = grouped.sort(group_by)
        elif st.session_state.sort_order == "Ascending Values":
            grouped = grouped.sort(metric)
        else:  # Descending Values
            grouped = grouped.sort(metric, descending=True)

        # Add a column to indicate whether the customer or time should be highlighted
        def highlight_func(x):
            if group_by == "Date":
                highlight_val = st.session_state.get("time_to_highlight", None)
                if highlight_val:
                    # Try to parse and compare as date string
                    try:
                        highlight_str = highlight_val.strftime()
                        if x == highlight_str:
                            return "Highlighted"
                    except Exception:
                        pass
            else:
                if x == st.session_state.get("customer_to_highlight", ""):
                    return "Highlighted"
            return "Normal"

        grouped = grouped.with_columns(
            pl.col(group_by)
            .map_elements(highlight_func, return_dtype=pl.String)
            .alias("Highlight")
        )

        # Chart creation

        # Create an Altair chart to highlight the selected customer
        # For Date grouping with Time Order, preserve the chronological order
        if group_by == "Date" and st.session_state.sort_order == "Time Order":
            x_encoding = alt.X(group_by, title=group_by, sort=list(grouped[group_by]))
        else:
            x_encoding = alt.X(group_by, title=group_by, sort=None)

        chart = (
            alt.Chart(grouped.to_pandas())
            .mark_bar()
            .encode(
                x=x_encoding,
                y=alt.Y(metric, title=metric),
                color=alt.condition(
                    alt.datum.Highlight == "Highlighted",
                    alt.value("orange"),  # Highlight-Farbe (z. B. orange)
                    alt.value("steelblue"),  # Standard-Farbe
                ),
                tooltip=[group_by, metric],
            )
            .properties(width="container", height=400)
        )

        # Add top/bottom section
        st.subheader("📈 Top/Bottom Analysis")
        col1, col2 = st.columns(2)
        with col1:
            n_items = st.number_input(
                "Number of items to show", min_value=1, max_value=50, value=10
            )
        with col2:
            show_highest = st.radio(
                "Show", ["Highest Values", "Lowest Values"], index=0
            )

        # Get top/bottom items
        if group_by in ["CustomerName", "Date"]:
            sorted_df = grouped.sort(
                metric, descending=(show_highest == "Highest Values")
            )
            top_items = sorted_df.head(n_items)

            highlight_checkbox = st.checkbox("🔴 Highlight Top/Bottom in Chart")
            if highlight_checkbox:
                formatted_top_items = top_items.clone()
                highlight_items = set(formatted_top_items[group_by].to_list())
                grouped = grouped.with_columns(
                    pl.col(group_by)
                    .map_elements(
                        lambda x: "Highlighted" if x in highlight_items else "Normal",
                        return_dtype=pl.String,
                    )
                    .alias("Highlight")
                )
            else:
                grouped = grouped.with_columns(pl.lit("Normal").alias("Highlight"))

            # Apply the same x-axis encoding logic for consistency
            if group_by == "Date" and st.session_state.sort_order == "Time Order":
                x_encoding = alt.X(group_by, title=group_by, sort=list(grouped[group_by]))
            else:
                x_encoding = alt.X(group_by, title=group_by, sort=None)

            chart = (
                alt.Chart(grouped.to_pandas())
                .mark_bar()
                .encode(
                    x=x_encoding,
                    y=alt.Y(metric, title=metric),
                    color=alt.Color(
                        "Highlight:N",
                        scale=alt.Scale(
                            domain=["Highlighted", "Normal"], range=["red", "steelblue"]
                        ),
                    ),
                    tooltip=[group_by, metric],
                )
                .properties(width="container", height=400)
            )

        # Chart rendering
        st.altair_chart(chart, use_container_width=True)

        # Format the metric values for better readability
        if metric in ["ExecutionTime", "ObjectSize"]:
            top_items = top_items.with_columns(
                pl.col(metric).map_elements(
                    lambda x: f"{x:,.2f}", return_dtype=pl.String
                )
            )
        else:
            top_items = top_items.with_columns(
                pl.col(metric).map_elements(lambda x: f"{x:,}", return_dtype=pl.String)
            )

        # Display the table with appropriate title
        table_title = (
            "Top/Bottom Days" if group_by == "Date" else "Top/Bottom Customers"
        )
        st.markdown(f"**{table_title}**")
        st.dataframe(
            top_items.select([group_by, metric]),
            hide_index=True,
            use_container_width=True,
        )

        if st.checkbox("🔍 Show raw grouped data"):
            st.dataframe(grouped)

else:
    st.warning("No data available for selected filters.")
