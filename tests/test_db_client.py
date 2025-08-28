import pandas as pd
import polars as pl
import pytest
from polars.testing import assert_frame_equal

from emtp_anomaly_utils.db_client import SqliteDbClient

DB_PATH = "tests/test_db/demo_data.db"

# Define common actions found in test data (avoiding undefined ACTIONS_LIST)
COMMON_ACTIONS = ["BO Create", "Email Create", "IntegrationIn", "User session", "Customer Edit"]


@pytest.fixture
def client() -> SqliteDbClient:
    return SqliteDbClient(DB_PATH)


def test_get_applications(client: SqliteDbClient):
    apps = client.get_applications()
    target_apps = ["field-service-os", "supplier-os-hub"]
    assert apps == target_apps


def test_get_min_max_date(client: SqliteDbClient):
    min_date_fso, max_date_fso = client.get_min_max_date("field-service-os")
    assert min_date_fso == "2024-01-01"
    assert max_date_fso == "2024-01-03"

    min_date_soh, max_date_soh = client.get_min_max_date("supplier-os-hub")
    assert min_date_soh == "2024-01-01"
    assert max_date_soh == "2024-01-03"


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
    dates_fso = ["2024-01-01", "2024-01-02", "2024-01-03"]
    assert all(date in keys_fso["Date"] for date in dates_fso)
    assert all(action in keys_fso["Action"] for action in COMMON_ACTIONS)

    # supplier-os-hub
    keys_soh = client.get_keys("supplier-os-hub", key_cols)
    assert list(keys_soh.columns) == key_cols
    customer_names_soh = [
        "alpha-supplier-os-hub",
        "beta-supplier-os-hub",
        "hotfix-supplier-os-data-provider",
    ]
    assert all(name in keys_soh["CustomerName"] for name in customer_names_soh)
    dates_soh = ["2024-01-01", "2024-01-02", "2024-01-03"]
    assert all(date in keys_soh["Date"] for date in dates_soh)
    assert all(action in keys_soh["Action"] for action in COMMON_ACTIONS)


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
        time_range=("2024-01-01", "2024-01-02"),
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
        time_range=("2024-01-01", "2024-01-03"),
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
            "Date": ["2024-01-01", "2024-01-02", "2024-01-03"],
            "ExecutionTime": [0.0, 0.0, 443.0],
        }
    )
    assert_frame_equal(df, expected_df)


