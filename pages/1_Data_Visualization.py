import streamlit as st
import sqlite3
import pandas as pd

st.set_page_config(page_title="📊 Data Visualization", layout="wide")
st.title("📊 Call Count by Customer, Time or Action")

DB_PATH = "db/app_data.db"

# ------------------ CACHED HELPERS ------------------

@st.cache_data
def get_applications():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';", conn)
    conn.close()
    return sorted(df["name"].tolist())

@st.cache_data
def get_customers(app):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(f"SELECT DISTINCT CustomerName FROM `{app}`", conn)
    conn.close()
    return sorted(df["CustomerName"].dropna().tolist())

@st.cache_data
def get_actions(app, customer=None):
    conn = sqlite3.connect(DB_PATH)
    if customer and customer != "All":
        df = pd.read_sql(f"SELECT DISTINCT Action FROM `{app}` WHERE CustomerName = ?", conn, params=(customer,))
    else:
        df = pd.read_sql(f"SELECT DISTINCT Action FROM `{app}`", conn)
    conn.close()
    return sorted(df["Action"].dropna().tolist())

@st.cache_data
def load_filtered_data(app, customer=None, action=None):
    conn = sqlite3.connect(DB_PATH)
    query = f"SELECT * FROM `{app}` WHERE 1=1"
    params = []
    if customer and customer != "All":
        query += " AND CustomerName = ?"
        params.append(customer)
    if action and action != "All":
        query += " AND Action = ?"
        params.append(action)
    df = pd.read_sql(query, conn, params=params)
    conn.close()
    return df

@st.cache_data
def load_grouped_data(app, metric, group_by, customer=None, action=None):
    conn = sqlite3.connect(DB_PATH)
    query = f"SELECT {group_by}, SUM(CAST({metric} AS REAL)) AS metric_sum FROM `{app}` WHERE 1=1"
    params = []
    if customer and customer != "All":
        query += " AND CustomerName = ?"
        params.append(customer)
    if action and action != "All":
        query += " AND Action = ?"
        params.append(action)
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

apps = get_applications()
app = st.selectbox("📦 Select Application", [""] + apps)

if app:
    customers = get_customers(app)
    customer = st.selectbox("👤 Select Customer", ["All"] + customers)

    actions = get_actions(app, customer)
    action = st.selectbox("⚙️ Select Action", ["All"] + actions)

    metrics = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
    metric = st.selectbox("📐 Select Metric", metrics)

    group_by = st.selectbox("🧩 Group By", ["CustomerName", "TimeRange"])

    with st.spinner("Loading data..."):
        if group_by in ["CustomerName", "TimeRange"]:
            grouped = load_grouped_data(app, metric, group_by, customer, action)
        else:
            grouped = pd.DataFrame()

    if not grouped.empty:
        # Optional: Format time range for x-axis
        if group_by == "TimeRange":
            grouped["TimeRange"] = grouped["TimeRange"].apply(parse_date_range)

        st.bar_chart(grouped.set_index(group_by)[metric], use_container_width=True)

        if st.checkbox("🔍 Show raw grouped data"):
            st.dataframe(grouped)
    else:
        st.warning("No data available for selected filters.")
