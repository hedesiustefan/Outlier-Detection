# =====================================================================================
#                                      IMPORTS & CONSTANTS
# =====================================================================================
import os
import pandas as pd
import shutil
import traceback
import re
import inspect
import json
import sqlite3
from emtp_anomaly_utils.constants import METRICS_LIST, ACTIONS_LIST
import numpy as np
from datetime import datetime


# =====================================================================================
#                                 PREPROCESSING PIPELINE
# =====================================================================================
def run_preprocessing_steps(input_dir, output_dir, data_type, steps=None):
    """
    Runs configurable preprocessing steps. By default, it runs group_data_by_application and create_data_stats.

    Args:
        input_dir (str): Path to the input directory.
        output_dir (str): Path to the output directory.
        data_type (str): Type of data ('demo' or 'prod').
        steps (list): List of preprocessing steps to run. Each step should be a callable function.
                      If None, the default steps (group_data_by_application and create_data_stats) are run.

    Returns:
        dict: A dictionary with the status of each step.
    """
    if data_type not in ["demo", "prod"]:
        raise ValueError("Invalid data type specified. Use 'demo' or 'prod'.")

    if data_type == "demo":
        formatted_demo_dir = os.path.join(
            os.path.dirname(input_dir), "demo_customer_usage_data"
        )
        if not os.path.exists(formatted_demo_dir):
            # Fix naming for supplier-os-hub data, where application name and customer name seem to be swapped in the filename
            # format_demo_data(input_dir, formatted_demo_dir)
            print(f"Demo data has been formatted at: {formatted_demo_dir}")
        else:
            print(f"Demo data has already been formatted at: {formatted_demo_dir}")

        input_dir = formatted_demo_dir

        application_dict = {
            "supplier-os-client": [],
            "supplier-os-hub": [],
            "landing-page": [],
            "double-materiality-assessment": [],
            "corporate-sustainability-reporting-directive": [],
            "carbon-border-adjustment-mechanism": [],
            "corporate-carbon-footprint": [],
            "cross-application": [],
            "eu-deforestation-regulation": [],
            "eu-taxonomy": [],
            "field-service-os": [],
            "tpd": [],
            "traceability": [],
        }
    else:
        formatted_dir = os.path.join(
            os.path.dirname(input_dir), "prod_customer_usage_data"
        )
        if not os.path.exists(formatted_dir):
            format_prod_data(input_dir, formatted_dir)
        else:
            print(f"Prod data has already been formatted at: {formatted_dir}")

        input_dir = formatted_dir

        application_dict = {}
        for filename in os.listdir(input_dir):
            app_name = get_app_name_from_file(filename, data_type)
            application_dict[app_name] = []
        print(f"Applications found in prod data: {list(application_dict.keys())}")
        print(f"Amount of applications found in prod data: {len(application_dict)}")

    default_steps = [
        lambda: group_data_by_application(
            input_dir, output_dir, data_type, application_dict
        ),
        # lambda: create_data_stats(data_type, output_dir, application_dict),
        lambda: run_data_to_db(
            data_type,
            output_dir,
            db_path=(
                f"{output_dir}/demo_data.db"
                if data_type == "demo"
                else f"{output_dir}/prod_data.db"
            ),
        ),
        # lambda: add_group_columns_to_all_dbs(),
    ]

    steps = steps or default_steps

    results = {}
    for step in steps:
        # Try to get the function name if it's a lambda wrapping a function
        step_name = getattr(step, "__name__", None)
        if step_name == "<lambda>":
            # Try to extract the function being called inside the lambda
            try:
                source = inspect.getsource(step)
                # Try to extract the function name from the lambda source
                match = re.search(r"lambda.*?:\s*([\w_]+)\(", source)
                if match:
                    step_name = match.group(1)
            except Exception:
                pass
        print(f"Running step: {step_name}")
        try:
            step_result = step()
            results[step_name] = {"status": "success", "result": step_result}
        except Exception as e:
            print(f"Error in step {step_name}: {e}")
            traceback.print_exc()
            results[step_name] = {"status": "failed", "error": str(e)}

    return results


