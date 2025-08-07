import os
import shutil
import sqlite3
import pandas as pd
import pytest

from emtp_anomaly_utils.preprocessing_steps.group_data_by_application import (
    GroupDataByApplication,
)
from emtp_anomaly_utils.preprocessing_steps.create_data_stats import CreateDataStats
from emtp_anomaly_utils.preprocessing_steps.data_to_db import DataToDb
from emtp_anomaly_utils.preprocessing_steps.add_group_column_to_db import (
    AddGroupColumnToDb,
)

from emtp_anomaly_utils.run_preprocessor import (
    run_preprocessing_steps,
)

TMP_PATH = "tests/tmp"
DATA_TYPE = "demo"
APPLICATION_DICT = {
    "field-service-os": [],
    "supplier-os-hub": [],
}


# Wrapper fixture to run before and after each test
@pytest.fixture(autouse=True)
def test_wrapper():
    # Code to run before each test
    print("[TEST SETUP] Starting test...")
    if os.path.exists(TMP_PATH):
        shutil.rmtree(TMP_PATH)
    yield
    # Code to run after each test
    print("[TEST TEARDOWN] Test finished.")
    if os.path.exists(TMP_PATH):
        shutil.rmtree(TMP_PATH)


def compare_csv_length(file1, file2):
    """
    Compare the lengths of two CSV files given their file paths.
    Returns True if they have the same number of rows, False otherwise.
    """
    df1 = pd.read_csv(file1)
    df2 = pd.read_csv(file2)
    print(f"Comparing lengths: {len(df1)} vs {len(df2)}")
    return len(df1) == len(df2)


def compare_csv_columns(file1, file2):
    """
    Compare the columns of two CSV files given their file paths.
    Returns True if the sets of columns of the two files are identical, False otherwise.
    """
    df1 = pd.read_csv(file1)
    df2 = pd.read_csv(file2)
    print(f"Comparing columns ...")
    print(f"Columns of df1: {df1.columns}, df2: {df2.columns}")
    return set(df1.columns) == set(df2.columns)


def compare_csv_content(file1, file2):
    """
    Compare the content of two CSV files given their file paths.
    Returns True if the content of the two files is identical, ignoring row order.
    """
    df1 = pd.read_csv(file1).fillna(0.0)
    df2 = pd.read_csv(file2).fillna(0.0)
    print(f"Comparing content: {file1} vs {file2}")
    print(f"Content: {df1.head(20)}")
    print(f"Content: {df2.head(20)}")
    # Convert to set of tuples for row-wise comparison, ignoring order
    set1 = set(tuple(row) for row in df1.to_numpy())
    set2 = set(tuple(row) for row in df2.to_numpy())
    return set1 == set2


def test_group_data_by_application():
    """
    Test the grouping of data by application. Passes if the output files are created
    and their content matches the expected target files.
    """
    group_data_by_application = GroupDataByApplication()
    group_data_by_application.step(
        input_dir="tests/test_data/demo_customer_usage_data",
        data_type=DATA_TYPE,
        output_base_dir=TMP_PATH,
        application_dict=APPLICATION_DICT,
    )

    # Check if the output files are created
    supplier_file = f"{TMP_PATH}/{DATA_TYPE}_data_grouped_by_app/supplier-os-hub.csv"
    supplier_custid_to_name_file = (
        f"{TMP_PATH}/{DATA_TYPE}_data_grouped_by_app/supplier-os-hub-custid-to-name.csv"
    )
    field_service_file = (
        f"{TMP_PATH}/{DATA_TYPE}_data_grouped_by_app/field-service-os.csv"
    )
    field_service_custid_to_name_file = f"{TMP_PATH}/{DATA_TYPE}_data_grouped_by_app/field-service-os-custid-to-name.csv"

    print(f"Supplier file: {supplier_file}")
    assert os.path.exists(supplier_file)
    assert os.path.exists(supplier_custid_to_name_file)
    assert os.path.exists(field_service_file)
    assert os.path.exists(field_service_custid_to_name_file)

    # Compare with target files
    target_supplier_file = (
        "tests/test_data/demo_data_grouped_by_app/supplier-os-hub.csv"
    )
    target_supplier_custid_to_name_file = (
        "tests/test_data/demo_data_grouped_by_app/supplier-os-hub-custid-to-name.csv"
    )
    target_field_service_file = (
        "tests/test_data/demo_data_grouped_by_app/field-service-os.csv"
    )
    target_field_service_custid_to_name_file = (
        "tests/test_data/demo_data_grouped_by_app/field-service-os-custid-to-name.csv"
    )

    assert compare_csv_length(supplier_file, target_supplier_file)
    assert compare_csv_length(field_service_file, target_field_service_file)
    assert compare_csv_length(
        supplier_custid_to_name_file, target_supplier_custid_to_name_file
    )
    assert compare_csv_length(
        field_service_custid_to_name_file, target_field_service_custid_to_name_file
    )

    assert compare_csv_columns(supplier_file, target_supplier_file)
    assert compare_csv_columns(field_service_file, target_field_service_file)
    assert compare_csv_columns(
        supplier_custid_to_name_file, target_supplier_custid_to_name_file
    )
    assert compare_csv_columns(
        field_service_custid_to_name_file, target_field_service_custid_to_name_file
    )

    assert compare_csv_content(supplier_file, target_supplier_file)
    assert compare_csv_content(field_service_file, target_field_service_file)
    assert compare_csv_content(
        supplier_custid_to_name_file, target_supplier_custid_to_name_file
    )
    assert compare_csv_content(
        field_service_custid_to_name_file, target_field_service_custid_to_name_file
    )


