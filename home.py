import streamlit as st
import pandas as pd
import sqlite3
import json
import os
import re
from src.ssh_utils import fetch_remote_db

demo_app_list = [
    "supplier-os-client",
    "supplier-os-hub",
    "landing-page",
    "double-materiality-assessment",
    "corporate-sustainability-reporting-directive",
    "carbon-border-adjustment-mechanism",
    "corporate-carbon-footprint",
    "cross-application",
    "eu-deforestation-regulation",
    "eu-taxonomy",
    "field-service-os",
    "tpd",
    "traceability",
    "product-compliance-browser",
]

prod_app_list = [
    "BrandOS",
    "Data-Hub",
    "DigitalRoadSigns",
    "Last-Mile-Distribution",
    "bat-support",
    "bat_support",
    "carbon-border-adjustment-mechanism",
    "clearing",
    "cmms",
    "cmms-starter-test",
    "corporate-carbon-footprint",
    "corporate-sustainability-reporting-directive",
    "cross-application",
    "double-materiality-assessment",
    "eu-deforestation-regulation",
    "eu-taxonomy",
    "field-service-os",
    "field-service-os-ecc",
    "field-service-os-sa",
    "fso-n-gew",
    "fso-n-grz",
    "fso-n-gwh",
    "fso-n-nar",
    "fso-n-sbh",
    "fso-n-sho",
    "fso-n-smh",
    "fso-n-swh",
    "fso-n-vis",
    "fso-s-ems",
    "fso-s-hen",
    "fso-s-sng",
    "fso-s-then",
    "landing-page",
    "launcher",
    "product-compliance-browser",
    "satellite-plotanalysis",
    "supplier-os-canda-public-complaint",
    "supplier-os-client",
    "supplier-os-hub",
    "supplier-os-static-content",
    "tpd",
    "tpd-admin",
    "tpd-deployment-test",
    "tpd-go-tool",
    "tpd-pipelines-test",
    "tpd-template",
    "tpd-test",
]

# Merge and deduplicate
app_list = list(dict.fromkeys(demo_app_list + prod_app_list))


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
    rows = [
        {
            "CustomerID": customer_id,
            "CustomerName": customer_name,
            "TimeRange": time_range,
            "Action": action,
            "Group": group,
            **metrics,
        }
        for customer_id, stats in usage_data.items()
        for usage_stat in stats["Usage_Stats"]
        for time_range, actions in usage_stat.items()
        for action, metrics in actions.items()
    ]
    return pd.DataFrame(rows)


def append_to_database(df, application, data_type, db_path=None):
    if db_path is None:
        db_path = f"db/{data_type}_data.db"

    conn = sqlite3.connect(db_path)

    key_cols = ["CustomerID", "TimeRange", "Action"]
    existing_query = f"""
        SELECT CustomerID, TimeRange, Action FROM `{application}`
    """

    try:
        existing_df = pd.read_sql(existing_query, conn)
    except Exception:
        # Table doesn't exist yet → insert all data
        df.to_sql(application, conn, if_exists="append", index=False)
        conn.close()
        st.success(f"✅ Inserted all {len(df)} rows (new table created).")
        return True  # Indicates new data was added

    # Merge to detect new rows
    merged = df.merge(existing_df, on=key_cols, how="left", indicator=True)
    new_rows = merged[merged["_merge"] == "left_only"].drop(columns=["_merge"])

    if not new_rows.empty:
        new_rows.to_sql(application, conn, if_exists="append", index=False)
        st.success(f"✅ Uploaded {len(new_rows)} new row(s) to '{application}' table.")
        if len(new_rows) < len(df):
            st.warning(f"⚠️ {len(df) - len(new_rows)} duplicate row(s) were skipped.")
        conn.close()
        return True
    else:
        st.info("ℹ️ All rows already exist in the database. No new data was added.")
        conn.close()
        return False


def detect_data_type(filename):
    # Check if the filename contains the prod data pattern (CustomerId/)
    if "~" in filename:
        return "prod"
    # Check if the filename contains the demo data pattern (CustomerId without /)
    elif "CustomerId" in filename:
        return "demo"
    else:
        return None


