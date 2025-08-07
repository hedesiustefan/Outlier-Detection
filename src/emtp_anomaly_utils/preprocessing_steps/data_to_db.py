import pandas as pd
import os
import sqlite3
from typing import Literal, Dict, Any

from emtp_anomaly_utils.preprocessing_steps.preprocessing_step import PreprocessingStep


class DataToDb(PreprocessingStep):
    """
    Converts CSV files to SQLite database tables.

    This preprocessing step reads all CSV files from the input directory
    and creates corresponding tables in a SQLite database. Each CSV file
    becomes a table with the same name (minus the .csv extension).
    """

    def __init__(self) -> None:
        """Initialize the DataToDb preprocessing step."""
        pass

    def step(
        self,
        input_dir: str,
        data_type: Literal["demo", "prod"],
        output_base_dir: str = "db",
        application_dict: Dict[str, Any] = None,
    ) -> str:
        """
        Convert CSV files to SQLite database tables.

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

                    # Process file in chunks for memory efficiency
                    chunk_size = 10000
                    chunks = pd.read_csv(file_path, chunksize=chunk_size)
                    first_chunk = next(chunks)

                    # Create table based on first chunk columns
                    columns = ", ".join(
                        [f'"{col}" TEXT' for col in first_chunk.columns]
                    )
                    cursor.execute(
                        f"""
                        CREATE TABLE IF NOT EXISTS "{table_name}" (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            {columns}
                        )
                        """
                    )
                    conn.commit()

                    # Insert first chunk data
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

                    # Process remaining chunks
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
                    print(f"❌ Error processing {filename}: {str(e)}")
                    continue

        conn.close()
        return output_base_dir
