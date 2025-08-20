from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, Literal


class PreprocessingStep(ABC):
    """
    Abstract base class for preprocessing steps in the data pipeline.

    Each preprocessing step should inherit from this class and implement
    the step method to perform a specific data transformation.
    """

    def __init__(self) -> None:
        """Initialize the preprocessing step."""
        pass

    @abstractmethod
    def step(
        self,
        input_dir: str,
        data_type: Literal["demo", "prod"],
        output_base_dir: str = "data",
        application_dict: Dict[str, Any] = None,
    ) -> str:
        """
        Execute the preprocessing step.

        Args:
            input_dir (str): Directory containing the input data
            data_type (Literal["demo", "prod"]): Type of data being processed
            output_base_dir (str): Base directory for output files
            application_dict (Dict[str, Any], optional): Dictionary mapping
                applications to their configurations

        Returns:
            str: Directory path containing the processed output data

        Raises:
            NotImplementedError: This method must be implemented by subclasses
        """
        pass

    def _ms_range_to_date(self, ms_range: str) -> str:
        """
        Convert millisecond timestamp range to YYYY-MM-DD format.

        Args:
            ms_range (str): Timestamp range in format "start_ms-end_ms"

        Returns:
            str: Date in YYYY-MM-DD format (using the end timestamp)
        """
        try:
            end_ms = ms_range.split("-")[1]
            dt = datetime.fromtimestamp(int(end_ms) / 1000, tz=timezone.utc)
            return dt.strftime("%Y-%m-%d")
        except (ValueError, IndexError, AttributeError) as e:
            print(f"Warning: Could not parse timestamp range '{ms_range}': {e}")
            return ""