# =====================================================================================
#                              DATA GROUPING & FORMATTING
# =====================================================================================
def group_data_by_application(input_dir, output_dir, data_type, application_dict):
    """
    Groups the customer usage data by application and saves the grouped data in separate files.
    Also creates a CustomerID-to-CustomerName mapping file for each application.
    The data is saved in a flattened format where each row consists of:
    - CustomerID
    - Date (converted from timestamp)
    - <Action>_<Metric> for all actions and metrics
    """
    if not os.path.exists(input_dir):
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    if os.path.exists(output_dir):
        print(f"Data already grouped by application at {output_dir}")
        return output_dir

    os.makedirs(output_dir)

    # Prepare output data structures
    app_rows = {app: [] for app in application_dict.keys()}
    custid_to_name = {app: {} for app in application_dict.keys()}

    # Helper: extract CustomerName from filename
    def extract_customer_name(filename, app):
        # For demo: filename like Usage_Data_2024_CustomerIdatlascopco-pm-demo-field-service-os.json
        match = re.search(r"CustomerId([^-]+(?:-[^-]+)*)-" + re.escape(app), filename)
        if match:
            return match.group(1)
        # fallback: try between 'CustomerId' and '.json'
        match = re.search(r"CustomerId(.*?)\.json", filename)
        if match:
            return match.group(1)
        return ""

    # Helper: convert ms timestamp range to date string (DD-MM-YYYY)
    def ms_range_to_date(ms_range):
        # Use the start timestamp
        end_ms = ms_range.split("-")[1]
        from datetime import timezone

        dt = datetime.fromtimestamp(int(end_ms) / 1000, tz=timezone.utc)
        return dt.strftime("%d-%m-%Y")

    # Prepare columns for output
    main_columns = ["CustomerName", "Date"]
    for action in ACTIONS_LIST:
        for metric in METRICS_LIST:
            main_columns.append(f"{action}_" + metric)

    # Process all files in input_dir
    for filename in os.listdir(input_dir):
        file_path = os.path.join(input_dir, filename)
        for app in application_dict.keys():
            if app in filename:
                customer_name = get_customer_name_from_file(filename, app, data_type)
                with open(file_path, "r") as f:
                    data = json.load(f)
                for customer_id, stats in data.items():
                    custid_to_name[app][customer_id] = customer_name
                    for usage_stat in stats["Usage_Stats"]:
                        for ms_range, actions in usage_stat.items():
                            row = {
                                "CustomerName": customer_name,
                                "Date": ms_range_to_date(ms_range),
                            }
                            # Fill all action_metric columns with 0 by default
                            for action in ACTIONS_LIST:
                                for metric in METRICS_LIST:
                                    row[f"{action}_" + metric] = 0.0
                            for action, metrics in actions.items():
                                for metric in METRICS_LIST:
                                    col = f"{action}_" + metric
                                    if metric in metrics:
                                        row[col] = metrics[metric]
                            app_rows[app].append(row)

    # Write main CSV and custid-to-name mapping for each app
    for app, rows in app_rows.items():
        if rows:
            df = pd.DataFrame(rows)
            df = df[main_columns]  # enforce column order
            # Replace empty strings with NaN, but don't fill NaN values to keep empty cells
            to_cast = [col for col in df.columns if col not in ["CustomerName", "Date"]]
            df.replace("", np.nan, inplace=True)
            # Only convert non-NaN values to float, leaving NaN as empty cells
            for col in to_cast:
                df[col] = pd.to_numeric(df[col], errors="coerce").astype("float64")
            df.to_csv(os.path.join(output_dir, f"{app}.csv"), index=False)
            # Write custid-to-name mapping
            mapping = custid_to_name[app]
            map_df = pd.DataFrame(
                [{"CustomerID": k, "CustomerName": v} for k, v in mapping.items()]
            )
            map_df = map_df.sort_values("CustomerID")
            map_df.to_csv(
                os.path.join(output_dir, f"{app}-custid-to-name.csv"), index=False
            )

    print(f"Output dir of group_data_by_application: {output_dir}")

    return output_dir


