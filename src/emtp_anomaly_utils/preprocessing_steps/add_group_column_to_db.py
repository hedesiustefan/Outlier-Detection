import shutil
import sqlite3
from typing import Literal, Dict, Any

from emtp_anomaly_utils.preprocessing_steps.preprocessing_step import PreprocessingStep


class AddGroupColumnToDb(PreprocessingStep):
    """
    Adds a 'Group' column to all tables in a SQLite database.

    This preprocessing step adds a new integer column named 'Group' with a
    default value of 0 to all tables in the specified database. This column
    can later be used for grouping data during analysis.
    """

    def __init__(self) -> None:
        """Initialize the AddGroupColumnToDb preprocessing step."""
        super().__init__()

    def step(
        self,
        input_dir: str,
        data_type: Literal["demo", "prod"],
        output_base_dir: str = "",
        application_dict: Dict[str, Any] = None,
    ) -> str:
        """
        Add a 'Group' column to all tables in the database.

        Args:
            input_dir (str): Directory containing the database file
            data_type (Literal["demo", "prod"]): Type of data being processed
            output_base_dir (str): Directory for output database (if different from input)
            application_dict (Dict[str, Any], optional): Not used in this step

        Returns:
            str: Directory path containing the modified database

        Raises:
            sqlite3.OperationalError: If there are issues modifying the database
        """
        db_path = f"{input_dir}/{data_type}_data.db"

        # Copy the database if an output directory is specified
        # This improves testability by preserving the original database
        if output_base_dir != "":
            dest_path = f"{output_base_dir}/{data_type}_data.db"
            shutil.copy(db_path, dest_path)
            db_path = dest_path

        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Get all user-created tables (excluding SQLite system tables)
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
        )
        tables = cursor.fetchall()

        for table in tables:
            table_name = table[0]

            # Skip customer ID mapping tables
            if "custid-to-name" in table_name:
                continue

            try:
                cursor.execute(
                    f"ALTER TABLE `{table_name}` ADD COLUMN `Group` INTEGER DEFAULT 0;"
                )
                print(f"✅ Added Group column to table: {table_name}")
            except sqlite3.OperationalError as e:
                if "duplicate column name" in str(e):
                    print(f"ℹ️  Group column already exists in table: {table_name}")
                else:
                    print(f"❌ Error adding Group column to table {table_name}: {e}")

        conn.commit()
        conn.close()

        return input_dir if output_base_dir == "" else output_base_dir
