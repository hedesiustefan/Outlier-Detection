import streamlit as st
import pandas as pd
import sqlite3
import json
import os

app_list = [
    "supplier-os-client", "supplier-os-hub", "landing-page",
    "double-materiality-assessment", "corporate-sustainability-reporting-directive",
    "carbon-border-adjustment-mechanism", "corporate-carbon-footprint",
    "cross-application", "eu-deforestation-regulation", "eu-taxonomy",
    "field-service-os", "tpd", "traceability", "product-compliance-browser"
]

def flatten_usage_data(usage_data, customer_name):
    rows = [
        {
            "CustomerID": customer_id,
            "CustomerName": customer_name,
            "TimeRange": time_range,
            "Action": action,
            **metrics,
        }
        for customer_id, stats in usage_data.items()
        for usage_stat in stats["Usage_Stats"]
        for time_range, actions in usage_stat.items()
        for action, metrics in actions.items()
    ]
    return pd.DataFrame(rows)

def append_to_database(df, application, db_path="./db/app_data.db"):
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



def extract_customer_name(filename):
    for application in app_list:
        if application in filename:
            try:
                return filename.split("CustomerId")[1].split(application)[0].rsplit("-", 1)[0]
            except:
                return "Unknown"
    return "Unknown"

# Streamlit page config
st.set_page_config(
    page_title="EMTP Osapiens Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("🕵🍃 EMTP Osapiens Outlier Detection 🇷🇴🇩🇪")

st.markdown("""
### 📄 Page Overview

- **📊 Data Visualization**  
  Visualize the usage data, grouped either by **Customers** or by **Time Range**.

- **🔎 Outlier Detection**  
  Detect outliers using **Z-Score** or **IQR** methods.

- **🔬 Deep Analysis**  
  Dive deeper into the data with extended statistics and a more detailed view of outlier detection results.

- **📖 Data Description**  
  Find explanations for the technical terms used in the usage data.
""")


# Upload JSON file
st.subheader("📥 Import Customer Usage JSON")
uploaded_file = st.file_uploader("Upload JSON File", type="json")

if "import_done" not in st.session_state:
    st.session_state.import_done = False
if "import_params" not in st.session_state:
    st.session_state.import_params = {}

if uploaded_file is not None:
    selected_app = st.selectbox("Select Application to assign data to", app_list)

    if st.button("Process and Import"):
        try:
            filename = uploaded_file.name
            customer_name = extract_customer_name(filename)
            usage_data = json.load(uploaded_file)
            df = flatten_usage_data(usage_data, customer_name)
            imported = append_to_database(df, selected_app)
            if imported:
                st.success(f"✅ Successfully imported data into '{selected_app}' table for customer '{customer_name}'.")
            st.dataframe(df.head())

            # # Store parameters for visualization
            st.session_state.customer_name = customer_name
            st.session_state.selected_app = selected_app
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