def flatten_usage_data(usage_data, customer_name):
    """
    Flattens the usage data into a table where each row consists of:
    - CustomerID
    - TimeRange
    - Action
    - CallCount
    - ExecutionTime
    - ObjectCount
    - ObjectSize
    """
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
    return rows


# -------------------------------------------------------------------------------------
#                                DATA FORMATTING HELPERS
# -------------------------------------------------------------------------------------
def format_prod_data(input_dir, formatted_dir):
    """
    The prod data is not in a valid JSON format. This function formats the prod data to be valid JSON.
    """
    if not os.path.exists(formatted_dir):
        os.makedirs(formatted_dir)

    for filename in os.listdir(input_dir):
        if filename.endswith(".json"):
            input_file_path = os.path.join(input_dir, filename)
            output_file_path = os.path.join(formatted_dir, filename)

            try:
                with open(input_file_path, "r") as infile:
                    text = infile.read()

                # Step 1: Replace = with :
                text = text.replace("=", ":")

                # Step 2: Quote all keys using regex
                key_pattern = re.compile(r"([\w\s\-\d]+)\s*:")

                def quote_key(match):
                    key = match.group(1).strip()
                    return f'"{key}":'

                text = key_pattern.sub(quote_key, text)

                # Step 3: Clean up (optional: remove trailing commas etc.)
                text = text.strip()
                if text.endswith(","):
                    text = text[:-1]

                # Step 4: Wrap it in curly braces if needed
                if not (text.startswith("{") and text.endswith("}")):
                    text = "{" + text + "}"

                # Step 5: Use json.loads to validate and pretty print it
                try:
                    parsed = json.loads(text)
                    formatted_text = json.dumps(parsed, indent=4)
                except json.JSONDecodeError as e:
                    print(f"Error parsing JSON in file {filename}: {e}")
                    formatted_text = text  # Return best-effort raw text if invalid

                with open(output_file_path, "w") as outfile:
                    outfile.write(formatted_text)

            except Exception as e:
                print(f"An error occurred while processing file {filename}: {e}")

    shutil.rmtree(input_dir)
    print(f"Removed input directory: {input_dir}")
    return formatted_dir


def format_demo_data(input_dir, formatted_dir):
    """
    Renames files in the given directory by replacing 'supplier-os-hub' with the text
    between 'supplier-os-hub' and '.json' in the filename to match naming convention of other files,
    and writes the renamed files and all other files to the formatted directory.
    """
    for root, _, files in os.walk(input_dir):
        for file in files:
            if "supplier-os-hub" in file:
                # Extract the part between 'supplier-os-hub' and '.json'
                start = file.find("supplier-os-hub") + len("supplier-os-hub")
                end = file.rfind(".json")
                replacement = file[start:end].strip("-")

                # Create the new filename
                new_file = file.replace(replacement, "supplier-os-hub")
                new_file = new_file.replace("supplier-os-hub", replacement, 1)

                # Define the old and new paths
                old_path = os.path.join(root, file)
                new_path = os.path.join(root, new_file)

                # Rename the file in place
                os.rename(old_path, new_path)
                print(f"Renamed: {old_path} -> {new_path}")

    # Rename the input directory to the formatted directory
    try:
        os.rename(input_dir, formatted_dir)
        print(f"Renamed directory: {input_dir} -> {formatted_dir}")
    except Exception as e:
        print(f"Failed to rename directory {input_dir} to {formatted_dir}: {e}")

    return formatted_dir


# -------------------------------------------------------------------------------------
#                                 FILE NAME PARSING HELPERS
# -------------------------------------------------------------------------------------
def get_app_name_from_file(filename, data_type):
    if data_type == "demo":
        raise NotImplementedError(
            "get_app_name_from_file is not implemented for demo data type, because for demo data there is a predfined list of applications."
        )
    elif data_type == "prod":
        app_name = filename.split("~")[1].replace(".json", "")
        return app_name
    else:
        raise ValueError("Invalid data type specified. Use 'demo' or 'prod'.")


