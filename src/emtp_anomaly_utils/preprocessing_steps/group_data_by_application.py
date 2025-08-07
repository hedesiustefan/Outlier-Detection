import os
import pandas as pd
import numpy as np
import json
from typing import Literal, Dict, List, Any
import re

from emtp_anomaly_utils.preprocessing_steps.preprocessing_step import PreprocessingStep


class GroupDataByApplication(PreprocessingStep):
    """
    Groups customer usage data by application and saves the grouped data as CSV files.

    The output CSV files contain the following columns:
    - CustomerName: Name of the customer
    - Date: Date in DD-MM-YYYY format
    - Action: The action performed
    - CallCount: Number of calls made
    - ExecutionTime: Time taken for execution
    - ObjectCount: Number of objects processed
    - ObjectSize: Size of objects processed
    """

    def __init__(self):
        pass

    def step(
        self,
        input_dir: str,
        data_type: Literal["demo", "prod"],
        output_base_dir: str = "data",
        application_dict: Dict[str, Any] = None,
    ) -> str:
        """
        Groups the customer usage data by application and saves the grouped data.

        Args:
            input_dir (str): Directory containing the input JSON files
            data_type (str): Type of data ("demo" or "prod")
            output_base_dir (str): Base directory for output files
            application_dict (Dict[str, Any]): Dictionary mapping applications to their configurations

        Returns:
            str: Directory path where the grouped data is saved

        Raises:
            FileNotFoundError: If the input directory doesn't exist
            ValueError: If application_dict is None
        """
        if not os.path.exists(input_dir):
            raise FileNotFoundError(f"Input directory not found: {input_dir}")

        if application_dict is None:
            raise ValueError("application_dict cannot be None")

        output_dir = f"{output_base_dir}/{data_type}_data_grouped_by_app"

        if os.path.exists(output_dir):
            print(f"Data already grouped by application at {output_dir}")
            return output_dir

        os.makedirs(output_dir, exist_ok=True)

        # Initialize data structures for each application
        app_rows = {app: [] for app in application_dict.keys()}
        custid_to_name = {app: {} for app in application_dict.keys()}

        # Process each file in the input directory
        for filename in os.listdir(input_dir):
            if not filename.endswith(".json"):
                continue

            file_path = os.path.join(input_dir, filename)

            # Find which application this file belongs to
            for app in application_dict.keys():
                if app in filename:
                    customer_name = self._extract_customer_name(filename, app)

                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            usage_data = json.load(f)
                    except (json.JSONDecodeError, IOError) as e:
                        print(f"Warning: Could not read file {filename}: {e}")
                        continue

                    # Flatten the usage data
                    flat_rows = self._flatten_usage_data(usage_data, customer_name)

                    # Process each flattened row
                    for row in flat_rows:
                        custid_to_name[app][row["CustomerID"]] = customer_name
                        app_rows[app].append(
                            {
                                "CustomerName": row["CustomerName"],
                                "Date": self._ms_range_to_date(row["TimeRange"]),
                                "Action": row["Action"],
                                "CallCount": row.get("CallCount", 0.0),
                                "ExecutionTime": row.get("ExecutionTime", 0.0),
                                "ObjectCount": row.get("ObjectCount", 0.0),
                                "ObjectSize": row.get("ObjectSize", 0.0),
                            }
                        )
                    break  # Found the app for this file, no need to check others

        # Save results for each application
        for app, rows in app_rows.items():
            if not rows:
                print(f"Warning: No data found for application '{app}'")
                continue

            # Create DataFrame and clean data
            df = pd.DataFrame(rows)
            df.replace("", np.nan, inplace=True)

            # Convert numeric columns to proper types
            numeric_columns = [
                "CallCount",
                "ExecutionTime",
                "ObjectCount",
                "ObjectSize",
            ]
            for col in numeric_columns:
                df[col] = (
                    pd.to_numeric(df[col], errors="coerce")
                    .fillna(0.0)
                    .astype("float64")
                )

            # Save main data CSV
            output_file = os.path.join(output_dir, f"{app}.csv")
            df.to_csv(output_file, index=False)
            print(f"Saved {len(df)} rows for {app} to {output_file}")

            # Save customer ID to name mapping
            mapping = custid_to_name[app]
            if mapping:
                map_df = pd.DataFrame(
                    [{"CustomerID": k, "CustomerName": v} for k, v in mapping.items()]
                ).sort_values("CustomerID")

                mapping_file = os.path.join(output_dir, f"{app}-custid-to-name.csv")
                map_df.to_csv(mapping_file, index=False)

        print(f"Output directory of group_data_by_application: {output_dir}")
        return output_dir

    def _extract_customer_name(self, filename: str, app: str) -> str:
        """
        Extract customer name from filename.

        Args:
            filename (str): The JSON filename
            app (str): The application name to match against

        Returns:
            str: The extracted customer name or empty string if not found
        """
        # Try to match the pattern CustomerId[name]-[app]
        pattern = r"CustomerId([^-]+(?:-[^-]+)*)-" + re.escape(app)
        match = re.search(pattern, filename)
        if match:
            return match.group(1)

        # Fallback: try to extract everything after CustomerId until .json
        match = re.search(r"CustomerId(.*?)\.json", filename)
        if match:
            return match.group(1)

        return ""

    def _flatten_usage_data(
        self, usage_data: Dict[str, Any], customer_name: str
    ) -> List[Dict[str, Any]]:
        """
        Flatten the usage data into a list of rows.

        Each row contains:
        - CustomerID: The customer identifier
        - CustomerName: The customer name
        - TimeRange: The time range for the usage data
        - Action: The action performed
        - CallCount, ExecutionTime, ObjectCount, ObjectSize: Usage metrics

        Args:
            usage_data (Dict[str, Any]): The raw usage data from JSON
            customer_name (str): The name of the customer

        Returns:
            List[Dict[str, Any]]: List of flattened data rows
        """
        rows = []

        try:
            for customer_id, stats in usage_data.items():
                if not isinstance(stats, dict) or "Usage_Stats" not in stats:
                    continue

                for usage_stat in stats["Usage_Stats"]:
                    if not isinstance(usage_stat, dict):
                        continue

                    for time_range, actions in usage_stat.items():
                        if not isinstance(actions, dict):
                            continue

                        for action, metrics in actions.items():
                            if not isinstance(metrics, dict):
                                metrics = {}

                            row = {
                                "CustomerID": customer_id,
                                "CustomerName": customer_name,
                                "TimeRange": time_range,
                                "Action": action,
                                **metrics,
                            }
                            rows.append(row)
        except Exception as e:
            print(
                f"Warning: Error flattening usage data for customer '{customer_name}': {e}"
            )

        return rows