def test_create_data_stats():
    create_data_stats = CreateDataStats()
    create_data_stats.step(
        input_dir="tests/test_data/demo_data_grouped_by_app",
        data_type=DATA_TYPE,
        output_base_dir=TMP_PATH,
        application_dict=APPLICATION_DICT,
    )
    soh_stats_file_cust = f"{TMP_PATH}/demo_data_stats/by_customer/supplier-os-hub.csv"
    soh_stats_file_time = f"{TMP_PATH}/demo_data_stats/by_time/supplier-os-hub.csv"
    fso_stats_file_cust = f"{TMP_PATH}/demo_data_stats/by_customer/field-service-os.csv"
    fso_stats_file_time = f"{TMP_PATH}/demo_data_stats/by_time/field-service-os.csv"

    assert os.path.exists(soh_stats_file_cust)
    assert os.path.exists(soh_stats_file_time)
    assert os.path.exists(fso_stats_file_cust)
    assert os.path.exists(fso_stats_file_time)

    target_soh_stats_file_cust = (
        "tests/test_data/demo_data_stats/by_customer/supplier-os-hub.csv"
    )
    target_soh_stats_file_time = (
        "tests/test_data/demo_data_stats/by_time/supplier-os-hub.csv"
    )
    target_fso_stats_file_cust = (
        "tests/test_data/demo_data_stats/by_customer/field-service-os.csv"
    )
    target_fso_stats_file_time = (
        "tests/test_data/demo_data_stats/by_time/field-service-os.csv"
    )

    # Check file lengths
    assert compare_csv_length(soh_stats_file_cust, target_soh_stats_file_cust)
    assert compare_csv_length(soh_stats_file_time, target_soh_stats_file_time)
    assert compare_csv_length(fso_stats_file_cust, target_fso_stats_file_cust)
    assert compare_csv_length(fso_stats_file_time, target_fso_stats_file_time)

    # Check file columns
    assert compare_csv_columns(soh_stats_file_cust, target_soh_stats_file_cust)
    assert compare_csv_columns(soh_stats_file_time, target_soh_stats_file_time)
    assert compare_csv_columns(fso_stats_file_cust, target_fso_stats_file_cust)
    assert compare_csv_columns(fso_stats_file_time, target_fso_stats_file_time)

    # Check file content
    assert compare_csv_content(soh_stats_file_cust, target_soh_stats_file_cust)
    assert compare_csv_content(soh_stats_file_time, target_soh_stats_file_time)
    assert compare_csv_content(fso_stats_file_cust, target_fso_stats_file_cust)
    assert compare_csv_content(fso_stats_file_time, target_fso_stats_file_time)


def get_column_names(db_path, table_name):
    """
    Get the column names of a table in a SQLite database.
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f'PRAGMA table_info("{table_name}")')
    columns = [info[1] for info in cursor.fetchall()]
    conn.close()
    return columns


def get_row_count(db_path, table_name):
    """
    Get the row count of a table in a SQLite database.
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
    row_count = cursor.fetchone()[0]
    conn.close()
    return row_count


