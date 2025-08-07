import os
from typing import List, Literal, Dict, Any, Optional, Union

from emtp_anomaly_utils.preprocessing_steps.preprocessing_step import PreprocessingStep
from emtp_anomaly_utils.constants import DEMO_APPLICATION_DICT


class PipelineStep:
    """Represents a step in the pipeline with its dependencies."""

    def __init__(
        self,
        step: PreprocessingStep,
        depends_on: Optional[Union[str, List[str]]] = None,
    ):
        self.step = step
        self.name = step.__class__.__name__
        # Convert single dependency to list for uniform handling
        if depends_on is None:
            self.depends_on = []
        elif isinstance(depends_on, str):
            self.depends_on = [depends_on]
        else:
            self.depends_on = depends_on


class PreprocessorPipeline:
    """
    A pipeline that applies preprocessing steps with support for branching dependencies.

    This class manages the execution of multiple preprocessing steps, allowing steps
    to depend on specific previous steps rather than just the immediately preceding one.
    It handles both demo and production data types and maintains application dictionaries
    for steps that require them.
    """

    def __init__(self, data_type: Literal["demo", "prod"]) -> None:
        """
        Initialize the preprocessing pipeline.

        Args:
            data_type (Literal["demo", "prod"]): Type of data to process
        """
        self.data_type = data_type
        self.steps: List[PipelineStep] = []
        self.application_dict: Dict[str, Any] = None
        self.step_outputs: Dict[str, str] = {}  # Store outputs of each step

    def add_step(
        self,
        step: PreprocessingStep,
        depends_on: Optional[Union[str, List[str]]] = None,
    ) -> "PreprocessorPipeline":
        """
        Add a preprocessing step to the pipeline with optional dependencies.

        Args:
            step (PreprocessingStep): The preprocessing step to add
            depends_on (Optional[Union[str, List[str]]]): Name(s) of step(s) this step depends on.
                If None, depends on the previous step (or initial directory if first step).

        Returns:
            PreprocessorPipeline: Self for method chaining
        """
        pipeline_step = PipelineStep(step, depends_on)
        self.steps.append(pipeline_step)
        return self

    def run(self, initial_directory: str) -> str:
        """
        Execute the pipeline starting from the initial directory.

        Args:
            initial_directory (str): Directory containing the initial data

        Returns:
            str: Directory path containing the final processed data (last executed step)

        Raises:
            Exception: If any preprocessing step fails
            ValueError: If dependencies are invalid
        """
        # Track completed steps and their outputs
        self.step_outputs = {"initial": initial_directory}
        executed_steps = set(["initial"])

        # Execute steps in dependency order
        remaining_steps = list(self.steps)
        last_output = initial_directory

        while remaining_steps:
            # Find steps that can be executed (all dependencies satisfied)
            executable_steps = []
            for pipeline_step in remaining_steps:
                if not pipeline_step.depends_on:
                    # No dependencies specified - can always execute (if it's the first step)
                    # or depends on the most recently completed step
                    executable_steps.append(pipeline_step)
                else:
                    # Check if all dependencies are satisfied
                    if all(dep in executed_steps for dep in pipeline_step.depends_on):
                        executable_steps.append(pipeline_step)

            if not executable_steps:
                unmet_deps = []
                for pipeline_step in remaining_steps:
                    missing_deps = [
                        dep
                        for dep in pipeline_step.depends_on
                        if dep not in executed_steps
                    ]
                    if missing_deps:
                        unmet_deps.append(
                            f"{pipeline_step.name}: missing {missing_deps}"
                        )
                raise ValueError(
                    f"Circular or invalid dependencies detected: {unmet_deps}"
                )

            # Execute all ready steps
            for pipeline_step in executable_steps:
                step_input = self._get_step_input(pipeline_step, initial_directory)

                print(f"Running step: {pipeline_step.name}")
                print(f"Input directory: {step_input}")

                try:
                    if pipeline_step.name == "FormatData":
                        next_dir = pipeline_step.step.step(step_input, self.data_type)
                        self.application_dict = self.get_application_dict(
                            next_dir, self.data_type
                        )
                    # Execute the step with appropriate parameters
                    if (
                        pipeline_step.name == "GroupDataByApplication"
                        or pipeline_step.name == "CreateDataStats"
                    ):
                        next_dir = pipeline_step.step.step(
                            step_input,
                            self.data_type,
                            application_dict=self.application_dict,
                        )

                    else:
                        next_dir = pipeline_step.step.step(step_input, self.data_type)

                    print(f"Output directory: {next_dir}")

                    # Store the output for this step
                    self.step_outputs[pipeline_step.name] = next_dir
                    executed_steps.add(pipeline_step.name)
                    last_output = next_dir

                except Exception as e:
                    print(f"❌ Error in step {pipeline_step.name}: {e}")
                    raise

                # Remove from remaining steps
                remaining_steps.remove(pipeline_step)

        return last_output

    def _get_step_input(
        self, pipeline_step: PipelineStep, initial_directory: str
    ) -> str:
        """
        Get the input directory for a given step based on its dependencies.

        Args:
            pipeline_step (PipelineStep): The step to get input for
            initial_directory (str): The initial input directory

        Returns:
            str: Input directory path for the step
        """
        if not pipeline_step.depends_on:
            # No specific dependency - use initial directory for first step,
            # or the most recently completed step output
            if len(self.step_outputs) == 1:  # Only "initial"
                return initial_directory
            else:
                # Find the most recently executed step by going through pipeline order
                for step in reversed(self.steps):
                    if step.name in self.step_outputs:
                        return self.step_outputs[step.name]
                return initial_directory
        elif len(pipeline_step.depends_on) == 1:
            # Single dependency
            dep_name = pipeline_step.depends_on[0]
            if dep_name == "initial":
                return initial_directory
            return self.step_outputs[dep_name]
        else:
            # Multiple dependencies - use the first dependency for now
            # This could be extended for more complex dependency logic
            dep_name = pipeline_step.depends_on[0]
            if dep_name == "initial":
                return initial_directory
            return self.step_outputs[dep_name]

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
