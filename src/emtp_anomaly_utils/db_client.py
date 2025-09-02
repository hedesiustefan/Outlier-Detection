import sqlite3
from typing import List, Tuple

import pandas as pd
import polars as pl


def with_db_connection(method):
    """Decorator for db access"""

    def wrapper(self, *args, **kwargs):
        with sqlite3.connect(self.db_path) as conn:
            return method(self, *args, conn=conn, **kwargs)

    return wrapper


class SqliteDbClient:
    def __init__(self, db_path: str):
        self.db_path = db_path

    @with_db_connection
    def get_applications(self, conn=None) -> List[str]:
        """Get all applications from the database."""
        apps_df = pl.read_database(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';",
            conn,
        )
        apps = sorted(apps_df["name"].to_list())
        apps_filtered = [app for app in apps if "custid-to-name" not in app]
        return apps_filtered

    @with_db_connection
    def get_min_max_date(self, app: str, conn=None) -> Tuple[str, str]:
        """Get the min date and the max date of a given application as strings in format 'yyyy-mm-dd'."""
        mm_date_df = pl.read_database(
            f"SELECT MIN(Date) as min_date, MAX(Date) as max_date FROM `{app}`",
            conn,
        )
        min_date = mm_date_df["min_date"][0]
        max_date = mm_date_df["max_date"][0]
        return min_date, max_date

    @with_db_connection
    def get_customers(self, app: str, conn=None) -> List[str]:
        """Get all customers that use the given app. Will return them in a sorted fashion."""
        df = pl.read_database(f"SELECT DISTINCT CustomerName FROM `{app}`", conn)
        return sorted(df["CustomerName"].drop_nulls().to_list())

    @with_db_connection
    def get_groups(self, app: str, conn=None) -> list:
        """Get all groups for a given app, using database indexing efficiently."""
        # Query only non-null groups, use GROUP BY to leverage index
        query = f"""
            SELECT "Group"
            FROM "{app}"
            WHERE "Group" IS NOT NULL
            GROUP BY "Group"
        """
        df = pl.read_database(query, conn)

        # Convert to list and sort
        return sorted(df["Group"].to_list())

    @with_db_connection
    def get_all_groups(self, conn=None) -> list:
        """Get all unique groups across all applications."""
        all_groups = set()
        for app in self.get_applications():
            all_groups |= set(self.get_groups(app))
        return sorted(list(all_groups))

    @with_db_connection
    def get_keys(self, app: str, key_cols: List[str], conn=None) -> pl.DataFrame:
        """Get existing key combinations from a table."""
        try:
            key_cols_str = ", ".join(key_cols)
            return pl.read_database(f"SELECT {key_cols_str} FROM `{app}`", conn)
        except Exception:
            # Table doesn't exist yet
            return pl.DataFrame()

    def _build_where_clause(
        self,
        customer: str = None,
        action: str = None,
        group: str = None,
        time_range: Tuple[str, str] = None,
    ) -> str:
        """Build WHERE clause for filtering data based on provided parameters."""
        where_clauses = []

        if customer is not None and customer != "All":
            where_clauses.append(f"CustomerName = '{customer}'")
        if action is not None and action != "All":
            where_clauses.append(f"Action = '{action}'")
        if group is not None and group != "All":
            where_clauses.append(f"\"Group\" = '{group}'")
        if time_range is not None:
            start_date, end_date = time_range
            # Dates are now stored in YYYY-MM-DD format, so we can compare directly
            # But we still need to handle input that might be in different formats
            import datetime

            # Try to parse the input dates - they could be in either format during transition
            try:
                # Try YYYY-MM-DD first
                start_date_obj = datetime.datetime.strptime(start_date, "%Y-%m-%d")
                end_date_obj = datetime.datetime.strptime(end_date, "%Y-%m-%d")
                start_date_converted = start_date
                end_date_converted = end_date
            except ValueError:
                # Fall back to DD-MM-YYYY for backward compatibility
                start_date_obj = datetime.datetime.strptime(start_date, "%d-%m-%Y")
                end_date_obj = datetime.datetime.strptime(end_date, "%d-%m-%Y")
                start_date_converted = start_date_obj.strftime("%Y-%m-%d")
                end_date_converted = end_date_obj.strftime("%Y-%m-%d")

            where_clauses.append(
                f"Date BETWEEN '{start_date_converted}' AND '{end_date_converted}'"
            )

        return f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    @with_db_connection
    def load_data(
        self,
        app: str,
        customer: str = None,
        action: str = None,
        group: str = None,
        time_range: Tuple[str, str] = None,
        metric: str = None,
        group_by: str = None,
        conn=None,
    ) -> pl.DataFrame:
        """
        Load data from the database with optional filtering and grouping.

        Args:
            app: Application name
            customer: Customer filter (None or "All" for no filter)
            action: Action filter (None or "All" for no filter)
            group: Group filter (None or "All" for no filter)
            time_range: Tuple of (start_date, end_date) in 'yyyy-mm-dd' format
            metric: Metric to sum when grouping (required if group_by is provided)
            group_by: Column to group by (if None, returns all rows without grouping)

        Returns:
            DataFrame with filtered and optionally grouped data
        """
        where_sql = self._build_where_clause(customer, action, group, time_range)

        if group_by is not None:
            # Grouped data mode
            if metric is None:
                raise ValueError(
                    "metric parameter is required when group_by is specified"
                )

            # Map TimeRange to Date for the database query
            db_group_by = "Date" if group_by == "TimeRange" else group_by

            # Add ORDER BY clause to sort dates chronologically
            # Since dates are now in YYYY-MM-DD format, we can sort them directly
            if db_group_by == "Date":
                order_by_sql = "ORDER BY Date"
            else:
                order_by_sql = f"ORDER BY {db_group_by}"

            query = (
                f"SELECT {db_group_by}, SUM({metric}) AS {metric} "
                f'FROM "{app}" {where_sql} '
                f"GROUP BY {db_group_by} "
                f"{order_by_sql}"
            )
        else:
            # Filtered data mode (all columns)
            query = f'SELECT * FROM "{app}" {where_sql}'

        df = pl.read_database(query, conn)
        return df

    @with_db_connection
    def update_group(self, app: str, row_id: int, new_group: int, conn=None) -> None:
        """Update the group for a specific row in the database."""
        cursor = conn.cursor()
        # First verify the row exists
        cursor.execute(f"SELECT id FROM `{app}` WHERE id = ?", (row_id,))
        if cursor.fetchone():
            cursor.execute(
                f"UPDATE `{app}` SET `Group` = ? WHERE id = ?",
                (int(new_group), row_id),
            )
            conn.commit()
        else:
            raise ValueError(f"Row with id {row_id} not found in table {app}")

    @with_db_connection
    def update_multiple_groups(
        self, app: str, row_ids: List[int], new_group: int, conn=None
    ) -> None:
        """Update the group for multiple rows in the database."""
        cursor = conn.cursor()
        # First verify the rows exist
        placeholders = ",".join("?" * len(row_ids))
        cursor.execute(f"SELECT id FROM `{app}` WHERE id IN ({placeholders})", row_ids)
        existing_ids = [row[0] for row in cursor.fetchall()]
        if existing_ids:
            cursor.execute(
                f"UPDATE `{app}` SET `Group` = ? WHERE id IN ({placeholders})",
                [int(new_group)] + existing_ids,
            )
            conn.commit()
        else:
            raise ValueError(f"None of the specified row IDs found in table {app}")

    @with_db_connection
    def insert_data(self, df: pd.DataFrame, app: str, conn=None) -> None:
        """Insert data into a table."""
        # DataFrame is already pandas, can use to_sql directly
        df.to_sql(app, conn, if_exists="append", index=False)

    @with_db_connection
    def get_statistical_data(
        self,
        app: str,
        grouping_type: str = "customer",
        group: str = None,
        conn=None,
    ) -> pd.DataFrame:
        """
        Calculate statistical summaries of usage data, grouped by customer or by time.

        This method replicates the functionality of the pre-calculated CSV stats files
        by calculating averages dynamically from the database.

        Args:
            app (str): Application name
            grouping_type (str): Either "customer" or "time"
                - "customer": Averages by customer across all days (excludes Date column)
                - "time": Averages by day across all customers (excludes CustomerName column)
            group (str): Optional group filter (None or "All" for no filter)
            conn: Database connection (provided by decorator)

        Returns:
            pd.DataFrame: DataFrame with statistical averages in the same format as CSV files
        """
        # Build WHERE clause for group filtering
        where_clauses = []
        if group is not None and group != "All":
            where_clauses.append(f'"Group" = \'{group}\'')
        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        # Define the metrics to calculate averages for
        numeric_columns = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]

        if grouping_type == "customer":
            # Group by CustomerName and Action, calculate mean of numeric columns
            # This excludes the Date column from the result
            select_cols = ["CustomerName", "Action"]
            group_by_cols = ["CustomerName", "Action"]
        elif grouping_type == "time":
            # Group by Date and Action, calculate mean of numeric columns
            # This excludes the CustomerName column from the result
            select_cols = ["Date", "Action"]
            group_by_cols = ["Date", "Action"]
        else:
            raise ValueError("grouping_type must be either 'customer' or 'time'")

        # Build the aggregation part of the query
        agg_cols = [f"AVG({col}) AS {col}" for col in numeric_columns]
        select_statement = ", ".join(select_cols + agg_cols)
        group_by_statement = ", ".join(group_by_cols)

        # Build the complete query
        query = f"""
            SELECT {select_statement}
            FROM "{app}"
            {where_sql}
            GROUP BY {group_by_statement}
            ORDER BY {", ".join(group_by_cols)}
        """

        # Execute query and return as pandas DataFrame
        df = pl.read_database(query, conn)
        return df.to_pandas()