def get_customer_name_from_file(filename, application, data_type):
    if data_type == "demo":
        if filename.count(application) == 2:
            print(
                f"customername: {split_at_second_occurrence(filename.split("CustomerId")[1], application).rsplit("-", 1)[0]}"
            )
            return split_at_second_occurrence(
                filename.split("CustomerId")[1], application
            ).rsplit("-", 1)[0]
        else:
            return (
                filename.split("CustomerId")[1].split(application)[0].rsplit("-", 1)[0]
            )
    else:
        return filename.split("CustomerId:")[1].split("~")[0].strip()


def split_at_second_occurrence(text, substring):
    first_pos = text.find(substring)
    if first_pos == -1:
        return text  # substring not found

    second_pos = text.find(substring, first_pos + 1)
    if second_pos == -1:
        return text  # only one occurrence found

    return text[:second_pos]  # Return everything before second occurrence


# =====================================================================================
#                                 DATA AGGREGATION & STATS
# =====================================================================================
def create_data_stats(data_type, output_dir, application_dict):
    """
    Aggregates grouped data by customer, metric, and action, and saves stats to wide-format CSVs.
    - by_customer: rows are CustomerID, columns are Action_Metric
    - by_time: rows are Date (DD-MM-YYYY), columns are Action_Metric
    """

    def timerange_to_date(timerange):
        start_ms = int(str(timerange).split("-")[0])
        dt = datetime.utcfromtimestamp(start_ms / 1000)
        return dt.strftime("%d-%m-%Y")

    def get_customer_id(name, mapping_df):
        for _, row in mapping_df.iterrows():
            if str(name).startswith(str(row["CustomerName"])):
                return row["CustomerID"]
        return None

    output_dir_customer = os.path.join(output_dir, "by_customer")
    output_dir_time = os.path.join(output_dir, "by_time")
    os.makedirs(output_dir_customer, exist_ok=True)
    os.makedirs(output_dir_time, exist_ok=True)

    for app in application_dict.keys():
        input_file = os.path.join(
            output_dir.replace("_stats", "_grouped_by_app"), f"{app}.csv"
        )
        mapping_file = os.path.join(
            output_dir.replace("_stats", "_grouped_by_app"), f"{app}-custid-to-name.csv"
        )
        if not os.path.exists(input_file) or not os.path.exists(mapping_file):
            continue
        df = pd.read_csv(input_file)
        mapping_df = pd.read_csv(mapping_file)

        # by_customer
        if "CustomerName" in df.columns:
            customer_df = df.copy()
            # Melt to long format for aggregation
            id_vars = [
                col for col in ["CustomerName", "Action"] if col in customer_df.columns
            ]
            value_vars = [
                col
                for col in customer_df.columns
                if col not in id_vars + ["Date", "TimeRange"]
            ]
            melted = customer_df.melt(
                id_vars=id_vars,
                value_vars=value_vars,
                var_name="Action_Metric",
                value_name="value",
            )
            # Aggregate mean per CustomerName, Action_Metric
            grouped = (
                melted.groupby(["CustomerName", "Action_Metric"])
                .agg({"value": "mean"})
                .reset_index()
            )
            # Map CustomerName to CustomerID
            grouped["CustomerID"] = grouped["CustomerName"].apply(
                lambda x: get_customer_id(x, mapping_df)
            )
            grouped = grouped.dropna(subset=["CustomerID"])
            # Pivot
            wide = grouped.pivot_table(
                index="CustomerID",
                columns="Action_Metric",
                values="value",
                aggfunc="first",
            )
            wide = wide.reset_index()
            # Save
            wide.to_csv(os.path.join(output_dir_customer, f"{app}.csv"), index=False)

        # by_time
        if "Date" in df.columns or "TimeRange" in df.columns:
            time_df = df.copy()
            if "TimeRange" in time_df.columns:
                time_df["Date"] = time_df["TimeRange"].apply(timerange_to_date)
            # Melt to long format for aggregation
            id_vars = [col for col in ["Date", "Action"] if col in time_df.columns]
            value_vars = [
                col
                for col in time_df.columns
                if col not in id_vars + ["CustomerName", "CustomerID", "TimeRange"]
            ]
            melted = time_df.melt(
                id_vars=id_vars,
                value_vars=value_vars,
                var_name="Action_Metric",
                value_name="value",
            )
            # Aggregate mean per Date, Action_Metric
            grouped = (
                melted.groupby(["Date", "Action_Metric"])
                .agg({"value": "mean"})
                .reset_index()
            )
            # Pivot
            wide = grouped.pivot_table(
                index="Date", columns="Action_Metric", values="value", aggfunc="first"
            )
            wide = wide.reset_index()
            # Save
            wide.to_csv(os.path.join(output_dir_time, f"{app}.csv"), index=False)


