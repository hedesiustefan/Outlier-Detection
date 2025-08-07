import os
from typing import List, Literal, Dict, Any

from emtp_anomaly_utils.preprocessing_steps.preprocessing_step import PreprocessingStep
from emtp_anomaly_utils.constants import DEMO_APPLICATION_DICT


class PreprocessorPipeline:
    """
    A pipeline that applies preprocessing steps sequentially to customer usage data.

    This class manages the execution of multiple preprocessing steps in order,
    passing the output of each step as input to the next step. It handles both
    demo and production data types and maintains application dictionaries for
    steps that require them.
    """

    def __init__(self, data_type: Literal["demo", "prod"]) -> None:
        """
        Initialize the preprocessing pipeline.

        Args:
            data_type (Literal["demo", "prod"]): Type of data to process
        """
        self.data_type = data_type
        self.steps: List[PreprocessingStep] = []
        self.application_dict: Dict[str, Any] = None

    def add_step(self, step: PreprocessingStep) -> "PreprocessorPipeline":
        """
        Add a preprocessing step to the pipeline.

        Args:
            step (PreprocessingStep): The preprocessing step to add

        Returns:
            PreprocessorPipeline: Self for method chaining
        """
        self.steps.append(step)
        return self

    def run(self, initial_directory: str) -> str:
        """
        Execute the pipeline starting from the initial directory.

        Args:
            initial_directory (str): Directory containing the initial data

        Returns:
            str: Directory path containing the final processed data

        Raises:
            Exception: If any preprocessing step fails
        """
        current_dir = initial_directory

        # Calculate application dictionary once from the initial directory
        self.application_dict = self.get_application_dict(
            initial_directory, self.data_type
        )

        for i, step in enumerate(self.steps):
            print(f"Running step {i+1}: {step.__class__.__name__}")
            print(f"Input directory: {current_dir}")

            try:
                # Execute the step with appropriate parameters
                if (
                    step.__class__.__name__ == "GroupDataByApplication"
                    or step.__class__.__name__ == "CreateDataStats"
                ):
                    next_dir = step.step(
                        current_dir,
                        self.data_type,
                        application_dict=self.application_dict,
                    )
                else:
                    next_dir = step.step(current_dir, self.data_type)

                print(f"Output directory: {next_dir}")
                current_dir = next_dir

            except Exception as e:
                print(f"❌ Error in step {i+1} ({step.__class__.__name__}): {e}")
                raise

        return current_dir

    def get_application_dict(
        self, input_dir: str, data_type: Literal["prod", "demo"]
    ) -> Dict[str, Any]:
        """
        Get the application dictionary based on data type.

        Args:
            input_dir (str): Directory containing input data files
            data_type (Literal["prod", "demo"]): Type of data being processed

        Returns:
            Dict[str, Any]: Dictionary mapping application names to configurations

        Raises:
            ValueError: If an invalid data type is specified
        """
        if data_type == "demo":
            return DEMO_APPLICATION_DICT
        elif data_type == "prod":
            application_dict = {}
            for filename in os.listdir(input_dir):
                if filename.endswith(".json"):
                    app_name = self.get_app_name_from_file(filename, data_type)
                    if app_name:
                        application_dict[app_name] = []
            return application_dict
        else:
            raise ValueError("Invalid data type specified. Use 'demo' or 'prod'.")

    def get_app_name_from_file(
        self, filename: str, data_type: Literal["prod", "demo"]
    ) -> str:
        """
        Extract application name from filename.

        Args:
            filename (str): Name of the data file
            data_type (Literal["prod", "demo"]): Type of data being processed

        Returns:
            str: Extracted application name

        Raises:
            NotImplementedError: If called with demo data type
            ValueError: If an invalid data type is specified
        """
        if data_type == "demo":
            raise NotImplementedError(
                "get_app_name_from_file is not implemented for demo data type, "
                "because demo data uses a predefined list of applications."
            )
        elif data_type == "prod":
            try:
                app_name = filename.split("~")[1].replace(".json", "")
                return app_name
            except IndexError:
                print(f"Warning: Could not extract app name from {filename}")
                return ""
        else:
            raise ValueError("Invalid data type specified. Use 'demo' or 'prod'.")
