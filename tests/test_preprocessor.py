import os
import shutil
import sqlite3
import pandas as pd
import pytest

from emtp_anomaly_utils.preprocessor import (
    create_data_stats,
    run_data_to_db,
    group_data_by_application,
    run_preprocessing_steps,
)

TMP_PATH = "tests/tmp"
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
    return set(df1.columns) == set(df2.columns)


def compare_csv_content(file1, file2):
    """
    Compare the content of two CSV files given their file paths.
    Returns True if the content of the two files is identical, ignoring row order.
    """
    df1 = pd.read_csv(file1)
    df2 = pd.read_csv(file2)
    print(f"Comparing content: {file1} vs {file2}")
    # print(f"Content: {df1.to_numpy()} vs {df2.to_numpy()}")
    # Convert to set of tuples for row-wise comparison, ignoring order
    set1 = set(tuple(row) for row in df1.to_numpy())
    set2 = set(tuple(row) for row in df2.to_numpy())
    return set1 == set2


def test_group_data_by_application():
    """
    Test the grouping of data by application. Passes if the output files are created
    and their content matches the expected target files.
    """
    group_data_by_application(
        "tests/test_data/demo_customer_usage_data_test",
        TMP_PATH,
        "demo",
        APPLICATION_DICT,
    )

    # Check if the output files are created
    supplier_file = f"{TMP_PATH}/supplier-os-hub.csv"
    supplier_custid_to_name_file = f"{TMP_PATH}/supplier-os-hub-custid-to-name.csv"
    field_service_file = f"{TMP_PATH}/field-service-os.csv"
    field_service_custid_to_name_file = (
        f"{TMP_PATH}/field-service-os-custid-to-name.csv"
    )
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
    """
    Test the creation of data statistics. Passes if the output files are created
    and their content matches the expected target files.
    """
    create_data_stats(
        "tests/test_data/demo_data_grouped_by_app", TMP_PATH, APPLICATION_DICT
    )

    # Check if the output files are created
    supplier_stats_file_time = f"{TMP_PATH}/by_time/supplier-os-hub.csv"
    supplier_stats_customer = f"{TMP_PATH}/by_customer/supplier-os-hub.csv"
    field_service_stats_file_time = f"{TMP_PATH}/by_time/field-service-os.csv"
    field_service_stats_customer = f"{TMP_PATH}/by_customer/field-service-os.csv"

    assert os.path.exists(supplier_stats_file_time)
    assert os.path.exists(supplier_stats_customer)
    assert os.path.exists(field_service_stats_file_time)
    assert os.path.exists(field_service_stats_customer)

    # Compare with target files
    target_supplier_stats_file_time = (
        "tests/test_data/demo_data_stats/by_time/supplier-os-hub.csv"
    )
    target_supplier_stats_customer = (
        "tests/test_data/demo_data_stats/by_customer/supplier-os-hub.csv"
    )
    target_field_service_stats_file_time = (
        "tests/test_data/demo_data_stats/by_time/field-service-os.csv"
    )
    target_field_service_stats_customer = (
        "tests/test_data/demo_data_stats/by_customer/field-service-os.csv"
    )

    assert compare_csv_length(supplier_stats_file_time, target_supplier_stats_file_time)
    assert compare_csv_length(supplier_stats_customer, target_supplier_stats_customer)
    assert compare_csv_length(
        field_service_stats_file_time, target_field_service_stats_file_time
    )
    assert compare_csv_length(
        field_service_stats_customer, target_field_service_stats_customer
    )

    assert compare_csv_content(
        supplier_stats_file_time, target_supplier_stats_file_time
    )
    assert compare_csv_content(supplier_stats_customer, target_supplier_stats_customer)
    assert compare_csv_content(
        field_service_stats_file_time, target_field_service_stats_file_time
    )
    assert compare_csv_content(
        field_service_stats_customer, target_field_service_stats_customer
    )


# def get_column_names(db_path, table_name):
#     """
#     Get the column names of a table in a SQLite database.
#     """
#     conn = sqlite3.connect(db_path)
#     cursor = conn.cursor()
#     cursor.execute(f'PRAGMA table_info("{table_name}")')
#     columns = [info[1] for info in cursor.fetchall()]
#     conn.close()
#     return columns


# def get_row_count(db_path, table_name):
#     """
#     Get the row count of a table in a SQLite database.
#     """
#     conn = sqlite3.connect(db_path)
#     cursor = conn.cursor()
#     cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
#     row_count = cursor.fetchone()[0]
#     conn.close()
#     return row_count


# def test_data_to_db():
#     """
#     Test the data_to_db function. Passes if the output database files are created
#     and contain the expected column names and row counts.
#     """
#     customer_db_file = f"{TMP_PATH}/customer.db"
#     time_db_file = f"{TMP_PATH}/time.db"

#     run_data_to_db("tests/test_data/demo_data_stats/by_customer", customer_db_file)
#     run_data_to_db("tests/test_data/demo_data_stats/by_time", time_db_file)

#     # Check if the output files are created
#     assert os.path.exists(customer_db_file)
#     assert os.path.exists(time_db_file)

#     target_stats_column_names_customer = [
#         "CustomerName",
#         "Metric",
#         "Action",
#         "mean",
#         "Group",
#     ]
#     target_stats_column_names_time = ["TimeRange", "Metric", "Action", "mean", "Group"]

#     column_names_customer_soh = get_column_names(customer_db_file, "supplier-os-hub")
#     column_names_time_soh = get_column_names(time_db_file, "supplier-os-hub")
#     column_names_customer_fso = get_column_names(customer_db_file, "field-service-os")
#     column_names_time_fso = get_column_names(time_db_file, "field-service-os")

#     assert set(target_stats_column_names_customer).issubset(
#         set(column_names_customer_soh)
#     )
#     assert set(target_stats_column_names_time).issubset(set(column_names_time_soh))
#     assert set(target_stats_column_names_customer).issubset(
#         set(column_names_customer_fso)
#     )
#     assert set(target_stats_column_names_time).issubset(set(column_names_time_fso))

#     target_row_count_customer_soh = len(
#         pd.read_csv("tests/test_data/demo_data_stats/by_customer/supplier-os-hub.csv")
#     )
#     target_row_count_time_soh = len(
#         pd.read_csv("tests/test_data/demo_data_stats/by_time/supplier-os-hub.csv")
#     )
#     target_row_count_customer_fso = len(
#         pd.read_csv("tests/test_data/demo_data_stats/by_customer/field-service-os.csv")
#     )
#     target_row_count_time_fso = len(
#         pd.read_csv("tests/test_data/demo_data_stats/by_time/field-service-os.csv")
#     )

#     assert (
#         get_row_count(customer_db_file, "supplier-os-hub")
#         == target_row_count_customer_soh
#     )
#     assert get_row_count(time_db_file, "supplier-os-hub") == target_row_count_time_soh
#     assert (
#         get_row_count(customer_db_file, "field-service-os")
#         == target_row_count_customer_fso
#     )
#     assert get_row_count(time_db_file, "field-service-os") == target_row_count_time_fso
