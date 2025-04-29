import os
import shutil
import yaml
import pandas as pd
from emtp_anomaly_utils.constants import ACTIONS_LIST, METRICS_LIST, APPLICATIONS_LIST
from emtp_anomaly_utils.outlier_detection_methods import (
    detect_outliers_zscore,
    detect_outliers_iqr,
    detect_outliers_centroid_distance,
    detect_outliers_isolation_forest,
    detect_outliers_svm,
)

OUTLIER_DETECTION_METHODS = {
    "z-score": detect_outliers_zscore,
    "iqr": detect_outliers_iqr,
    "centroid": detect_outliers_centroid_distance,
    "isolation_forest": detect_outliers_isolation_forest,
    "svm": detect_outliers_svm,
}


def directory_name_from_config(config):
    method = config["method"]
    hyperparameters = config["hyperparameters"]
    data_type = config["data"]
    dir_name = f"{method}_{'_'.join([f'{k}{v}' for k, v in hyperparameters.items()])}_{data_type}"
    return dir_name


def run_experiment(
    experiment_params,
    data_dir="../data/stats",
    output_base_dir="../experiment_results",
):
    """
    Runs the experiment based on the provided parameters.

    Args:
        experiment_params (dict): Dictionary containing method, hyperparameters, and data type.
        applications_list (list): List of applications to process.
        metrics_list (list): List of metrics to process.
        actions_list (list): List of actions to process.
        data_dir (str): Path to the directory containing input data.
        output_base_dir (str): Path to the base directory for saving results.

    Raises:
        Exception: If an error occurs during the experiment, cleans up created files and raises the exception.
    """
    method = experiment_params["method"]
    hyperparameters = experiment_params["hyperparameters"]
    dir_name = directory_name_from_config(experiment_params)
    output_dir = os.path.join(output_base_dir, dir_name)

    try:
        os.makedirs(output_dir, exist_ok=True)

        customer_outliers = []
        application_outlier_summary = []

        # Iterate through applications and metrics
        for app in APPLICATIONS_LIST:
            stats = pd.read_csv(os.path.join(data_dir, f"{app}.csv"))
            for metric in METRICS_LIST:
                for action in ACTIONS_LIST:
                    filtered_df = stats[
                        (stats["Metric"] == metric) & (stats["Action"] == action)
                    ]
                    customer_mean_df = filtered_df[["CustomerName", "mean"]].copy()
                    customer_mean_dict = customer_mean_df.set_index("CustomerName")[
                        "mean"
                    ].to_dict()

                    # Select the appropriate outlier detection function
                    detection_function = OUTLIER_DETECTION_METHODS.get(method)
                    if not detection_function:
                        raise ValueError(f"Unsupported method: {method}")

                    # Call the selected function with the appropriate hyperparameters
                    detected_outliers = detection_function(
                        customer_mean_dict, **hyperparameters
                    )
                    detected_outliers_df = pd.DataFrame(
                        detected_outliers.items(), columns=["CustomerName", "Outlier"]
                    )

                    customer_outliers.append(
                        {
                            "Metric": metric,
                            "Action": action,
                            "Customers": detected_outliers_df["CustomerName"].tolist(),
                        }
                    )

            # Save grouped by metric and action
            grouped_by_metric_action_dir = os.path.join(
                output_dir, "grouped_by_metric_action"
            )
            os.makedirs(grouped_by_metric_action_dir, exist_ok=True)
            grouped_by_metric_action_file = os.path.join(
                grouped_by_metric_action_dir, f"{app}_outliers.jsonl"
            )
            customer_outliers_df = pd.DataFrame(customer_outliers)
            customer_outliers_df.to_json(
                grouped_by_metric_action_file, orient="records", lines=True
            )

            # Save grouped by customer
            exploded_df = customer_outliers_df.explode("Customers")
            exploded_df = exploded_df.rename(columns={"Customers": "CustomerName"})
            grouped_df = (
                exploded_df.groupby("CustomerName")
                .apply(lambda x: list(zip(x["Metric"], x["Action"])))
                .reset_index(name="Metric_Action")
            )

            grouped_by_customer_dir = os.path.join(output_dir, "grouped_by_customer")
            os.makedirs(grouped_by_customer_dir, exist_ok=True)
            grouped_by_customer_path = os.path.join(
                grouped_by_customer_dir, f"{app}_grouped_by_outlier.jsonl"
            )
            grouped_df.to_json(grouped_by_customer_path, orient="records", lines=True)

            # Summarize total outliers
            total_outliers = exploded_df["CustomerName"].nunique()
            application_outlier_summary.append(
                {"Application": app, "TotalOutliers": total_outliers}
            )

        with open(os.path.join(output_dir, "params.yaml"), "w") as f:
            yaml.dump(experiment_params, f)

        summary_file = os.path.join(output_dir, "summary.jsonl")
        summary_df = pd.DataFrame(application_outlier_summary)
        summary_df.to_json(summary_file, orient="records", lines=True)

        return output_dir

    except Exception as e:
        # Remove all created files and directories if an error occurs
        if os.path.exists(output_dir):
            shutil.rmtree(output_dir)
        raise e
