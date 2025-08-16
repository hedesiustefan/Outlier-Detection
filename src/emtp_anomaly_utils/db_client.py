import sqlite3
from typing import List, Optional, Tuple

import pandas as pd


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
        """Get all customers that use the given app. Will return them in a sorted fashion."""
        df = pd.read_sql(f"SELECT DISTINCT CustomerName FROM `{app}`", conn)
        return sorted(df["CustomerName"].dropna().tolist())

    @with_db_connection
    def get_groups(self, app: str, conn=None) -> list:
        """Get all groups for a given app."""
        df = pd.read_sql(f'SELECT DISTINCT "Group" AS "Group" FROM "{app}"', conn)
        return sorted(df["Group"].dropna().tolist())

    @with_db_connection
    def get_all_groups(self, conn=None) -> list:
        """Get all unique groups across all applications."""
        all_groups = set()
        for app in self.get_applications():
            df = pd.read_sql(
                f'SELECT DISTINCT "Group" FROM "{app}" ORDER BY "Group"', conn
            )
            all_groups.update(df["Group"].dropna().tolist())
        return sorted(list(all_groups))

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
        conn: object = None,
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
            # Convert date strings to YYYY-MM-DD format for proper comparison
            start_date_converted = pd.to_datetime(
                start_date, format="%d-%m-%Y"
            ).strftime("%Y-%m-%d")
            end_date_converted = pd.to_datetime(end_date, format="%d-%m-%Y").strftime(
                "%Y-%m-%d"
            )
            where_clauses.append(
                f"date(substr(Date, 7, 4) || '-' || substr(Date, 4, 2) || '-' || substr(Date, 1, 2)) "
                f"BETWEEN '{start_date_converted}' AND '{end_date_converted}'"
            )

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        # Map TimeRange to Date for the database query
        db_group_by = "Date" if group_by == "TimeRange" else group_by

        # Add ORDER BY clause to sort dates chronologically
        if db_group_by == "Date":
            order_by_sql = "ORDER BY date(substr(Date, 7, 4) || '-' || substr(Date, 4, 2) || '-' || substr(Date, 1, 2))"
        else:
            order_by_sql = f"ORDER BY {db_group_by}"

        query = (
            f"SELECT {db_group_by}, SUM({metric}) AS {metric} "
            f'FROM "{app}" {where_sql} '
            f"GROUP BY {db_group_by} "
            f"{order_by_sql}"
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

    @with_db_connection
    def load_filtered_data(
        self,
        app: str,
        customer: str = None,
        action: str = None,
        group: str = None,
        conn=None,
    ) -> pd.DataFrame:
        """
        Load all data for a given app with optional filtering by customer, action, and group.
        """
        where_clauses = []

        if customer is not None and customer != "All":
            where_clauses.append(f"CustomerName = '{customer}'")
        if action is not None and action != "All":
            where_clauses.append(f"Action = '{action}'")
        if group is not None and group != "All":
            where_clauses.append(f"\"Group\" = '{group}'")

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        query = f'SELECT * FROM "{app}" {where_sql}'

        df = pd.read_sql(query, conn)
        return df

    @with_db_connection
    def get_actions(self, app: str, customer: str = None, conn=None) -> List[str]:
        """Get all actions for a given app, optionally filtered by customer."""
        if customer and customer != "All":
            df = pd.read_sql(
                f"SELECT DISTINCT Action FROM `{app}` WHERE CustomerName = ?",
                conn,
                params=[customer],
            )
        else:
            df = pd.read_sql(f"SELECT DISTINCT Action FROM `{app}`", conn)
        return sorted(df["Action"].dropna().tolist())

    @with_db_connection
    def get_filtered_data_with_time_range(
        self,
        app: str,
        customer: str = "All",
        action: str = "All",
        group: str = "All",
        time_range: Tuple[str, str] = None,
        conn=None,
    ) -> pd.DataFrame:
        """
        Load filtered data with time range filtering based on Date column.
        This method handles filtering with date strings in 'dd-mm-yyyy' format.
        """
        query = f"SELECT * FROM `{app}` WHERE 1=1"
        params = []

        if customer != "All":
            query += " AND CustomerName = ?"
            params.append(customer)
        if action != "All":
            query += " AND Action = ?"
            params.append(action)
        if group != "All":
            query += ' AND "Group" = ?'
            params.append(group)
        if time_range:
            start_date, end_date = time_range
            query += " AND Date >= ? AND Date <= ?"
            params.extend([start_date, end_date])

        df = pd.read_sql(query, conn, params=params)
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
    def get_existing_keys(
        self, app: str, key_cols: List[str], conn=None
    ) -> pd.DataFrame:
        """Get existing key combinations from a table."""
        try:
            key_cols_str = ", ".join(key_cols)
            query = f"SELECT {key_cols_str} FROM `{app}`"
            return pd.read_sql(query, conn)
        except Exception:
            # Table doesn't exist yet
            return pd.DataFrame()

    @with_db_connection
    def insert_data(self, df: pd.DataFrame, app: str, conn=None) -> None:
        """Insert data into a table."""
        df.to_sql(app, conn, if_exists="append", index=False)

    @with_db_connection
    def table_exists(self, app: str, conn=None) -> bool:
        """Check if a table exists in the database."""
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (app,)
        )
        return cursor.fetchone() is not None
