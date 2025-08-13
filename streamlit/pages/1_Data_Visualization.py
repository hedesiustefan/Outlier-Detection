import sqlite3

import altair as alt
import pandas as pd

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
if st.session_state.data_type == "prod":
    DB_PATH = "db/prod_data.db"
else:
    DB_PATH = "db/demo_data.db"

db_client = db_client.SqliteDbClient(DB_PATH)


def parse_date_range(date_range):
    start_ms, end_ms = map(int, date_range.split("-"))
    end_date = pd.to_datetime(end_ms, unit="ms").strftime("%Y-%m-%d")
    return end_date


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
    app = st.selectbox(
        "📦 Select Application",
        [""] + apps,
        index=(
            ([""] + apps).index(st.session_state.application)
            if st.session_state.application in ([""] + apps)
            else 0
        ),
    )

    if app:
        st.session_state.application = app

        # Use get_groups for the selected application
        groups = db_client.get_groups(app)
        group = st.selectbox(
            "🏷️ Select Group",
            ["All"] + [str(g) for g in groups],
            index=(
                (["All"] + [str(g) for g in groups]).index(st.session_state.group)
                if st.session_state.group in (["All"] + [str(g) for g in groups])
                else 0
            ),
        )
        st.session_state.group = group

        st.session_state.min_date_str, st.session_state.max_date_str = (
            db_client.get_min_max_date(app)
        )
        # Parse 'dd-mm-yyyy' to pandas Timestamp
        st.session_state.min_date = pd.to_datetime(
            st.session_state.min_date_str, format="%d-%m-%Y"
        )
        st.session_state.max_date = pd.to_datetime(
            st.session_state.max_date_str, format="%d-%m-%Y"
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
            start_ms = int(pd.Timestamp(start_date).timestamp() * 1000)
            end_ms = int(pd.Timestamp(end_date).timestamp() * 1000)
            st.session_state.time_range = (start_ms, end_ms)
        else:
            st.session_state.time_range = None

        customers = db_client.get_customers(app)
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

        actions = ACTIONS_LIST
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

        metrics = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
        metric = st.selectbox(
            "📐 Select Metric", metrics, index=metrics.index(st.session_state.metric)
        )
        st.session_state.metric = metric

        group_by = st.selectbox(
            "🧩 Group By",
            ["CustomerName", "Date"],
            index=["CustomerName", "Date"].index(st.session_state.group_by),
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

        sort_order = st.selectbox(
            "📊 Sort Order",
            sort_options,
            index=sort_options.index(st.session_state.sort_order),
        )
        st.session_state.sort_order = sort_order

if app:
    with st.spinner("Loading data..."):
        if group_by in ["CustomerName", "Date"]:
            grouped = db_client.load_grouped_data(
                app=app,
                metric=metric,
                group_by=group_by,
                customer=customer,
                action=action,
                group=group,
                time_range=(
                    st.session_state.min_date_str,
                    st.session_state.max_date_str,
                ),
            )
        else:
            print("ERROR: Group by must be either CustomerName or Date")
            grouped = pd.DataFrame()

    if not grouped.empty:
        # Sort the data based on the selected sort order
        if group_by == "Date" and st.session_state.sort_order == "Time Order":
            grouped = grouped.sort_values(by="Date")
        elif st.session_state.sort_order == "Alphabetical":
            grouped = grouped.sort_values(by=group_by)
        elif st.session_state.sort_order == "Ascending Values":
            grouped = grouped.sort_values(by=metric)
        else:  # Descending Values
            grouped = grouped.sort_values(by=metric, ascending=False)

        # Add a column to indicate whether the customer or time should be highlighted
        def highlight_func(x):
            if group_by == "Date":
                highlight_val = st.session_state.get("time_to_highlight", None)
                if highlight_val:
                    # Try to parse and compare as date string
                    try:
                        highlight_str = parse_date_range(str(highlight_val))
                        if x == highlight_str:
                            return "Highlighted"
                    except Exception:
                        pass
            else:
                if x == st.session_state.get("customer_to_highlight", ""):
                    return "Highlighted"
            return "Normal"

        grouped["Highlight"] = grouped[group_by].apply(highlight_func)

    # Create an Altair chart to highlight the selected customer
    chart = (
        alt.Chart(grouped)
        .mark_bar()
        .encode(
            x=alt.X(group_by, title=group_by, sort=None),
            y=alt.Y(metric, title=metric),
            color=alt.condition(
                alt.datum.Highlight == "Highlighted",
                alt.value("orange"),  # Highlight-Farbe (z. B. orange)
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
        show_highest = st.radio("Show", ["Highest Values", "Lowest Values"], index=0)

    # Get top/bottom items
    if group_by in ["CustomerName", "Date"]:
        sorted_df = grouped.sort_values(
            by=metric, ascending=(show_highest == "Lowest Values")
        )
        top_items = sorted_df.head(n_items)

        highlight_checkbox = st.checkbox("🔴 Highlight Top/Bottom in Chart")
        if highlight_checkbox:
            formatted_top_items = top_items.copy()
            if group_by == "Date":
                formatted_top_items[group_by] = formatted_top_items[group_by].apply(
                    parse_date_range
                )
            highlight_items = set(formatted_top_items[group_by])
            grouped["Highlight"] = grouped[group_by].apply(
                lambda x: "Highlighted" if x in highlight_items else "Normal"
            )
        else:
            grouped["Highlight"] = "Normal"

        chart = (
            alt.Chart(grouped)
            .mark_bar()
            .encode(
                x=alt.X(group_by, title=group_by, sort=None),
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

        st.altair_chart(chart, use_container_width=True)

        # Format the metric values for better readability
        if metric in ["ExecutionTime", "ObjectSize"]:
            top_items[metric] = top_items[metric].apply(lambda x: f"{x:,.2f}")
        else:
            top_items[metric] = top_items[metric].apply(lambda x: f"{x:,}")

        # Display the table with appropriate title
        table_title = (
            "Top/Bottom Days" if group_by == "Date" else "Top/Bottom Customers"
        )
        st.markdown(f"**{table_title}**")
        st.dataframe(
            top_items[[group_by, metric]], hide_index=True, use_container_width=True
        )

    if st.checkbox("🔍 Show raw grouped data"):
        st.dataframe(grouped)
else:
    st.warning("No data available for selected filters.")
