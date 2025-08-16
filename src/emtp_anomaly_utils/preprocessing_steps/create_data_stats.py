import os
import pandas as pd
import polars as pl
from typing import Literal, Dict, Any

from emtp_anomaly_utils.preprocessing_steps.preprocessing_step import PreprocessingStep


class CreateDataStats(PreprocessingStep):
    """
    Creates statistical summaries of customer usage data.

    This preprocessing step calculates averages for customer usage data in two ways:
    1. By customer: Averages across all days for each customer-action pair
    2. By time: Averages across all customers for each date-action pair

    The output files exclude either the Date column (for customer averages) or
    the CustomerName column (for time-based averages).
    """

    def __init__(self) -> None:
        """Initialize the CreateDataStats preprocessing step."""
        super().__init__()

    def _clean_numeric_data(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Clean and convert numeric columns to proper types.

        Args:
            df (pl.DataFrame): Input DataFrame with potentially messy numeric data

        Returns:
            pl.DataFrame: DataFrame with cleaned numeric columns
        """
        numeric_columns = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]

        for col in numeric_columns:
            if col in df.columns:
                # Replace empty strings and None with 0, then convert to numeric
                df = df.with_columns(
                    pl.col(col)
                    .fill_null(0)
                    .map_elements(
                        lambda x: 0 if x == "" else x, return_dtype=pl.Float64
                    )
                    .cast(pl.Float64, strict=False)
                    .fill_null(0)
                    .alias(col)
                )

        return df

    def _calculate_customer_averages(self, df: pl.DataFrame) -> pd.DataFrame:
        """
        Calculate averages by customer across all days.

        Args:
            df (pl.DataFrame): Input DataFrame with Date, CustomerName, and Action columns

        Returns:
            pd.DataFrame: DataFrame with customer averages (excludes Date column)
        """
        # Group by CustomerName and Action, calculate mean of numeric columns
        numeric_columns = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
        available_numeric_cols = [col for col in numeric_columns if col in df.columns]

        customer_avg = df.group_by(["CustomerName", "Action"]).agg(
            [pl.col(col).mean() for col in available_numeric_cols]
        )

        # Reorder columns to match original format (minus Date)
        column_order = ["CustomerName", "Action"] + available_numeric_cols
        customer_avg = customer_avg.select(column_order)

        return customer_avg.to_pandas()

    def _calculate_daily_averages(self, df: pl.DataFrame) -> pd.DataFrame:
        """
        Calculate averages by day across all customers.

        Args:
            df (pl.DataFrame): Input DataFrame with Date, CustomerName, and Action columns

        Returns:
            pd.DataFrame: DataFrame with daily averages (excludes CustomerName column)
        """
        # Group by Date and Action, calculate mean of numeric columns
        numeric_columns = ["CallCount", "ExecutionTime", "ObjectCount", "ObjectSize"]
        available_numeric_cols = [col for col in numeric_columns if col in df.columns]

        daily_avg = df.group_by(["Date", "Action"]).agg(
            [pl.col(col).mean() for col in available_numeric_cols]
        )

        # Reorder columns to match original format (minus CustomerName)
        column_order = ["Date", "Action"] + available_numeric_cols
        daily_avg = daily_avg.select(column_order)

        return daily_avg.to_pandas()

    def step(
        self,
        input_dir: str,
        data_type: Literal["demo", "prod"],
        output_base_dir: str = "data",
        application_dict: Dict[str, Any] = None,
    ) -> str:
        """
        Calculate and save statistical summaries of customer usage data.

        Creates two types of averages:
        - by_customer: Averages by customer across all days (excludes Date column)
        - by_time: Averages by day across all customers (excludes CustomerName column)

        Args:
            input_dir (str): Directory containing CSV files to process
            data_type (Literal["demo", "prod"]): Type of data being processed
            output_base_dir (str): Base directory for output files
            application_dict (Dict[str, Any]): Dictionary mapping applications
                to their configurations (required but not used in this step)

        Returns:
            str: Directory path containing the statistical summary files

        Raises:
            ValueError: If application_dict is None
            FileNotFoundError: If input files cannot be found
        """
        # Validate required parameters
        if application_dict is None:
            raise ValueError("Application dict not provided")

        output_dir = f"{output_base_dir}/{data_type}_data_stats"

        # Create output directories
        output_dir_customer = os.path.join(output_dir, "by_customer")
        output_dir_time = os.path.join(output_dir, "by_time")
        os.makedirs(output_dir_customer, exist_ok=True)
        os.makedirs(output_dir_time, exist_ok=True)

        # Process each CSV file in the input directory
        for file in os.listdir(input_dir):
            file_path = os.path.join(input_dir, file)

            # Skip directories
            if os.path.isdir(file_path):
                continue

            # Skip customer ID mapping files
            if "custid-to-name" in file:
                continue

            # Skip non-CSV files
            if not file.endswith(".csv"):
                continue

            app = file.split(".csv")[0]

            try:
                # Read CSV using polars for better performance
                df = pl.read_csv(file_path)
            except Exception as e:
                print(f"❌ Error reading {file}: {e}")
                continue

            print(f"Processing app: {app}")
            print(f"Loaded {len(df)} rows with columns: {list(df.columns)}")

            # Clean numeric data
            df = self._clean_numeric_data(df)

            # Calculate and save customer averages (across all days)
            if "CustomerName" in df.columns:
                print("Calculating customer averages (across all days)...")
                customer_avg = self._calculate_customer_averages(df)

                customer_output = os.path.join(output_dir_customer, f"{app}.csv")
                customer_avg.to_csv(customer_output, index=False)
                print(
                    f"Saved customer averages to: {customer_output} ({len(customer_avg)} rows)"
                )

            # Calculate and save daily averages (across all customers)
            if "Date" in df.columns:
                print("Calculating daily averages (across all customers)...")
                daily_avg = self._calculate_daily_averages(df)

                daily_output = os.path.join(output_dir_time, f"{app}.csv")
                daily_avg.to_csv(daily_output, index=False)
                print(
                    f"Saved daily averages to: {daily_output} ({len(daily_avg)} rows)"
                )

        return output_dir
