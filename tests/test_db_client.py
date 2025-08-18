import polars as pl
import pytest
from polars.testing import assert_frame_equal

from emtp_anomaly_utils.constants import ACTIONS_LIST
from emtp_anomaly_utils.db_client import SqliteDbClient

DB_PATH = "tests/test_db/demo_data.db"


@pytest.fixture
def client() -> SqliteDbClient:
    return SqliteDbClient(DB_PATH)


def test_get_applications(client: SqliteDbClient):
    apps = client.get_applications()
    target_apps = ["field-service-os", "supplier-os-hub"]
    assert apps == target_apps


def test_get_min_max_date(client: SqliteDbClient):
    min_date_fso, max_date_fso = client.get_min_max_date("field-service-os")
    assert min_date_fso == "01-01-2024"
    assert max_date_fso == "03-01-2024"

    min_date_soh, max_date_soh = client.get_min_max_date("supplier-os-hub")
    assert min_date_soh == "01-01-2024"
    assert max_date_soh == "03-01-2024"


def test_get_customers(client: SqliteDbClient):
    customers_fso = client.get_customers("field-service-os")
    target_customers_fso = ["atlascopco-pm-demo", "behringer-pmcs", "bkw-pm-demo"]
    assert customers_fso == target_customers_fso

    customers_soh = client.get_customers("supplier-os-hub")
    target_customers_soh = [
        "alpha-supplier-os-hub",
        "beta-supplier-os-hub",
        "hotfix-supplier-os-data-provider",
    ]
    assert customers_soh == target_customers_soh


def test_get_groups(client: SqliteDbClient):
    groups_fso = client.get_groups("field-service-os")
    assert isinstance(groups_fso, list)
    groups_soh = client.get_groups("supplier-os-hub")
    assert isinstance(groups_soh, list)


def test_get_all_groups(client: SqliteDbClient):
    groups = client.get_all_groups()
    assert isinstance(groups, list)


def test_get_keys(client: SqliteDbClient):
    key_cols = ["CustomerName", "Date", "Action"]

    # field-service-os
    keys_fso = client.get_keys("field-service-os", key_cols)
    assert list(keys_fso.columns) == key_cols
    customer_names_fso = ["atlascopco-pm-demo", "behringer-pmcs", "bkw-pm-demo"]
    assert all(name in keys_fso["CustomerName"] for name in customer_names_fso)
    dates_fso = ["01-01-2024", "02-01-2024", "03-01-2024"]
    assert all(date in keys_fso["Date"] for date in dates_fso)
    assert all(action in keys_fso["Action"] for action in ACTIONS_LIST)

    # supplier-os-hub
    keys_soh = client.get_keys("supplier-os-hub", key_cols)
    assert list(keys_soh.columns) == key_cols
    customer_names_soh = [
        "alpha-supplier-os-hub",
        "beta-supplier-os-hub",
        "hotfix-supplier-os-data-provider",
    ]
    assert all(name in keys_soh["CustomerName"] for name in customer_names_soh)
    dates_soh = ["01-01-2024", "02-01-2024", "03-01-2024"]
    assert all(date in keys_soh["Date"] for date in dates_soh)
    assert all(action in keys_soh["Action"] for action in ACTIONS_LIST)


def test_load_data_cust_1_action_1_cust(client: SqliteDbClient):
    df = client.load_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="CustomerName",
        customer="behringer-pmcs",
        action="BO Create",
    )
    expected_df = pl.DataFrame(
        {"CustomerName": ["behringer-pmcs"], "ExecutionTime": [443.0]}
    )
    assert_frame_equal(df, expected_df)


def test_load_data_cust_all_actions_1_cust(client: SqliteDbClient):
    df = client.load_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="CustomerName",
        customer="behringer-pmcs",
    )
    expected_df = pl.DataFrame(
        {"CustomerName": ["behringer-pmcs"], "ExecutionTime": [16458569.0]}
    )
    assert_frame_equal(df, expected_df)


def test_load_data_cust_1_action_all_cust(client: SqliteDbClient):
    df = client.load_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="CustomerName",
        action="BO Create",
    )
    expected_df = pl.DataFrame(
        {
            "CustomerName": ["atlascopco-pm-demo", "behringer-pmcs", "bkw-pm-demo"],
            "ExecutionTime": [0.0, 443.0, 0.0],
        }
    )
    assert_frame_equal(df, expected_df)


def test_load_data_cust_timerange(client: SqliteDbClient):
    df = client.load_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="CustomerName",
        customer="behringer-pmcs",
        action="BO Create",
        time_range=("01-01-2024", "02-01-2024"),
    )
    expected_df = pl.DataFrame(
        {
            "CustomerName": ["behringer-pmcs"],
            "ExecutionTime": [0.0],
        }
    )
    assert_frame_equal(df, expected_df)

    df = client.load_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="CustomerName",
        customer="behringer-pmcs",
        action="BO Create",
        time_range=("01-01-2024", "03-01-2024"),
    )
    expected_df = pl.DataFrame(
        {
            "CustomerName": ["behringer-pmcs"],
            "ExecutionTime": [443.0],
        }
    )
    assert_frame_equal(df, expected_df)


def test_load_data_date(client: SqliteDbClient):
    df = client.load_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="Date",
        action="BO Create",
    )
    expected_df = pl.DataFrame(
        {
            "Date": ["01-01-2024", "02-01-2024", "03-01-2024"],
            "ExecutionTime": [0.0, 0.0, 443.0],
        }
    )
    assert_frame_equal(df, expected_df)