# =====================================================================================
#                                 DATABASE OPERATIONS
# =====================================================================================
def get_paths(env):
    """Return data folder and db path based on environment."""
    if env == "prod":
        data_folder = "prod_data"
        db_path = "db/prod_data.db"
    elif env == "demo":
        data_folder = "demo_data"
        db_path = "db/demo_data.db"
    else:
        raise ValueError("Environment must be 'prod' or 'demo'")
    return data_folder, db_path


def process_all_csvs(data_folder, db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    for filename in os.listdir(data_folder):
        if filename.endswith(".csv"):
            file_path = os.path.join(data_folder, filename)
            print(f"Processing file: {filename}")
            try:
                table_name = filename.replace(".csv", "")
                cursor.execute(
                    f'SELECT name FROM sqlite_master WHERE type="table" AND name="{table_name}"'
                )
                if cursor.fetchone():
                    print(f"🔁 Skipping duplicate table: {table_name}")
                    continue
                chunk_size = 10000
                chunks = pd.read_csv(file_path, chunksize=chunk_size)
                first_chunk = next(chunks)
                columns = ", ".join([f'"{col}" TEXT' for col in first_chunk.columns])
                cursor.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS "{table_name}" (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        {columns}
                    )
                    """
                )
                conn.commit()
                for _, row in first_chunk.iterrows():
                    values = tuple(row)
                    placeholders = ", ".join("?" for _ in range(len(values)))
                    cursor.execute(
                        f"""
                        INSERT INTO "{table_name}" ({', '.join([f'"{col}"' for col in first_chunk.columns])}) 
                        VALUES ({placeholders})
                        """,
                        values,
                    )
                conn.commit()
                for chunk_num, chunk in enumerate(chunks):
                    print(f"Processing chunk {chunk_num + 2} for {filename}")
                    for _, row in chunk.iterrows():
                        values = tuple(row)
                        placeholders = ", ".join("?" for _ in range(len(values)))
                        cursor.execute(
                            f"""
                            INSERT INTO "{table_name}" ({', '.join([f'"{col}"' for col in chunk.columns])}) 
                            VALUES ({placeholders})
                            """,
                            values,
                        )
                    conn.commit()
                print(f"✅ Added data from: {filename}")
            except Exception as e:
                print(f"Error processing {filename}: {str(e)}")
                continue
    conn.close()


def run_data_to_db(data_type, data_folder=None, db_path=None):
    """
    Loads processed CSVs into the SQLite database (was previously running data_to_db.py as a subprocess).
    """
    if data_folder == None and db_path == None:
        data_folder, db_path = get_paths(data_type)
    process_all_csvs(data_folder, db_path)
    return "Database updated successfully."


def add_group_column_to_db(db_path):
    """Add a Group column with default value 0 to all tables in the database."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
    )
    tables = cursor.fetchall()
    for table in tables:
        table_name = table[0]
        try:
            cursor.execute(
                f"ALTER TABLE `{table_name}` ADD COLUMN `Group` INTEGER DEFAULT 0;"
            )
            print(f"✅ Added Group column to table: {table_name}")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e):
                print(f"ℹ️ Group column already exists in table: {table_name}")
            else:
                print(f"❌ Error adding Group column to table {table_name}: {e}")
    conn.commit()
    conn.close()


def add_group_columns_to_all_dbs():
    """Process both databases to add Group column to all tables."""
    databases = ["db/prod_data.db", "db/demo_data.db"]
    for db_path in databases:
        if os.path.exists(db_path):
            print(f"\nProcessing database: {db_path}")
            add_group_column_to_db(db_path)
        else:
            print(f"❌ Database not found: {db_path}")
