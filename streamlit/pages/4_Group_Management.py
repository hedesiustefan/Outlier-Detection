import streamlit as st
import sqlite3
import pandas as pd
import numpy as np
import os
from src.ssh_utils import fetch_remote_db

st.set_page_config(page_title="👥 Group Management", layout="wide")
st.title("👥 Group Management")

# Set project root and local DB paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_PROD_DB = os.path.join(PROJECT_ROOT, os.getenv("LOCAL_PROD_DB", "db/prod.db"))
LOCAL_DEMO_DB = os.path.join(PROJECT_ROOT, os.getenv("LOCAL_DEMO_DB", "db/demo.db"))
REMOTE_PROD_DB = os.getenv("REMOTE_PROD_DB")
REMOTE_DEMO_DB = os.getenv("REMOTE_DEMO_DB")
SSH_HOST = os.getenv("SSH_HOST")
SSH_USER = os.getenv("SSH_USER")
SSH_PASSWORD = os.getenv("SSH_PASSWORD")

# ------------------ SIDEBAR FILTERS ------------------
st.sidebar.header("Data Filters")

# Select data type
data_type = st.sidebar.selectbox("💾 Select Data Type", ["prod", "demo"], index=0)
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


@st.cache_data
def get_applications(DB_PATH):
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';",
            conn,
        )
    return sorted(df["name"].tolist())


@st.cache_data
def get_customers(app, DB_PATH):
    with sqlite3.connect(DB_PATH) as conn:
        df = pd.read_sql(f"SELECT DISTINCT CustomerName FROM `{app}`", conn)
    return sorted(df["CustomerName"].dropna().tolist())


@st.cache_data
def get_actions(app, DB_PATH, customer=None):
    with sqlite3.connect(DB_PATH) as conn:
        if customer and customer != "All":
            df = pd.read_sql(
                f"SELECT DISTINCT Action FROM `{app}` WHERE CustomerName = ?",
                conn,
                params=(customer,),
            )
        else:
            df = pd.read_sql(f"SELECT DISTINCT Action FROM `{app}`", conn)
    return sorted(df["Action"].dropna().tolist())


@st.cache_data
def load_filtered_data(app, DB_PATH, customer=None, action=None):
    with sqlite3.connect(DB_PATH) as conn:
        query = f"SELECT * FROM `{app}` WHERE 1=1"
        params = []
        if customer and customer != "All":
            query += " AND CustomerName = ?"
            params.append(customer)
        if action and action != "All":
            query += " AND Action = ?"
            params.append(action)
        df = pd.read_sql(query, conn, params=params)
    return df


def update_group(app, DB_PATH, row_id, new_group):
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            # First verify the row exists
            cursor.execute(f"SELECT id FROM `{app}` WHERE id = ?", (row_id,))
            if cursor.fetchone():
                cursor.execute(
                    f"UPDATE `{app}` SET `Group` = ? WHERE id = ?",
                    (int(new_group), row_id),
                )
                conn.commit()
    except Exception as e:
        raise Exception(f"Error updating group for row {row_id}: {str(e)}")


def update_multiple_groups(app, DB_PATH, row_ids, new_group):
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            # First verify the rows exist
            placeholders = ",".join("?" * len(row_ids))
            cursor.execute(
                f"SELECT id FROM `{app}` WHERE id IN ({placeholders})", row_ids
            )
            existing_ids = [row[0] for row in cursor.fetchall()]
            if existing_ids:
                cursor.execute(
                    f"UPDATE `{app}` SET `Group` = ? WHERE id IN ({placeholders})",
                    [int(new_group)] + existing_ids,
                )
                conn.commit()
    except Exception as e:
        raise Exception(f"Error updating groups for multiple rows: {str(e)}")


# ------------------ UI ------------------

# Initialize session state for selectbox defaults
if "application" not in st.session_state:
    st.session_state.application = ""
if "customer" not in st.session_state:
    st.session_state.customer = "All"
if "action" not in st.session_state:
    st.session_state.action = "All"
if "edited_df" not in st.session_state:
    st.session_state.edited_df = None

with st.sidebar:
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

# Main content area
if app:
    df = load_filtered_data(app, DB_PATH, customer, action)

    if not df.empty:
        # Display current group distribution
        st.subheader("📊 Current Group Distribution")
        group_counts = df["Group"].value_counts().sort_index()
        st.bar_chart(group_counts)

        # Bulk group assignment
        st.subheader("🏷️ Group Assignment")
        st.markdown(
            """
        You can change groups in two ways:
        1. **Manual Change**: Edit the Group number directly in the table for individual entries
        2. **Bulk Change**: Select multiple entries using the checkboxes and assign them all to the same group number below
        
        Don't forget to click "Apply Changes" after making your changes.
        """
        )
        new_group = st.number_input(
            "Assign Group to Selected Entries", min_value=0, value=0, step=1
        )

        # Create a unique key for the checkbox column
        df["selected"] = False

        # Create a display dataframe with all columns
        display_df = df.copy()

        # Configure columns for the data editor
        column_config = {
            "selected": st.column_config.CheckboxColumn(
                "Select",
                help="Select entries to assign to the same group",
                default=False,
            ),
            "Group": st.column_config.NumberColumn(
                "Group",
                help="Group number",
                min_value=0,
                step=1,
            ),
        }

        # Make all other columns read-only
        for col in display_df.columns:
            if col not in ["selected", "Group"]:
                column_config[col] = st.column_config.Column(col, disabled=True)

        edited_df = st.data_editor(
            display_df,
            column_config=column_config,
            hide_index=True,
            use_container_width=True,
        )

        # Store the edited dataframe in session state
        st.session_state.edited_df = edited_df

        # Single button for all changes
        if st.button("Apply Changes"):
            try:
                changes_made = False

                # Handle bulk group assignment first
                selected_rows = edited_df[edited_df["selected"] == True]
                if not selected_rows.empty:
                    row_ids = selected_rows["id"].tolist()
                    update_multiple_groups(app, DB_PATH, row_ids, new_group)
                    st.success(
                        f"✅ Updated group to {new_group} for {len(row_ids)} selected entries"
                    )
                    changes_made = True

                # Then handle individual group updates
                if edited_df["Group"].ne(df["Group"]).any():
                    changed_rows = edited_df[edited_df["Group"] != df["Group"]]
                    for _, row in changed_rows.iterrows():
                        update_group(app, DB_PATH, row["id"], int(row["Group"]))
                    st.success(
                        f"✅ Updated groups for {len(changed_rows)} individual entries"
                    )
                    changes_made = True

                if not changes_made:
                    st.info("ℹ️ No changes to apply")
                else:
                    # Clear the edited dataframe from session state
                    st.session_state.edited_df = None
                    # Force a cache clear to ensure fresh data
                    st.cache_data.clear()
                    # Rerun to refresh the data
                    st.rerun()
            except Exception as e:
                st.error(f"❌ Error applying changes: {str(e)}")
    else:
        st.info("No data found for the selected filters.")
else:
    st.info("Please select an application from the sidebar to start managing groups.")
