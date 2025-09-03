import json
import os
import re
import sys

import pandas as pd

import streamlit as st

# Add src to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))
from emtp_anomaly_utils.db_client import SqliteDbClient
from emtp_anomaly_utils.preprocessing_steps.group_data_by_application import \
    GroupDataByApplication

# Create a helper instance to reuse methods from GroupDataByApplication
group_processor = GroupDataByApplication()

demo_db_path = "db/demo_data.db"
demo_db_client = SqliteDbClient(demo_db_path)

prod_db_path = "db/prod_data.db"
prod_db_client = SqliteDbClient(prod_db_path)

demo_app_list = demo_db_client.get_applications()
prod_app_list = prod_db_client.get_applications()

app_list = demo_app_list + prod_app_list


def parse_prod_data(content):
    # Step 1: Replace = with :
    content = content.replace("=", ":")
    # Step 2: Quote all property names (including those with spaces)
    # This regex finds property names (words or words with spaces) before a colon
    content = re.sub(
        r"([\{,]\s*)([A-Za-z0-9_ ]+)(?=\s*:)",
        lambda m: f'{m.group(1)}"{m.group(2).strip()}"',
        content,
    )
    # Step 3: Quote all unquoted string values (optional, numbers can stay unquoted)
    # Step 4: Quote all time range keys (numbers with dash)
    content = re.sub(
        r"([\{,]\s*)((?:\d+-\d+))(?=\s*:)",
        lambda m: f'{m.group(1)}"{m.group(2)}"',
        content,
    )
    # Step 5: Ensure Usage_Stats is quoted
    content = content.replace("Usage_Stats:", '"Usage_Stats":')
    # Step 6: Remove any trailing commas before closing braces/brackets
    content = re.sub(r",([\s\n]*[}\]])", r"\1", content)
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        st.error(f"Error parsing prod data: {str(e)}")
        st.error("Raw content for debugging:")
        st.code(content)
        raise


def flatten_usage_data(usage_data, customer_name, group=0):
    """
    Enhanced flatten_usage_data using the optimized method from GroupDataByApplication.
    """
    # Use the optimized flattening method from GroupDataByApplication
    rows = group_processor._flatten_usage_data_optimized(usage_data, customer_name)

    # Add the group column and convert TimeRange to proper Date format
    for row in rows:
        row["Group"] = group
        # Convert TimeRange to Date in DD-MM-YYYY format using the helper method
        if "TimeRange" in row:
            row["Date"] = group_processor._ms_range_to_date(row.pop("TimeRange"))

    df = pd.DataFrame(rows)

    # Remove CustomerID column to match existing database schema
    if "CustomerID" in df.columns:
        df = df.drop("CustomerID", axis=1)

    # Ensure the DataFrame columns are in the correct order for database insertion
    # The database expects: id (auto-increment), CustomerName, Date, Action, CallCount, ExecutionTime, ObjectCount, ObjectSize, Group
    column_order = [
        "CustomerName",
        "Date",
        "Action",
        "CallCount",
        "ExecutionTime",
        "ObjectCount",
        "ObjectSize",
        "Group",
    ]
    df = df.reindex(columns=[col for col in column_order if col in df.columns])

    return df


def append_to_database(df, application, data_type, db_path=None):
    if db_path is None:
        db_path = f"db/{data_type}_data.db"

    db_client = SqliteDbClient(db_path)
    # Update key columns to match the existing database schema (Date instead of TimeRange)
    key_cols = ["CustomerName", "Date", "Action"]

    try:
        existing_df = db_client.get_keys(application, key_cols)

        # Check if we actually got data back
        if existing_df.is_empty() or len(existing_df.columns) == 0:
            # No existing data - insert all data
            st.info(f"No existing data found for {application}, inserting all data")
            db_client.insert_data(df, application)
            st.success(f"✅ Inserted all {len(df)} rows (new table created).")
            return True

        # Convert Polars DataFrame to Pandas for merging
        existing_df_pandas = existing_df.to_pandas()

        # Debug: Check what columns we actually have
        st.write("Debug - DataFrame columns:", df.columns.tolist())
        st.write("Debug - Existing DB columns:", existing_df_pandas.columns.tolist())

    except Exception as e:
        # Table doesn't exist yet or other error → insert all data
        st.info(f"Creating new table for {application} (error: {str(e)})")
        db_client.insert_data(df, application)
        st.success(f"✅ Inserted all {len(df)} rows (new table created).")
        return True  # Indicates new data was added

    # Merge to detect new rows - only use columns that exist in both DataFrames
    common_cols = [
        col for col in key_cols if col in df.columns and col in existing_df_pandas.columns
    ]

    if not common_cols:
        st.error(
            f"No common columns found between new data and existing data. New columns: {df.columns.tolist()}, Existing columns: {existing_df_pandas.columns.tolist()}"
        )
        st.info("Inserting all data as new since no common merge keys found")
        db_client.insert_data(df, application)
        st.success(f"✅ Inserted all {len(df)} rows.")
        return True

    merged = df.merge(existing_df_pandas, on=common_cols, how="left", indicator=True)
    new_rows = merged[merged["_merge"] == "left_only"].drop(columns=["_merge"])

    if not new_rows.empty:
        db_client.insert_data(new_rows, application)
        st.success(f"✅ Uploaded {len(new_rows)} new row(s) to '{application}' table.")
        if len(new_rows) < len(df):
            st.warning(f"⚠️ {len(df) - len(new_rows)} duplicate row(s) were skipped.")
        return True
    else:
        st.info("ℹ️ All rows already exist in the database. No new data was added.")
        return False


