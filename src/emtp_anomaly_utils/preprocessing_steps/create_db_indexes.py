from typing import Any, Dict, Literal

from emtp_anomaly_utils.index_manager import IndexManager
from emtp_anomaly_utils.preprocessing_steps.preprocessing_step import \
    PreprocessingStep


class CreateDbIndexes(PreprocessingStep):
    """
    Creates indexes on the Group column for all applicable tables in the SQLite DB.

    This step should run after the database is created (DataToDb) and after the
    Group column is added (AddGroupColumnToDb). It leverages IndexManager to
    create indexes to speed up queries filtering by the Group column.
    """

    def __init__(self, force: bool = False) -> None:
        super().__init__()
        self.force = force

    def step(
        self,
        input_dir: str,
        data_type: Literal["demo", "prod"],
        output_base_dir: str = "",
        application_dict: Dict[str, Any] | None = None,
    ) -> str:
        """
        Create indexes for all tables that have a Group column.

        Args:
            input_dir: Directory containing the SQLite database
            data_type: "demo" or "prod"
            output_base_dir: Unused for this step
            application_dict: Unused for this step

        Returns:
            str: The input directory (no new directories are created)
        """
        db_path = f"{input_dir}/{data_type}_data.db"

        manager = IndexManager(db_path)
        results = manager.create_all_indexes(force=self.force)
        created = sum(1 for ok in results.values() if ok)
        total = len(results)
        print(f"Created indexes for {created}/{total} tables")

        return input_dir

