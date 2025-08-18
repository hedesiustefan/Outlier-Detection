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
print(
    f"[{datetime.now().strftime('%H:%M:%S')}] Starting database client initialization..."
)
start_time = time.time()

if st.session_state.data_type == "prod":
    DB_PATH = "db/prod_data.db"
else:
    DB_PATH = "db/demo_data.db"

db_client = db_client.SqliteDbClient(DB_PATH)

end_time = time.time()
print(
    f"[{datetime.now().strftime('%H:%M:%S')}] Database client initialization completed in {end_time - start_time:.2f}s"
)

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
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Getting applications...")
    start_time = time.time()
    apps = db_client.get_applications()
    end_time = time.time()
    print(
        f"[{datetime.now().strftime('%H:%M:%S')}] Got {len(apps)} applications in {end_time - start_time:.2f}s"
    )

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
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Getting groups for app: {app}..."
        )
        start_time = time.time()
        groups = db_client.get_groups(app)
        end_time = time.time()
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Got {len(groups)} groups in {end_time - start_time:.2f}s"
        )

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

        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Getting date range for app: {app}..."
        )
        start_time = time.time()
        st.session_state.min_date_str, st.session_state.max_date_str = (
            db_client.get_min_max_date(app)
        )
        # Parse 'dd-mm-yyyy' to datetime
        st.session_state.min_date = datetime.strptime(
            st.session_state.min_date_str, "%d-%m-%Y"
        )
        st.session_state.max_date = datetime.strptime(
            st.session_state.max_date_str, "%d-%m-%Y"
        )
        end_time = time.time()
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Got date range ({st.session_state.min_date_str} to {st.session_state.max_date_str}) in {end_time - start_time:.2f}s"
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

        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Getting customers for app: {app}..."
        )
        start_time = time.time()
        customers = db_client.get_customers(app)
        end_time = time.time()
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Got {len(customers)} customers in {end_time - start_time:.2f}s"
        )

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
    # Convert time_range from timestamps to date strings if needed
    time_range_for_db = None
    if st.session_state.time_range:
        start_ms, end_ms = st.session_state.time_range
        start_date = datetime.fromtimestamp(start_ms / 1000).strftime("%d-%m-%Y")
        end_date = datetime.fromtimestamp(end_ms / 1000).strftime("%d-%m-%Y")
        time_range_for_db = (start_date, end_date)

    # Data loading with simple timing
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Starting data loading...")
    start_time = time.time()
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
    end_time = time.time()
    print(
        f"[{datetime.now().strftime('%H:%M:%S')}] Data loading completed in {end_time - start_time:.2f}s. Loaded {len(grouped)} rows."
    )

    if not grouped.is_empty():
        # Data processing with simple timing
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Starting data sorting and highlighting..."
        )
        start_time = time.time()

        # Sort the data based on the selected sort order
        if group_by == "Date" and st.session_state.sort_order == "Time Order":
            grouped = (
                grouped.with_columns(
                    pl.col("Date")
                    .str.strptime(pl.Date, "%d-%m-%Y")
                    .alias("Date_parsed")
                )
                .sort("Date_parsed")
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

        end_time = time.time()
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Data sorting and highlighting completed in {end_time - start_time:.2f}s"
        )

        # Chart creation with simple timing
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Creating chart...")
        start_time = time.time()

        # Create an Altair chart to highlight the selected customer
        chart = (
            alt.Chart(grouped.to_pandas())
            .mark_bar()
            .encode(
                x=alt.X(group_by, title=group_by, sort=None),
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

        end_time = time.time()
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Chart creation completed in {end_time - start_time:.2f}s"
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

        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Processing top/bottom analysis..."
        )
        start_time = time.time()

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

            chart = (
                alt.Chart(grouped.to_pandas())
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

        end_time = time.time()
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Top/bottom analysis completed in {end_time - start_time:.2f}s"
        )

        print(f"[{datetime.now().strftime('%H:%M:%S')}] Rendering chart...")
        start_time = time.time()
        st.altair_chart(chart, use_container_width=True)
        end_time = time.time()
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Chart rendering completed in {end_time - start_time:.2f}s"
        )

        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Formatting and displaying table..."
        )
        start_time = time.time()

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

        end_time = time.time()
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] Table formatting and display completed in {end_time - start_time:.2f}s"
        )

        if st.checkbox("🔍 Show raw grouped data"):
            st.dataframe(grouped)

else:
    st.warning("No data available for selected filters.")
