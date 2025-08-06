from ast import Tuple
import sqlite3
import pandas as pd
from typing import List, Tuple


def with_db_connection(method):
    """Decorator for db access"""

    def wrapper(self, *args, **kwargs):
        with sqlite3.connect(self.db_path) as conn:
            return method(self, *args, conn=conn, **kwargs)

    return wrapper


class SqliteApplicationClient:
    def __init__(self, db_path):
        self.db_path = db_path

    @with_db_connection
    def get_applications(self, conn=None) -> List[str]:
        """Get all applications from the database."""
        df = pd.read_sql(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';",
            conn,
        )
        apps = sorted(df["name"].tolist())
        apps_filtered = [app for app in apps if "custid-to-name" not in app]
        return apps_filtered

    @with_db_connection
    def get_min_max_date(self, app: str, conn=None) -> Tuple[str, str]:
        """Get the min date and the max date of a given application as strings in format 'dd-mm-yyyy'."""
        df = pd.read_sql(
            f"SELECT MIN(Date) as min_date, MAX(Date) as max_date FROM `{app}`",
            conn,
        )
        min_time = df["min_date"].iloc[0]
        max_time = df["max_date"].iloc[0]
        return min_time, max_time

    @with_db_connection
    def get_customers(self, app: str, conn=None) -> List[str]:
        """Get all customers that use the given app."""
        df = pd.read_sql(f"SELECT DISTINCT CustomerName FROM `{app}`", conn)
        return sorted(df["CustomerName"].dropna().tolist())

    @with_db_connection
    def get_groups(self, app: str, conn=None) -> list:
        """Get all groups for a given app."""
        df = pd.read_sql(f'SELECT DISTINCT "Group" AS "Group" FROM "{app}"', conn)
        return sorted(df["Group"].dropna().tolist())

    @with_db_connection
    def load_grouped_data(
        self,
        app: str,
        metric: str,
        group_by: str,
        customer: str = None,
        action: str = None,
        group: str = None,
        time_range: Tuple[str, str] = None,
        conn=None,
    ) -> pd.DataFrame:
        """
        Load grouped data for a given app, summing the metric per the specified group_by column.
        Optionally filter by customer, action, group, and time_range.
        """
        where_clauses = []

        if customer is not None and customer != "All":
            where_clauses.append(f"CustomerName = '{customer}'")
        if action is not None and action != "All":
            where_clauses.append(f"Action = '{action}'")
        if group is not None and group != "All":
            where_clauses.append(f"\"Group\" = '{group}'")
        if time_range is not None:
            start_date, end_date = time_range
            where_clauses.append(f"Date >= '{start_date}' AND Date <= '{end_date}'")

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        query = (
            f"SELECT {group_by}, SUM({metric}) AS {metric} "
            f'FROM "{app}" {where_sql} '
            f"GROUP BY {group_by}"
        )

        df = pd.read_sql(query, conn)

        return df

    @with_db_connection
    def aggregate_data(
        self,
        app: str,
        aggregate_by: str = "CustomerName",
        aggregation_type: str = "mean",
        conn=None,
    ) -> pd.DataFrame:
        df = pd.read_sql(f"SELECT * FROM `{app}`", conn)

        id_vars = [aggregate_by, "Action"]
        value_vars = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]

        melted = df.melt(
            id_vars=id_vars,
            value_vars=value_vars,
            var_name="Metric",
            value_name=aggregation_type,
        )
        melted[aggregation_type] = pd.to_numeric(
            melted[aggregation_type], errors="coerce"
        )
        melted["Action_Metric"] = melted["Action"] + "_" + melted["Metric"]

        grouped = (
            melted.groupby([aggregate_by, "Action_Metric"])
            .agg({aggregation_type: aggregation_type})
            .reset_index()
        )

        return grouped
