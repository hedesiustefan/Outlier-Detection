import os
import sqlite3
from typing import Any, Dict, Literal

import pandas as pd
import polars as pl

from emtp_anomaly_utils.preprocessing_steps.preprocessing_step import \
    PreprocessingStep


class DataToDb(PreprocessingStep):
    """
    Converts CSV files to SQLite database tables.

    This preprocessing step reads all CSV files from the input directory
    and creates corresponding tables in a SQLite database. Each CSV file
    becomes a table with the same name (minus the .csv extension).
    """

    def __init__(self) -> None:
        """Initialize the DataToDb preprocessing step."""
        super().__init__()

    def step(
        self,
        input_dir: str,
        data_type: Literal["demo", "prod"],
        output_base_dir: str = "db",
        application_dict: Dict[str, Any] = None,
    ) -> str:
        """
        Convert CSV files to SQLite database tables using polars for better performance.

        Args:
            input_dir (str): Directory containing CSV files to convert
            data_type (Literal["demo", "prod"]): Type of data being processed
            output_base_dir (str): Directory where the database will be created
            application_dict (Dict[str, Any], optional): Not used in this step

        Returns:
            str: Directory path containing the created database

        Raises:
            sqlite3.Error: If there are issues creating the database or tables
        """
        db_path = f"{output_base_dir}/{data_type}_data.db"

        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Process each CSV file in the input directory
        for filename in os.listdir(input_dir):
            if filename.endswith(".csv"):
                file_path = os.path.join(input_dir, filename)
                print(f"Processing file: {filename}")

                try:
                    table_name = filename.replace(".csv", "")

                    # Check if table already exists
                    cursor.execute(
                        f'SELECT name FROM sqlite_master WHERE type="table" AND name="{table_name}"'
                    )
                    if cursor.fetchone():
                        print(f"🔁 Skipping duplicate table: {table_name}")
                        continue

                    # Read CSV using polars for better performance
                    df = pl.read_csv(file_path)

                    # Convert to pandas for SQLite compatibility
                    df_pandas = df.to_pandas()

                    # Create table and insert data using pandas' to_sql method
                    # This is more efficient than manual row-by-row insertion
                    df_pandas.to_sql(
                        table_name,
                        conn,
                        if_exists="replace",
                        index=True,
                        index_label="id",
                    )

                    print(f"✅ Added data from: {filename} ({len(df)} rows)")

                except Exception as e:
                    print(f"❌ Error processing {filename}: {str(e)}")
                    continue

        conn.close()
        return output_base_dir
