import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import lru_cache
from typing import Any, Dict, List, Literal, Tuple

import numpy as np
import pandas as pd
import polars as pl

from emtp_anomaly_utils.preprocessing_steps.preprocessing_step import \
    PreprocessingStep


class GroupDataByApplication(PreprocessingStep):
    """
    Groups customer usage data by application and saves the grouped data as CSV files.

    The output CSV files contain the following columns:
    - CustomerName: Name of the customer
    - Date: Date in YYYY-MM-DD format
    - Action: The action performed
    - CallCount: Number of calls made
    - ExecutionTime: Time taken for execution
    - ObjectCount: Number of objects processed
    - ObjectSize: Size of objects processed
    """

    def __init__(self, max_workers: int = 4):
        """
        Initialize with optional thread pool size for parallel processing.

        Args:
            max_workers: Number of threads to use for parallel file processing
        """
        super().__init__()
        self.max_workers = max_workers
        self._app_patterns = {}  # Cache for compiled regex patterns

    @lru_cache(maxsize=1000)
    def _get_app_from_filename(self, filename: str, apps_tuple: tuple) -> str:
        """
        Efficiently find which application a filename belongs to using cached patterns.

        Args:
            filename: The JSON filename
            apps_tuple: Tuple of application names (for hashability in lru_cache)

        Returns:
            str: The matching application name or empty string if not found
        """
        # Convert back to list for processing
        apps = list(apps_tuple)

        for app in apps:
            if app in filename:
                return app
        return ""

    @lru_cache(maxsize=1000)
    def _extract_customer_name_cached(
        self, filename: str, app: str, data_type: str
    ) -> str:
        """
        Cached version of customer name extraction.

        Args:
            filename: The JSON filename
            app: The application name
            data_type: The data type ("demo" or "prod")

        Returns:
            str: The extracted customer name
        """
        return self._extract_customer_name(filename, app, data_type)

    def _process_single_file(
        self, file_info: Tuple[str, str, tuple, str]
    ) -> Tuple[str, List[Dict[str, Any]], str]:
        """
        Process a single JSON file and return the structured data.

        Args:
            file_info: Tuple of (file_path, filename, apps_tuple, data_type)

        Returns:
            Tuple of (app_name, processed_rows, customer_name)
        """
        file_path, filename, apps_tuple, data_type = file_info

        # Fast application matching using cached function
        app = self._get_app_from_filename(filename, apps_tuple)
        if not app:
            return "", [], ""

        # Extract customer name using cached function
        customer_name = self._extract_customer_name_cached(filename, app, data_type)

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                usage_data = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logging.warning(f"Could not read file {filename}: {e}")
            return app, [], customer_name

        # Flatten the usage data efficiently
        rows = self._flatten_usage_data_optimized(usage_data, customer_name)
        return app, rows, customer_name

    def _flatten_usage_data_optimized(
        self, usage_data: Dict[str, Any], customer_name: str
    ) -> List[Dict[str, Any]]:
        """
        Optimized version of flatten_usage_data with reduced overhead.

        Args:
            usage_data: The raw usage data from JSON
            customer_name: The name of the customer

        Returns:
            List[Dict[str, Any]]: List of flattened data rows
        """
        rows = []

        try:
            for customer_id, stats in usage_data.items():
                if not isinstance(stats, dict) or "Usage_Stats" not in stats:
                    continue

                usage_stats = stats["Usage_Stats"]
                if not isinstance(usage_stats, list):
                    continue

                for usage_stat in usage_stats:
                    if not isinstance(usage_stat, dict):
                        continue

                    for time_range, actions in usage_stat.items():
                        if not isinstance(actions, dict):
                            continue

                        for action, metrics in actions.items():
                            if not isinstance(metrics, dict):
                                metrics = {}

                            # Pre-build the row to avoid repeated dict operations
                            row = {
                                "CustomerID": customer_id,
                                "CustomerName": customer_name,
                                "TimeRange": time_range,
                                "Action": action,
                                "CallCount": metrics.get("CallCount", 0.0),
                                "ExecutionTime": metrics.get("ExecutionTime", 0.0),
                                "ObjectCount": metrics.get("ObjectCount", 0.0),
                                "ObjectSize": metrics.get("ObjectSize", 0.0),
                            }
                            rows.append(row)
        except Exception as e:
            logging.warning(
                f"Error flattening usage data for customer '{customer_name}': {e}"
            )

        return rows

    def step(
        self,
        input_dir: str,
        data_type: Literal["demo", "prod"],
        output_base_dir: str = "data",
        application_dict: Dict[str, Any] = None,
    ) -> str:
        """
        Groups the customer usage data by application and saves the grouped data.
        Optimized version with parallel processing and caching.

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

        # Get list of JSON files for parallel processing
        json_files = [f for f in os.listdir(input_dir) if f.endswith(".json")]
        print(
            f"Processing {len(json_files)} JSON files using {self.max_workers} threads..."
        )

        # Pre-filter files by application to avoid processing irrelevant files
        app_to_files = {app: [] for app in application_dict.keys()}
        unmatched_files = []

        for filename in json_files:
            matched = False
            for app in application_dict.keys():
                if app in filename:
                    app_to_files[app].append(filename)
                    matched = True
                    break
            if not matched:
                unmatched_files.append(filename)

        if unmatched_files:
            print(f"Warning: {len(unmatched_files)} files don't match any application")

        # Prepare file info for parallel processing only for matched files
        apps_tuple = tuple(application_dict.keys())  # Convert to tuple for caching
        matched_files = [f for files in app_to_files.values() for f in files]
        file_infos = [
            (os.path.join(input_dir, filename), filename, apps_tuple, data_type)
            for filename in matched_files
        ]

        # Initialize data structures for each application
        app_rows = {app: [] for app in application_dict.keys()}
        custid_to_name = {app: {} for app in application_dict.keys()}

        # Process files in parallel with better error handling
        processed_count = 0
        failed_count = 0

        print(f"Processing {len(file_infos)} matched files...")

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all files for processing
            future_to_file = {
                executor.submit(self._process_single_file, file_info): file_info[1]
                for file_info in file_infos
            }

            # Collect results as they complete
            for future in as_completed(future_to_file):
                filename = future_to_file[future]
                try:
                    app, rows, customer_name = future.result()

                    if (
                        app and rows
                    ):  # Only process if we found a matching app and have data
                        # Process each flattened row
                        for row in rows:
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

                    processed_count += 1
                    if (
                        processed_count % 200 == 0
                    ):  # Less frequent updates for better performance
                        print(f"Processed {processed_count}/{len(file_infos)} files...")

                except Exception as e:
                    failed_count += 1
                    logging.warning(f"Error processing file {filename}: {e}")

        print(f"Completed processing {processed_count} files ({failed_count} failed).")

        # Save results for each application (optimized DataFrame creation)
        for app, rows in app_rows.items():
            if not rows:
                print(f"Warning: No data found for application '{app}'")
                continue

            # Create DataFrame using polars for better performance
            df = pl.DataFrame(rows)

            # Optimize data types and cleaning in one pass using polars
            df = df.with_columns(
                [
                    pl.col("CustomerName").fill_null(""),
                    pl.col("Date").fill_null(""),
                    pl.col("Action").fill_null(""),
                    # Convert numeric columns to proper types more efficiently
                    pl.col("CallCount").cast(pl.Float64, strict=False).fill_null(0.0),
                    pl.col("ExecutionTime")
                    .cast(pl.Float64, strict=False)
                    .fill_null(0.0),
                    pl.col("ObjectCount").cast(pl.Float64, strict=False).fill_null(0.0),
                    pl.col("ObjectSize").cast(pl.Float64, strict=False).fill_null(0.0),
                ]
            )

            # Convert to pandas for final output
            df_pandas = df.to_pandas()

            # Save main data CSV
            output_file = os.path.join(output_dir, f"{app}.csv")
            df_pandas.to_csv(output_file, index=False)
            print(f"Saved {len(df)} rows for {app} to {output_file}")

            # Save customer ID to name mapping
            mapping = custid_to_name[app]
            if mapping:
                # Use polars for mapping DataFrame creation as well
                map_df = pl.DataFrame(
                    [{"CustomerID": k, "CustomerName": v} for k, v in mapping.items()]
                ).sort("CustomerID")

                mapping_file = os.path.join(output_dir, f"{app}-custid-to-name.csv")
                map_df.to_pandas().to_csv(mapping_file, index=False)

        print(f"Output directory of group_data_by_application: {output_dir}")
        return output_dir

    def _extract_customer_name(self, filename: str, app: str, data_type: str) -> str:
        """
        Extract customer name from filename.

        Args:
            filename (str): The JSON filename
            app (str): The application name to match against
            data_type (str): The data type ("demo" or "prod")

        Returns:
            str: The extracted customer name or empty string if not found
        """
        try:
            if data_type == "demo":
                # For demo files, split on CustomerId first
                after_customerid = filename.split("CustomerId")[1]
                # Find the last occurrence of the app name and split there
                last_app_index = after_customerid.rfind(app)
                if last_app_index != -1:
                    # Get everything before the last occurrence of the app name
                    before_last_app = after_customerid[:last_app_index]
                    # Remove trailing dash if present
                    return before_last_app.rstrip("-")
                else:
                    return ""
            else:
                return filename.split("CustomerId:")[1].split("~")[0].strip()
        except (IndexError, AttributeError):
            return ""

    def _flatten_usage_data(
        self, usage_data: Dict[str, Any], customer_name: str
    ) -> List[Dict[str, Any]]:
        """
        Legacy method - redirects to optimized version for backward compatibility.
        """
        return self._flatten_usage_data_optimized(usage_data, customer_name)
