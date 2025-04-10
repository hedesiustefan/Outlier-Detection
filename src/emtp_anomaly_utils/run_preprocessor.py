#!/usr/bin/env python3

from preprocessor import group_data_by_application

if __name__ == "__main__":
    input_dir = "data/customer_usage_data"
    output_dir = "data/grouped_customer_usage_data_by_application"

    group_data_by_application(input_dir=input_dir, output_dir=output_dir)
