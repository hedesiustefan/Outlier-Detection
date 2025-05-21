#!/usr/bin/env python3

import argparse
from preprocessor import run_preprocessing_steps

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the data preprocessor.")
    parser.add_argument(
        "--data_type",
        type=str,
        required=True,
        choices=["demo", "prod"],
        help="Specify the type of data to process: 'demo' or 'prod'.",
    )
    args = parser.parse_args()

    if args.data_type == "demo":
        input_dir = "data/Data"
        output_dir = "data/demo_data_grouped_by_app"
    elif args.data_type == "prod":
        input_dir = "data/prod.osapiens.cloud"
        output_dir = "data/prod_data_grouped_by_app"
    else:
        raise ValueError("Invalid data type specified. Use 'demo' or 'prod'.")

    # Call the run_preprocessing_steps function
    results = run_preprocessing_steps(
        input_dir=input_dir, output_dir=output_dir, data_type=args.data_type
    )

    # Print the results of the preprocessing steps
    for step, result in results.items():
        print(f"Step: {step}, Status: {result['status']}")
        if result["status"] == "failed":
            print(f"Error: {result['error']}")
