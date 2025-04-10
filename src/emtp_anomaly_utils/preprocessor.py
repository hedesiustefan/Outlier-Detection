import os
import pandas as pd
from concurrent.futures import ThreadPoolExecutor


def group_data_by_application(
    input_dir="../data/customer_usage_data",
    output_dir="../data/grouped_customer_usage_data_by_application",
):
    """
    Groups the customer usage data by application and saves the grouped data in separate files.
    The data is saved in a flattened format where each row consists of:
    - CustomerID
    - TimeRange
    - Action
    - CallCount
    - ExecutionTime
    - ObjectCount
    - ObjectSize

    The flattening is done to make it easier to analyze the data using pandas.
    """
    if not os.path.exists(input_dir):
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    if os.path.exists(output_dir):
        print(f"Output directory already exists: {output_dir}")
        return output_dir

    os.makedirs(output_dir)

    # List of applications to group data by
    application_dict = {
        "supplier-os-client": [],
        "supplier-os-hub": [],
        "landing-page": [],
        "double-materiality-assessment": [],
        "corporate-sustainability-reporting-directive": [],
        "carbon-border-adjustment-mechanism": [],
        "corporate-carbon-footprint": [],
        "cross-application": [],
        "eu-deforestation-regulation": [],
        "eu-taxonomy": [],
        "field-service-os": [],
        "tbd": [],
        "tracebility": [],
    }

    def process_file(file_info):
        dirpath, filename = file_info
        for application in application_dict.keys():
            if application in filename:
                file_path = os.path.join(dirpath, filename)
                data = pd.read_json(file_path, convert_axes=False)
                customer_name = (
                    filename.split("CustomerId")[1]
                    .split(application)[0]
                    .rsplit("-", 1)[0]
                )
                flattened_data = flatten_usage_data(data, customer_name)
                return application, flattened_data
        return None, None

    file_list = [
        (dirpath, filename)
        for dirpath, _, filenames in os.walk(input_dir)
        for filename in filenames
    ]
    with ThreadPoolExecutor() as executor:
        results = executor.map(process_file, file_list)

    for application, flattened_data in results:
        if application and flattened_data:
            application_dict[application].extend(flattened_data)

    for application, rows in application_dict.items():
        if rows:
            df = pd.DataFrame(rows)
            output_file = os.path.join(output_dir, f"{application}.csv")
            df.to_csv(output_file, index=False)

    return output_dir


def flatten_usage_data(usage_data, customer_name):
    """
    Flattens the usage data into a table where each row consists of:
    - CustomerID
    - TimeRange
    - Action
    - CallCount
    - ExecutionTime
    - ObjectCount
    - ObjectSize
    """
    rows = [
        {
            "CustomerID": customer_id,
            "CustomerName": customer_name,
            "TimeRange": time_range,
            "Action": action,
            **metrics,
        }
        for customer_id, stats in usage_data.items()
        for usage_stat in stats["Usage_Stats"]
        for time_range, actions in usage_stat.items()
        for action, metrics in actions.items()
    ]
    return rows
