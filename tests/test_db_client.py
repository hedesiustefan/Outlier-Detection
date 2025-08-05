from emtp_anomaly_utils.db_client import SqliteDBClient
import pytest
import pandas as pd

DB_PATH = "tests/test_db/demo_data.db"


@pytest.fixture
def client() -> SqliteDBClient:
    return SqliteDBClient(DB_PATH)


def test_get_applications(client: SqliteDBClient):
    apps = client.get_applications()
    target_apps = ["field-service-os", "supplier-os-hub"]
    assert apps == target_apps


def test_get_min_max_date(client: SqliteDBClient):
    min_date_fso, max_date_fso = client.get_min_max_date("field-service-os")
    assert min_date_fso == "01-01-2024"
    assert max_date_fso == "03-01-2024"

    min_date_soh, max_date_soh = client.get_min_max_date("supplier-os-hub")
    assert min_date_soh == "01-01-2024"
    assert max_date_soh == "03-01-2024"


def test_get_customers(client: SqliteDBClient):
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


def test_get_groups(client: SqliteDBClient):
    groups_fso = client.get_groups("field-service-os")
    assert isinstance(groups_fso, list)
    groups_soh = client.get_groups("supplier-os-hub")
    assert isinstance(groups_soh, list)


def test_load_grouped_data_cust_1_action_1_cust(client: SqliteDBClient):
    df = client.load_grouped_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="CustomerName",
        customer="behringer-pmcs",
        action="BO Create",
    )
    expected_df = pd.DataFrame(
        {"CustomerName": ["behringer-pmcs"], "SUM(ExecutionTime)": [443.0]}
    )
    pd.testing.assert_frame_equal(df, expected_df)


def test_load_grouped_data_cust_all_actions_1_cust(client: SqliteDBClient):
    df = client.load_grouped_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="CustomerName",
        customer="behringer-pmcs",
    )
    expected_df = pd.DataFrame(
        {"CustomerName": ["behringer-pmcs"], "SUM(ExecutionTime)": [16458569.0]}
    )
    pd.testing.assert_frame_equal(df, expected_df)


def test_load_grouped_data_cust_1_action_all_cust(client: SqliteDBClient):
    df = client.load_grouped_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="CustomerName",
        action="BO Create",
    )
    expected_df = pd.DataFrame(
        {
            "CustomerName": ["atlascopco-pm-demo", "behringer-pmcs", "bkw-pm-demo"],
            "SUM(ExecutionTime)": [0.0, 443.0, 0.0],
        }
    )
    pd.testing.assert_frame_equal(df, expected_df)


def test_load_grouped_data_cust_timerange(client: SqliteDBClient):
    df = client.load_grouped_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="CustomerName",
        customer="behringer-pmcs",
        action="BO Create",
        time_range=("01-01-2024", "02-01-2024"),
    )
    expected_df = pd.DataFrame(
        {
            "CustomerName": ["behringer-pmcs"],
            "SUM(ExecutionTime)": [0.0],
        }
    )
    pd.testing.assert_frame_equal(df, expected_df)

    df = client.load_grouped_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="CustomerName",
        customer="behringer-pmcs",
        action="BO Create",
        time_range=("01-01-2024", "03-01-2024"),
    )
    expected_df = pd.DataFrame(
        {
            "CustomerName": ["behringer-pmcs"],
            "SUM(ExecutionTime)": [443.0],
        }
    )
    pd.testing.assert_frame_equal(df, expected_df)


def test_load_grouped_data_date(client: SqliteDBClient):
    df = client.load_grouped_data(
        app="field-service-os",
        metric="ExecutionTime",
        group_by="Date",
        action="BO Create",
    )
    expected_df = pd.DataFrame(
        {
            "Date": ["01-01-2024", "02-01-2024", "03-01-2024"],
            "SUM(ExecutionTime)": [0.0, 0.0, 443.0],
        }
    )
    pd.testing.assert_frame_equal(df, expected_df)


def test_aggregate_data_generic(client: SqliteDBClient):
    agg_cust = client.aggregate_data(
        app="field-service-os", aggregate_by="CustomerName", aggregation_type="mean"
    )
    assert list(agg_cust.columns) == ["CustomerName", "Action_Metric", "mean"]

    agg_time = client.aggregate_data(
        app="field-service-os", aggregate_by="Date", aggregation_type="mean"
    )
    assert list(agg_time.columns) == ["Date", "Action_Metric", "mean"]