def extract_customer_name(filename, data_type):
    for application in app_list:
        if application in filename:
            try:
                if data_type == "demo":
                    # Demo data format: Usage_Data_2024_CustomerIdalnatura-eu-deforestation-regulation.json
                    return (
                        filename.split("CustomerId")[1]
                        .split(application)[0]
                        .rsplit("-", 1)[0]
                    )
                else:
                    # Prod data format: Usage_Data_2024_CustomerId/alnatura~eu-deforestation-regulation.json
                    return filename.split("CustomerId:")[1].split("~")[0]
            except:
                return "Unknown"
    return "Unknown"


def extract_application_name(filename, data_type):
    # For demo: Usage_Data_2024_CustomerIdalnatura-eu-deforestation-regulation.json
    # For prod: Usage_Data_2024_CustomerId/alnatura~eu-deforestation-regulation.json
    if data_type == "demo":
        # Find the app name as the last part after the last '-' and before '.json'
        base = filename.split("CustomerId")[-1]
        if base.endswith(".json"):
            base = base[:-5]
        if "-" in base:
            return base.split("-")[-1]
        return base
    elif data_type == "prod":
        # Find the app name after the '~' and before '.json'
        if "~" in filename:
            app = filename.split("~")[-1]
            if app.endswith(".json"):
                app = app[:-5]
            return app
        return "Unknown"
    return "Unknown"


# Streamlit page config
st.set_page_config(page_title="EMTP Osapiens Dashboard", page_icon="📊", layout="wide")

st.title("🕵🍃 EMTP Osapiens Outlier Detection 🇷🇴🇩🇪")

st.markdown(
    """
### 📄 Page Overview

- **📊 Data Visualization**  
  Visualize the usage data, grouped either by **Customers** or by **Time Range**.

- **🔎 Outlier Detection**  
  Detect outliers using **Z-Score** or **IQR** methods.

- **🔬 Deep Analysis**  
  Dive deeper into the data with extended statistics and a more detailed view of outlier detection results.

- **👥 Group Management**  
  Manage and organize data entries into groups, with options for both individual and bulk group assignments.

- **📖 Data Description**  
  Find explanations for the technical terms used in the usage data.
"""
)

# Add re-fetch database button to the top right corner of the home page

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_PROD_DB = os.path.join(PROJECT_ROOT, os.getenv("LOCAL_PROD_DB", "db/prod.db"))
LOCAL_DEMO_DB = os.path.join(PROJECT_ROOT, os.getenv("LOCAL_DEMO_DB", "db/demo.db"))
REMOTE_PROD_DB = os.getenv("REMOTE_PROD_DB")
REMOTE_DEMO_DB = os.getenv("REMOTE_DEMO_DB")
SSH_HOST = os.getenv("SSH_HOST")
SSH_USER = os.getenv("SSH_USER")
SSH_PASSWORD = os.getenv("SSH_PASSWORD")

col_left, col_right = st.columns([8, 1])
with col_right:
    if st.button("🔄 Re-fetch Database"):
        data_type = st.session_state.get("data_type", "prod")
        if data_type == "prod":
            fetch_remote_db(
                REMOTE_PROD_DB,
                LOCAL_PROD_DB,
                SSH_HOST,
                SSH_USER,
                ssh_password=SSH_PASSWORD,
            )
        else:
            fetch_remote_db(
                REMOTE_DEMO_DB,
                LOCAL_DEMO_DB,
                SSH_HOST,
                SSH_USER,
                ssh_password=SSH_PASSWORD,
            )
        st.success("Database re-fetched!")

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

    if data_type is None:
        st.error(
            "❌ Could not determine data type from filename. Please ensure the file follows the correct naming convention."
        )
    else:
        st.info(f"📊 Detected data type: {data_type.upper()}")
        application = extract_application_name(filename, data_type)
        st.info(f"📦 Detected application: {application}")

        # Add group selection
        group = st.number_input(
            "Select Group (default: 0)", min_value=0, value=0, step=1
        )

        if st.button("Process and Import"):
            try:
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

            except Exception as e:
                st.error(f"❌ Error processing file: {e}")

# Visualization button after import
if st.session_state.import_done:
    st.markdown("---")
    st.info("🎯 Ready to explore your data!")

    if st.button("📊 Show Visualization"):
        st.session_state["application"] = st.session_state.selected_app
        st.session_state["customer"] = st.session_state.customer_name
        st.session_state["action"] = "All"
        st.session_state["metric"] = "CallCount"
        st.session_state["group_by"] = "TimeRange"
        st.switch_page("pages/1_Data_Visualization.py")
