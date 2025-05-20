import streamlit as st
import sqlite3
import pandas as pd
import altair as alt
import os
from dotenv import load_dotenv
from src.ssh_utils import fetch_remote_db

st.set_page_config(page_title="📊 Data Visualization", layout="wide")
st.title("📊 Data Visualization")

# Load environment variables
load_dotenv()

SSH_HOST = os.getenv("SSH_HOST")
SSH_USER = os.getenv("SSH_USER")
SSH_PASSWORD = os.getenv("SSH_PASSWORD")
REMOTE_PROD_DB = os.getenv("REMOTE_PROD_DB")
REMOTE_DEMO_DB = os.getenv("REMOTE_DEMO_DB")
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_PROD_DB = os.path.join(PROJECT_ROOT, os.getenv("LOCAL_PROD_DB"))
LOCAL_DEMO_DB = os.path.join(PROJECT_ROOT, os.getenv("LOCAL_DEMO_DB"))

# ------------------ UI: Data Type Selection ------------------

with st.sidebar:
    st.sidebar.header("Data Filters")
    data_type = st.selectbox("💾 Select Data Type", ["prod", "demo"], index=0)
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

# ------------------ CACHED HELPERS ------------------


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
def get_groups(app, DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(f"SELECT DISTINCT `Group` FROM `{app}` ORDER BY `Group`", conn)
    conn.close()
    return sorted(df["Group"].tolist())


@st.cache_data
def load_filtered_data(
    app, DB_PATH, customer=None, action=None, group=None, time_range=None
):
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
    if time_range:
        start_time, end_time = time_range
        query += " AND CAST(SUBSTR(TimeRange, 1, INSTR(TimeRange, '-')-1) AS INTEGER) >= ? AND CAST(SUBSTR(TimeRange, INSTR(TimeRange, '-')+1) AS INTEGER) <= ?"
        params.extend([start_time, end_time])
    df = pd.read_sql(query, conn, params=params)
    conn.close()
    return df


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
    try:
        start_ms, end_ms = map(int, date_range.split("-"))
        start_date = pd.to_datetime(start_ms, unit="ms").strftime("%Y-%m-%d")
        end_date = pd.to_datetime(end_ms, unit="ms").strftime("%Y-%m-%d")
        return f"{start_date} to {end_date}"
    except:
        return date_range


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
    # Get all groups from all applications
    conn = sqlite3.connect(DB_PATH)
    all_groups = set()
    for app in get_applications(DB_PATH):
        df = pd.read_sql(f"SELECT DISTINCT `Group` FROM `{app}` ORDER BY `Group`", conn)
        all_groups.update(df["Group"].tolist())
    conn.close()
    groups = sorted(list(all_groups))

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

    apps = get_applications(DB_PATH)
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

        # Add time range filter
        min_time, max_time = get_time_range(app, DB_PATH)
        min_date = pd.to_datetime(min_time, unit="ms")
        max_date = pd.to_datetime(max_time, unit="ms")

        time_range = st.date_input(
            "📅 Select Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            help="Select a date range to filter the data",
        )

        if len(time_range) == 2:
            start_date, end_date = time_range
            start_ms = int(pd.Timestamp(start_date).timestamp() * 1000)
            end_ms = int(pd.Timestamp(end_date).timestamp() * 1000)
            st.session_state.time_range = (start_ms, end_ms)
        else:
            st.session_state.time_range = None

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

        metrics = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
        metric = st.selectbox(
            "📐 Select Metric", metrics, index=metrics.index(st.session_state.metric)
        )
        st.session_state.metric = metric

        group_by = st.selectbox(
            "🧩 Group By",
            ["CustomerName", "TimeRange"],
            index=["CustomerName", "TimeRange"].index(st.session_state.group_by),
        )
        st.session_state.group_by = group_by

        # Update sort order options based on group_by
        sort_options = ["Alphabetical", "Ascending Values", "Descending Values"]
        if group_by == "TimeRange":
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
        if group_by in ["CustomerName", "TimeRange"]:
            grouped = load_grouped_data(
                app,
                metric,
                group_by,
                DB_PATH,
                customer,
                action,
                group,
                st.session_state.time_range,
            )
        else:
            grouped = pd.DataFrame()

    if not grouped.empty:
        # Optional: Format time range for x-axis
        if group_by == "TimeRange":
            grouped["TimeRange"] = grouped["TimeRange"].apply(parse_date_range)

        # Sort the data based on the selected sort order
        if group_by == "TimeRange" and st.session_state.sort_order == "Time Order":
            # For TimeRange, extract the start date and sort by it
            grouped["sort_key"] = grouped["TimeRange"].apply(
                lambda x: x.split(" to ")[0]
            )
            grouped = grouped.sort_values(by="sort_key")
            grouped = grouped.drop(columns=["sort_key"])
        elif st.session_state.sort_order == "Alphabetical":
            grouped = grouped.sort_values(by=group_by)
        elif st.session_state.sort_order == "Ascending Values":
            grouped = grouped.sort_values(by=metric)
        else:  # Descending Values
            grouped = grouped.sort_values(by=metric, ascending=False)

        # Add a column to indicate whether the customer should be highlighted
        grouped["Highlight"] = grouped[group_by].apply(
            lambda x: (
                "Highlighted"
                if x == st.session_state.customer_to_highlight
                else "Normal"
            )
        )

        # Create an Altair chart to highlight the selected customer
        chart = (
            alt.Chart(grouped)
            .mark_bar()
            .encode(
                x=alt.X(
                    group_by, title=group_by, sort=None
                ),  # Disable Altair's default sorting
                y=alt.Y(metric, title=metric),
                color=alt.condition(
                    alt.datum.Highlight == "Highlighted",
                    alt.value("red"),  # Highlighted color
                    alt.value("steelblue"),  # Default color
                ),
                tooltip=[group_by, metric],
            )
            .properties(width="container", height=400)
        )

        st.altair_chart(chart, use_container_width=True)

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
        if group_by in ["CustomerName", "TimeRange"]:
            sorted_df = grouped.sort_values(
                by=metric, ascending=(show_highest == "Lowest Values")
            )
            top_items = sorted_df.head(n_items)

            # Format the metric values for better readability
            if metric in ["ExecutionTime", "ObjectSize"]:
                top_items[metric] = top_items[metric].apply(lambda x: f"{x:,.2f}")
            else:
                top_items[metric] = top_items[metric].apply(lambda x: f"{x:,}")

            # Display the table with appropriate title
            table_title = (
                "Top/Bottom Days" if group_by == "TimeRange" else "Top/Bottom Customers"
            )
            st.markdown(f"**{table_title}**")
            st.dataframe(
                top_items[[group_by, metric]], hide_index=True, use_container_width=True
            )

        if st.checkbox("🔍 Show raw grouped data"):
            st.dataframe(grouped)
    else:
        st.warning("No data available for selected filters.")