def detect_data_type(filename: str) -> str:
    """Detects the data type for the given file name. Returns either 'prod' or 'demo'.
    Raises an Exception if the filename does not correspond to prod or demo.
    """
    if "~" in filename:
        return "prod"
    elif "CustomerId" in filename:
        return "demo"
    else:
        raise Exception(f"Unknown file type: {filename}")


def extract_customer_name(filename, data_type):
    """
    Enhanced customer name extraction using the robust method from GroupDataByApplication.
    """
    # First, find the application that matches the filename
    for application in app_list:
        if application in filename:
            # Use the more robust extraction method from GroupDataByApplication
            return group_processor._extract_customer_name(
                filename, application, data_type
            )

    # Fallback to "Unknown" if no application matches
    return "Unknown"


def extract_application_name(filename, data_type):
    """
    Enhanced application name extraction using cached method from GroupDataByApplication.
    """
    # Use the cached application matching method from GroupDataByApplication
    apps_tuple = tuple(app_list)  # Convert to tuple for caching compatibility
    return group_processor._get_app_from_filename(filename, apps_tuple)


# Streamlit page config
st.set_page_config(page_title="EMTP Osapiens Dashboard", page_icon="📊", layout="wide")

st.title("🕵🍃 EMTP Osapiens Outlier Detection 🇷🇴🇩🇪")

st.markdown(
    """
### 📄 Page Overview

- **📊 Data Visualization**  
  Visualize the usage data, grouped either by **Customers** or by **Time Range**.

- **🔎 Outlier Detection**  
  Detect outliers using **Z-Score**, **IQR**, or other statistical methods with visual analysis.

- **📖 Data Description**  
  Find explanations for the technical terms used in the usage data.

- **🔬 Deep Analysis**  
  Dive deeper into the data with extended statistics and detailed outlier detection analysis.

- **👥 Group Management**  
  Manage and organize data entries into groups, with options for both individual and bulk group assignments.

- **🟢 Live Simulation**  
  Real-time outlier detection with auto-refreshing charts and immediate visual anomaly indicators.
"""
)

# Upload JSON file
st.subheader("📥 Import Customer Usage JSON")
uploaded_file = st.file_uploader("Upload JSON File", type="json")

if "import_done" not in st.session_state:
    st.session_state.import_done = False
if "import_params" not in st.session_state:
    st.session_state.import_params = {}

if uploaded_file is not None:
    filename = uploaded_file.name
    data_type = detect_data_type(filename)

    st.info(f"📊 Detected data type: {data_type.upper()}")
    application = extract_application_name(filename, data_type)
    st.info(f"📦 Detected application: {application}")

    # Add group selection
    group = st.number_input("Select Group (default: 0)", min_value=0, value=0, step=1)

    if st.button("Process and Import"):
        customer_name = extract_customer_name(filename, data_type)

        # Read file content
        content = uploaded_file.getvalue().decode("utf-8")

        # Parse data based on type
        if data_type == "prod":
            usage_data = parse_prod_data(content)
        else:
            usage_data = json.loads(content)

        df = flatten_usage_data(usage_data, customer_name, group)
        imported = append_to_database(df, application, data_type)
        if imported:
            st.success(
                f"✅ Successfully imported data into '{application}' table for customer '{customer_name}' with group {group}."
            )
        st.dataframe(df.head())

        # Store parameters for visualization
        st.session_state.customer_name = customer_name
        st.session_state.selected_app = application
        st.session_state.data_type = data_type
        st.session_state.import_done = True

# Visualization button after import
if st.session_state.import_done:
    st.markdown("---")
    st.info("🎯 Ready to explore your data!")

    if st.button("📊 Show Visualization"):
        st.session_state["application"] = st.session_state.selected_app
        st.session_state["customer"] = st.session_state.customer_name
        st.session_state["action"] = "All"
        st.session_state["metric"] = "CallCount"
        st.session_state["group_by"] = "Date"
        st.switch_page("pages/1_Data_Visualization.py")