def test_get_statistical_data_customer_grouping(client: SqliteDbClient):
    """Test get_statistical_data with customer grouping type."""
    stats = client.get_statistical_data(
        app="field-service-os", grouping_type="customer"
    )

    # Should return pandas DataFrame
    assert isinstance(stats, pd.DataFrame)

    # Should have the correct columns (CustomerName, Action, and 4 numeric metrics)
    expected_cols = ["CustomerName", "Action", "CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
    assert list(stats.columns) == expected_cols

    # Should exclude Date column (customer grouping averages across all days)
    assert "Date" not in stats.columns

    # Should have data for the expected customers
    expected_customers = ["atlascopco-pm-demo", "behringer-pmcs", "bkw-pm-demo"]
    actual_customers = sorted(stats["CustomerName"].unique())
    assert actual_customers == expected_customers

    # Values should be numeric (averages)
    numeric_cols = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
    for col in numeric_cols:
        assert stats[col].dtype in ['float64', 'int64', 'Float64', 'Int64']


def test_get_statistical_data_time_grouping(client: SqliteDbClient):
    """Test get_statistical_data with time grouping type."""
    stats = client.get_statistical_data(
        app="field-service-os", grouping_type="time"
    )

    # Should return pandas DataFrame
    assert isinstance(stats, pd.DataFrame)

    # Should have the correct columns (Date, Action, and 4 numeric metrics)
    expected_cols = ["Date", "Action", "CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
    assert list(stats.columns) == expected_cols

    # Should exclude CustomerName column (time grouping averages across all customers)
    assert "CustomerName" not in stats.columns

    # Should have data for the expected dates
    expected_dates = ["2024-01-01", "2024-01-02", "2024-01-03"]
    actual_dates = sorted(stats["Date"].unique())
    assert actual_dates == expected_dates

    # Values should be numeric (averages)
    numeric_cols = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
    for col in numeric_cols:
        assert stats[col].dtype in ['float64', 'int64', 'Float64', 'Int64']


def test_get_statistical_data_with_group_filter(client: SqliteDbClient):
    """Test get_statistical_data with group filtering."""
    # Get all groups first
    all_groups = client.get_all_groups()

    if all_groups:  # Only test if groups exist
        # Test with specific group
        stats_filtered = client.get_statistical_data(
            app="field-service-os",
            grouping_type="customer",
            group=str(all_groups[0])
        )

        # Test with "All" group (should be same as no filter)
        stats_all = client.get_statistical_data(
            app="field-service-os",
            grouping_type="customer",
            group="All"
        )

        stats_no_filter = client.get_statistical_data(
            app="field-service-os",
            grouping_type="customer"
        )

        # Should return pandas DataFrame
        assert isinstance(stats_filtered, pd.DataFrame)
        assert isinstance(stats_all, pd.DataFrame)

        # "All" should be same as no filter
        pd.testing.assert_frame_equal(stats_all.sort_values(["CustomerName", "Action"]).reset_index(drop=True),
                                    stats_no_filter.sort_values(["CustomerName", "Action"]).reset_index(drop=True))

        # Filtered should have same or fewer rows than unfiltered
        assert len(stats_filtered) <= len(stats_no_filter)


def test_get_statistical_data_invalid_grouping_type(client: SqliteDbClient):
    """Test get_statistical_data with invalid grouping type."""
    with pytest.raises(ValueError, match="grouping_type must be either 'customer' or 'time'"):
        client.get_statistical_data(
            app="field-service-os",
            grouping_type="invalid"
        )


def test_get_statistical_data_both_apps(client: SqliteDbClient):
    """Test get_statistical_data works with both test applications."""
    apps = ["field-service-os", "supplier-os-hub"]

    for app in apps:
        # Test customer grouping
        customer_stats = client.get_statistical_data(app=app, grouping_type="customer")
        assert isinstance(customer_stats, pd.DataFrame)
        assert len(customer_stats) > 0
        assert "CustomerName" in customer_stats.columns
        assert "Date" not in customer_stats.columns

        # Test time grouping
        time_stats = client.get_statistical_data(app=app, grouping_type="time")
        assert isinstance(time_stats, pd.DataFrame)
        assert len(time_stats) > 0
        assert "Date" in time_stats.columns
        assert "CustomerName" not in time_stats.columns


def test_get_statistical_data_consistency_with_manual_calculation(client: SqliteDbClient):
    """Test that get_statistical_data results match manual calculation."""
    app = "field-service-os"

    # Get raw data
    raw_data = client.load_data(app=app)

    # Manual calculation for customer grouping
    raw_df = raw_data.to_pandas()

    # Convert numeric columns to proper types (handle string/object types)
    numeric_cols = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
    for col in numeric_cols:
        if col in raw_df.columns:
            raw_df[col] = pd.to_numeric(raw_df[col], errors='coerce').fillna(0)

    manual_customer_stats = raw_df.groupby(["CustomerName", "Action"])[
        numeric_cols
    ].mean().reset_index()

    # Get stats using our method
    method_customer_stats = client.get_statistical_data(app=app, grouping_type="customer")

    # Sort both for comparison
    manual_sorted = manual_customer_stats.sort_values(["CustomerName", "Action"]).reset_index(drop=True)
    method_sorted = method_customer_stats.sort_values(["CustomerName", "Action"]).reset_index(drop=True)

    # Should have same shape
    assert manual_sorted.shape == method_sorted.shape

    # Should have same customer-action pairs
    manual_pairs = set(zip(manual_sorted["CustomerName"], manual_sorted["Action"]))
    method_pairs = set(zip(method_sorted["CustomerName"], method_sorted["Action"]))
    assert manual_pairs == method_pairs

    # Numeric values should be close (allowing for floating point precision differences)
    for col in numeric_cols:
        if col in manual_sorted.columns and col in method_sorted.columns:
            # Convert both to numeric and compare
            manual_values = pd.to_numeric(manual_sorted[col], errors='coerce').fillna(0)
            method_values = pd.to_numeric(method_sorted[col], errors='coerce').fillna(0)

            pd.testing.assert_series_equal(
                manual_values.round(6),
                method_values.round(6),
                check_names=False
            )