def test_data_to_db():
    """
    Test the data_to_db function. Passes if the output database files are created
    and contain the expected column names, row counts, and exact same values as CSV files.
    """
    os.makedirs(TMP_PATH, exist_ok=True)
    data_to_db = DataToDb()
    data_to_db.step(
        input_dir="tests/test_data/demo_data_grouped_by_app",
        data_type=DATA_TYPE,
        output_base_dir=TMP_PATH,
    )

    demo_data_db_file = f"{TMP_PATH}/demo_data.db"
    assert os.path.exists(demo_data_db_file)

    target_column_names = [
        "CustomerName",
        "Date",
        "Action",
        "CallCount",
        "ExecutionTime",
        "ObjectCount",
        "ObjectSize",
    ]

    actual_column_names_soh = get_column_names(demo_data_db_file, "supplier-os-hub")
    actual_column_names_fso = get_column_names(demo_data_db_file, "field-service-os")

    assert set(target_column_names).issubset(set(actual_column_names_soh))
    assert set(target_column_names).issubset(set(actual_column_names_fso))

    target_column_names_custid_to_name = ["CustomerID", "CustomerName"]
    actual_column_names_ctn_soh = get_column_names(
        demo_data_db_file, "supplier-os-hub-custid-to-name"
    )
    actual_column_names_ctn_fso = get_column_names(
        demo_data_db_file, "field-service-os-custid-to-name"
    )

    assert set(target_column_names_custid_to_name).issubset(
        set(actual_column_names_ctn_soh)
    )
    assert set(target_column_names_custid_to_name).issubset(
        set(actual_column_names_ctn_fso)
    )

    # Test row counts
    target_row_count_fso = len(
        pd.read_csv("tests/test_data/demo_data_grouped_by_app/field-service-os.csv")
    )
    actual_row_count_fso = get_row_count(demo_data_db_file, "field-service-os")
    assert (
        actual_row_count_fso == target_row_count_fso
    ), f"Row count mismatch for field-service-os: expected {target_row_count_fso}, got {actual_row_count_fso}"

    target_row_count_fso_ctn = len(
        pd.read_csv(
            "tests/test_data/demo_data_grouped_by_app/field-service-os-custid-to-name.csv"
        )
    )
    actual_row_count_fso_ctn = get_row_count(
        demo_data_db_file, "field-service-os-custid-to-name"
    )
    assert (
        actual_row_count_fso_ctn == target_row_count_fso_ctn
    ), f"Row count mismatch for field-service-os-custid-to-name: expected {target_row_count_fso_ctn}, got {actual_row_count_fso_ctn}"

    # Test exact content comparison
    print("\n" + "=" * 50)
    print("Testing exact content comparison between CSV files and database tables...")

    # Compare field-service-os table with CSV
    csv_fso = pd.read_csv(
        "tests/test_data/demo_data_grouped_by_app/field-service-os.csv"
    )
    db_fso = pd.read_sql(
        "SELECT * FROM `field-service-os`", sqlite3.connect(demo_data_db_file)
    )
    db_fso.drop("id", axis=1, inplace=True)

    print(f"CSV shape: {csv_fso.shape}, DB shape: {db_fso.shape}")

    # Sort both dataframes by the same columns for comparison
    sort_columns = ["CustomerName", "Date"]
    csv_fso_sorted = csv_fso.sort_values(sort_columns).reset_index(drop=True)
    db_fso_sorted = db_fso.sort_values(sort_columns).reset_index(drop=True)

    # Fill NaN values with 0 for comparison
    csv_fso_sorted = csv_fso_sorted.fillna(0)
    db_fso_sorted = db_fso_sorted.fillna(0)

    # Convert both dataframes to the same data types for comparison
    # First, identify numeric columns (excluding CustomerName and Date)
    numeric_columns = [
        col
        for col in csv_fso_sorted.columns
        if col not in ["CustomerName", "Date", "Action"]
    ]

    # Convert numeric columns to float64 in both dataframes
    for col in numeric_columns:
        csv_fso_sorted[col] = csv_fso_sorted[col].astype("float64")
        db_fso_sorted[col] = db_fso_sorted[col].astype("float64")

    # Compare the dataframes with check_dtype=False to ignore data type differences
    pd.testing.assert_frame_equal(
        csv_fso_sorted,
        db_fso_sorted,
        check_dtype=False,
        rtol=1e-10,  # Relative tolerance for floating point comparisons
        atol=1e-10,  # Absolute tolerance for floating point comparisons
    )
    print("✓ field-service-os content matches!")

    # Compare supplier-os-hub table with CSV
    csv_soh = pd.read_csv(
        "tests/test_data/demo_data_grouped_by_app/supplier-os-hub.csv"
    )
    db_soh = pd.read_sql(
        "SELECT * FROM `supplier-os-hub`", sqlite3.connect(demo_data_db_file)
    )
    db_soh.drop("id", axis=1, inplace=True)

    csv_soh_sorted = csv_soh.sort_values(sort_columns).reset_index(drop=True)
    db_soh_sorted = db_soh.sort_values(sort_columns).reset_index(drop=True)

    csv_soh_sorted = csv_soh_sorted.fillna(0)
    db_soh_sorted = db_soh_sorted.fillna(0)

    # Convert both dataframes to the same data types for comparison
    for col in numeric_columns:
        csv_soh_sorted[col] = csv_soh_sorted[col].astype("float64")
        db_soh_sorted[col] = db_soh_sorted[col].astype("float64")

    pd.testing.assert_frame_equal(
        csv_soh_sorted,
        db_soh_sorted,
        check_dtype=False,
        rtol=1e-10,  # Relative tolerance for floating point comparisons
        atol=1e-10,  # Absolute tolerance for floating point comparisons
    )
    print("✓ supplier-os-hub content matches!")

    # Compare customer ID to name mapping tables
    csv_fso_ctn = pd.read_csv(
        "tests/test_data/demo_data_grouped_by_app/field-service-os-custid-to-name.csv"
    )
    db_fso_ctn = pd.read_sql(
        "SELECT * FROM `field-service-os-custid-to-name`",
        sqlite3.connect(demo_data_db_file),
    )
    db_fso_ctn.drop("id", axis=1, inplace=True)

    csv_fso_ctn_sorted = csv_fso_ctn.sort_values(["CustomerName"]).reset_index(
        drop=True
    )
    db_fso_ctn_sorted = db_fso_ctn.sort_values(["CustomerName"]).reset_index(drop=True)

    # Convert CustomerID to string in both dataframes for consistent comparison
    csv_fso_ctn_sorted["CustomerID"] = csv_fso_ctn_sorted["CustomerID"].astype(str)
    db_fso_ctn_sorted["CustomerID"] = db_fso_ctn_sorted["CustomerID"].astype(str)

    print(f"csv: {csv_fso_ctn_sorted}")
    print(f"db: {db_fso_ctn_sorted}")

    pd.testing.assert_frame_equal(
        csv_fso_ctn_sorted,
        db_fso_ctn_sorted,
        check_dtype=False,
        check_like=True,
    )
    print("✓ field-service-os-custid-to-name content matches exactly!")

    csv_soh_ctn = pd.read_csv(
        "tests/test_data/demo_data_grouped_by_app/supplier-os-hub-custid-to-name.csv"
    )
    db_soh_ctn = pd.read_sql(
        "SELECT * FROM `supplier-os-hub-custid-to-name`",
        sqlite3.connect(demo_data_db_file),
    )
    db_soh_ctn.drop("id", axis=1, inplace=True)

    csv_soh_ctn_sorted = csv_soh_ctn.sort_values(["CustomerID"]).reset_index(drop=True)
    db_soh_ctn_sorted = db_soh_ctn.sort_values(["CustomerID"]).reset_index(drop=True)

    # Convert CustomerID to string in both dataframes for consistent comparison
    csv_soh_ctn_sorted["CustomerID"] = csv_soh_ctn_sorted["CustomerID"].astype(str)
    db_soh_ctn_sorted["CustomerID"] = db_soh_ctn_sorted["CustomerID"].astype(str)

    pd.testing.assert_frame_equal(
        csv_soh_ctn_sorted,
        db_soh_ctn_sorted,
        check_dtype=False,
        check_like=True,
    )
    print("✓ supplier-os-hub-custid-to-name content matches exactly!")

    print("=" * 50)
    print(
        "All content comparisons passed! Database contains exact same values as CSV files."
    )


def test_add_group_column_to_db():
    os.makedirs(TMP_PATH, exist_ok=True)
    add_group_column_to_db = AddGroupColumnToDb()
    add_group_column_to_db.step(
        input_dir="tests/test_db",
        data_type=DATA_TYPE,
        output_base_dir=TMP_PATH,
    )

    db_path = f"{TMP_PATH}/{DATA_TYPE}_data.db"
    assert os.path.exists(db_path)

    df_soh = pd.read_sql('SELECT * FROM "supplier-os-hub"', sqlite3.connect(db_path))
    assert "Group" in df_soh.columns

    df_fso = pd.read_sql('SELECT * FROM "field-service-os"', sqlite3.connect(db_path))
    assert "Group" in df_fso.columns


def tests_run_preprocessing_steps():
    """Test the entire preprocessing pipeline all at once"""
    INPUT_DIR = "tests/test_data/demo_customer_usage_data"
    final_output_dir = run_preprocessing_steps(INPUT_DIR, "demo")

    print(f"Final output directory: {final_output_dir}")

    # Check if the database was created in the expected location
    expected_db_path = "db/demo_data.db"
    assert os.path.exists(expected_db_path), f"Database not found at {expected_db_path}"
