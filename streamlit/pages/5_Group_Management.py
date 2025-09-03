import os
import sys

import pandas as pd
import polars as pl

import streamlit as st

# Add src to path for imports
sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src"))
)
from emtp_anomaly_utils.constants import ACTIONS_LIST
from emtp_anomaly_utils.db_client import SqliteDbClient

st.set_page_config(page_title="👥 Group Management", layout="wide")
st.title("👥 Group Management")

# ------------------ SIDEBAR FILTERS ------------------
st.sidebar.header("Data Filters")

# Use the same DB path logic as in Outlier Detection
st.session_state.data_type = st.sidebar.selectbox(
    "💾 Select Data Type", ["prod", "demo"], index=0
)
if st.session_state.data_type == "prod":
    DB_PATH = "db/prod_data.db"
    data_dir = "data/prod_data_stats"
else:
    DB_PATH = "db/demo_data.db"
    data_dir = "data/demo_data_stats"

db_client = SqliteDbClient(DB_PATH)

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

# Main content area
if app:
    df_polars = db_client.load_data(app, customer, action)

    if not df_polars.is_empty():
        # Convert to pandas for easier manipulation with Streamlit
        df = df_polars.to_pandas()
        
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
                    db_client.update_multiple_groups(app, row_ids, new_group)
                    st.success(
                        f"✅ Updated group to {new_group} for {len(row_ids)} selected entries"
                    )
                    changes_made = True

                # Then handle individual group updates
                if edited_df["Group"].ne(df["Group"]).any():
                    changed_rows = edited_df[edited_df["Group"] != df["Group"]]
                    for _, row in changed_rows.iterrows():
                        db_client.update_group(app, row["id"], int(row["Group"]))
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
