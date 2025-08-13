import os
import json
import re
import shutil
from typing import Literal, Dict, Any
from emtp_anomaly_utils.preprocessing_steps.preprocessing_step import PreprocessingStep


class FormatData(PreprocessingStep):
    """
    Formats raw customer usage data files.

    This preprocessing step handles different data formats:
    - Demo data: Renames files to follow consistent naming conventions
    - Prod data: Converts malformed JSON files to valid JSON format

    The formatting ensures that all subsequent processing steps can work
    with consistently structured data.
    """

    def __init__(self) -> None:
        """Initialize the FormatData preprocessing step."""
        super().__init__()

    def step(
        self,
        input_dir: str,
        data_type: Literal["demo", "prod"],
        output_base_dir: str = "data",
        application_dict: Dict[str, Any] = None,
    ) -> str:
        """
        Format raw customer usage data files.

        Args:
            input_dir (str): Directory containing raw data files
            data_type (Literal["demo", "prod"]): Type of data being processed
            output_base_dir (str): Base directory for output (not used directly)
            application_dict (Dict[str, Any], optional): Not used in this step

        Returns:
            str: Directory path containing the formatted data

        Raises:
            ValueError: If data_type is not "demo" or "prod"
            FileNotFoundError: If input directory doesn't exist
        """
        formatted_dir = os.path.join(
            os.path.dirname(input_dir), f"{data_type}_customer_usage_data"
        )

        if not os.path.exists(formatted_dir):
            if data_type == "demo":
                self.format_demo_data(input_dir=input_dir, formatted_dir=formatted_dir)
            elif data_type == "prod":
                self.format_prod_data(input_dir=input_dir, formatted_dir=formatted_dir)
            else:
                raise ValueError("Data type must be either 'demo' or 'prod'")
        else:
            print(f"Data has already been formatted at: {formatted_dir}")

        return formatted_dir

    def format_demo_data(self, input_dir: str, formatted_dir: str) -> str:
        """
        Format demo data by renaming files to match naming conventions.

        Renames files containing 'supplier-os-hub' to follow the pattern used
        by other application files in the dataset.

        Args:
            input_dir (str): Directory containing raw demo data files
            formatted_dir (str): Directory where formatted files will be placed

        Returns:
            str: Path to the formatted directory

        Raises:
            OSError: If file operations fail
        """
        for root, _, files in os.walk(input_dir):
            for file in files:
                if "supplier-os-hub" in file:
                    # Extract the part between 'supplier-os-hub' and '.json'
                    start = file.find("supplier-os-hub") + len("supplier-os-hub")
                    end = file.rfind(".json")
                    replacement = file[start:end].strip("-")

                    # Create the new filename
                    new_file = file.replace(replacement, "supplier-os-hub")
                    new_file = new_file.replace("supplier-os-hub", replacement, 1)

                    # Define the old and new paths
                    old_path = os.path.join(root, file)
                    new_path = os.path.join(root, new_file)

                    # Rename the file in place
                    os.rename(old_path, new_path)
                    print(f"Renamed: {old_path} -> {new_path}")

        # Rename the input directory to the formatted directory
        try:
            os.rename(input_dir, formatted_dir)
            print(f"Renamed directory: {input_dir} -> {formatted_dir}")
        except Exception as e:
            print(f"❌ Failed to rename directory {input_dir} to {formatted_dir}: {e}")

        return formatted_dir

    def format_prod_data(self, input_dir: str, formatted_dir: str) -> str:
        """
        Format production data by converting malformed JSON to valid JSON.

        The production data files are not in valid JSON format. This method:
        1. Replaces '=' with ':'
        2. Adds quotes around keys
        3. Wraps content in curly braces if needed
        4. Validates and pretty-prints the JSON

        Args:
            input_dir (str): Directory containing raw production data files
            formatted_dir (str): Directory where formatted files will be placed

        Returns:
            str: Path to the formatted directory

        Raises:
            json.JSONDecodeError: If JSON parsing fails after formatting attempts
            OSError: If file operations fail
        """
        if not os.path.exists(formatted_dir):
            os.makedirs(formatted_dir)

        for filename in os.listdir(input_dir):
            if filename.endswith(".json"):
                input_file_path = os.path.join(input_dir, filename)
                output_file_path = os.path.join(formatted_dir, filename)

                try:
                    with open(input_file_path, "r", encoding="utf-8") as infile:
                        text = infile.read()

                    # Step 1: Replace = with :
                    text = text.replace("=", ":")

                    # Step 2: Quote all keys using regex
                    key_pattern = re.compile(r"([\w\s\-\d]+)\s*:")

                    def quote_key(match):
                        key = match.group(1).strip()
                        return f'"{key}":'

                    text = key_pattern.sub(quote_key, text)

                    # Step 3: Clean up trailing commas
                    text = text.strip()
                    if text.endswith(","):
                        text = text[:-1]

                    # Step 4: Wrap in curly braces if needed
                    if not (text.startswith("{") and text.endswith("}")):
                        text = "{" + text + "}"

                    # Step 5: Validate and pretty print JSON
                    try:
                        parsed = json.loads(text)
                        formatted_text = json.dumps(parsed, indent=4)
                    except json.JSONDecodeError as e:
                        print(f"❌ Error parsing JSON in file {filename}: {e}")
                        formatted_text = text  # Use best-effort raw text if invalid

                    with open(output_file_path, "w", encoding="utf-8") as outfile:
                        outfile.write(formatted_text)

                except Exception as e:
                    print(f"❌ Error processing file {filename}: {e}")

        # Clean up the original input directory
        try:
            shutil.rmtree(input_dir)
            print(f"Removed input directory: {input_dir}")
        except Exception as e:
            print(f"Warning: Could not remove input directory {input_dir}: {e}")

        return formatted_dir
