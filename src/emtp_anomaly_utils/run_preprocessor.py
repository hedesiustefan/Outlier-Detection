#!/usr/bin/env python3
"""
Data Preprocessing Pipeline Runner

This script provides a command-line interface to run the complete data preprocessing
pipeline for customer usage data. It supports both demo and production data types
and executes all necessary preprocessing steps in the correct order.

Usage:
    python run_preprocessor.py --data_type demo
    python run_preprocessor.py --data_type prod

The preprocessing pipeline includes:
1. FormatData: Formats raw data files to consistent structure
2. GroupDataByApplication: Groups data by application type
3. CreateDataStats: Generates statistical summaries (depends on GroupDataByApplication)
4. DataToDb: Converts CSV files to SQLite database (depends on GroupDataByApplication)
5. AddGroupColumnToDb: Adds grouping column for analysis (depends on DataToDb)
"""

import argparse
from typing import Literal

from emtp_anomaly_utils.preprocessing_steps.add_group_column_to_db import (
    AddGroupColumnToDb,
)
from emtp_anomaly_utils.preprocessing_steps.create_data_stats import CreateDataStats
from emtp_anomaly_utils.preprocessing_steps.data_to_db import DataToDb
from emtp_anomaly_utils.preprocessing_steps.format_data import FormatData
from emtp_anomaly_utils.preprocessing_steps.group_data_by_application import (
    GroupDataByApplication,
)
from emtp_anomaly_utils.preprocessor import PreprocessorPipeline
from emtp_anomaly_utils.preprocessing_steps.create_db_indexes import CreateDbIndexes


def run_preprocessing_steps(input_dir: str, data_type: Literal["prod", "demo"]) -> str:
    """
    Run the complete preprocessing pipeline for the specified data type.

    Args:
        input_dir (str): Directory containing the raw input data
        data_type (Literal["prod", "demo"]): Type of data to process

    Returns:
        str: Final output directory containing processed data

    Raises:
        ValueError: If an invalid data type is specified
    """
    if data_type not in ["demo", "prod"]:
        raise ValueError("Invalid data type specified. Use 'demo' or 'prod'.")

    # Create and configure the preprocessing pipeline
    pipeline = PreprocessorPipeline(data_type)

    # Add all preprocessing steps with proper dependencies
    pipeline.add_step(FormatData())  # No dependencies (uses initial input)
    pipeline.add_step(GroupDataByApplication(), depends_on="FormatData")

    # Both CreateDataStats and DataToDb depend on GroupDataByApplication
    pipeline.add_step(CreateDataStats(), depends_on="GroupDataByApplication")
    pipeline.add_step(DataToDb(), depends_on="GroupDataByApplication")

    # AddGroupColumnToDb depends on DataToDb
    pipeline.add_step(AddGroupColumnToDb(), depends_on="DataToDb")
    # CreateDbIndexes depends on AddGroupColumnToDb
    pipeline.add_step(CreateDbIndexes(), depends_on="AddGroupColumnToDb")

    # Execute the pipeline
    return pipeline.run(input_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run the data preprocessor pipeline for customer usage data."
    )
    parser.add_argument(
        "--data_type",
        type=str,
        required=True,
        choices=["demo", "prod"],
        help="Specify the type of data to process: 'demo' or 'prod'.",
    )
    args = parser.parse_args()

    # Define input directories based on data type
    if args.data_type == "demo":
        input_dir = "data/Data"
    elif args.data_type == "prod":
        input_dir = "data/prod.osapiens.cloud"
    else:
        raise ValueError("Invalid data type specified. Use 'demo' or 'prod'.")

    try:
        print(f"Starting preprocessing pipeline for {args.data_type} data...")
        print(f"Input directory: {input_dir}")

        final_dir = run_preprocessing_steps(
            input_dir=input_dir, data_type=args.data_type
        )

        print(f"✅ Preprocessing completed successfully!")
        print(f"Final output directory: {final_dir}")

    except Exception as e:
        print(f"❌ Preprocessing failed: {e}")
        raise
