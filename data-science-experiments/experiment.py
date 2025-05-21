import os
import shutil
import yaml
import pandas as pd
from emtp_anomaly_utils.constants import ACTIONS_LIST, METRICS_LIST
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import numpy as np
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
    method_name = config["method"][0]
    hyperparameters = config["hyperparameters"]
    data_type = config["data"]
    dir_name = f"{data_type}_data/{method_name}_{'_'.join([f'{k}{v}' for k, v in hyperparameters.items()])}"
    return dir_name


def run_experiment_elbow(experiment_params):
    """
    Runs the elbow-based k-means outlier detection experiment.

    Args:
        experiment_params (dict): Dictionary containing method, hyperparameters, and data type.

    Raises:
        Exception: If an error occurs during the experiment, cleans up created files and raises the exception.
    """
    method = experiment_params["method"]
    hyperparameters = experiment_params["hyperparameters"]
    data_type = experiment_params["data"]

    output_base_dir = "../experiment_results"
    dir_name = directory_name_from_config(experiment_params)
    output_dir = os.path.join(output_base_dir, dir_name)

    def find_optimal_k_elbow(values, max_k=10):
        values_array = np.array(values).reshape(-1, 1)
        unique_vals = np.unique(values_array)
        if len(unique_vals) < 2:
            return 1
        scores = []
        for k in range(2, min(max_k, len(values)) + 1):
            try:
                kmeans = KMeans(n_clusters=k, random_state=42)
                labels = kmeans.fit_predict(values_array)
                score = silhouette_score(values_array, labels)
                scores.append((k, score))
            except:
                continue
        if scores:
            return max(scores, key=lambda x: x[1])[0]
        return 1

    try:
        os.makedirs(output_dir, exist_ok=True)
        application_outlier_summary = []

        stats_dir = f"../data/{data_type}_data_stats"
        for file_name in os.listdir(stats_dir):
            if not file_name.endswith(".csv"):
                continue

            app = os.path.splitext(file_name)[0]
            stats = pd.read_csv(os.path.join(stats_dir, file_name))

            # Aggregate values per (action, metric)
            data_by_action_metric = {}

            for metric in METRICS_LIST:
                for action in ACTIONS_LIST:
                    filtered_df = stats[
                        (stats["Metric"] == metric) & (stats["Action"] == action)
                    ]
                    customer_mean_df = filtered_df[["CustomerName", "mean"]].dropna()
                    customer_mean_dict = customer_mean_df.set_index("CustomerName")[
                        "mean"
                    ].to_dict()

                    if not customer_mean_dict:
                        continue

                    key = (action, metric)
                    data_by_action_metric[key] = customer_mean_dict

            # Outlier detection
            customer_outliers = []
            for (action, metric), customer_mean_dict in data_by_action_metric.items():
                values = list(customer_mean_dict.values())

                optimal_k = find_optimal_k_elbow(
                    values, max_k=hyperparameters.get("max_k", 10)
                )
                detection_function = detect_outliers_centroid_distance
                detected_outliers = detection_function(
                    customer_mean_dict, n_clusters=optimal_k
                )

                if detected_outliers:
                    outlier_customers = list(detected_outliers.keys())
                    customer_outliers.append(
                        {
                            "Metric": metric,
                            "Action": action,
                            "Customers": outlier_customers,
                        }
                    )

            if not customer_outliers:
                continue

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

        # Save config and summary
        with open(os.path.join(output_dir, "params.yaml"), "w") as f:
            yaml.dump(experiment_params, f)

        summary_file = os.path.join(output_dir, "summary.jsonl")
        summary_df = pd.DataFrame(application_outlier_summary)
        summary_df.to_json(summary_file, orient="records", lines=True)

        return output_dir

    except Exception as e:
        if os.path.exists(output_dir):
            shutil.rmtree(output_dir)
        raise e


def run_experiment(experiment_params):
    """
    Runs the experiment based on the provided parameters.

    Args:
        experiment_params (dict): Dictionary containing method, hyperparameters, and data type.

    Raises:
        Exception: If an error occurs during the experiment, cleans up created files and raises the exception.
    """
    method = experiment_params["method"]
    hyperparameters = experiment_params["hyperparameters"]
    data_type = experiment_params["data"]

    output_base_dir = "../experiment_results"
    dir_name = directory_name_from_config(experiment_params)
    output_dir = os.path.join(output_base_dir, dir_name)

    all_metric_action_records = []
    all_customer_records = []
    application_outlier_summary = []

    try:
        os.makedirs(output_dir, exist_ok=True)
        stats_dir = f"../data/{data_type}_data_stats"
        for file_name in os.listdir(stats_dir):
            if file_name.endswith(".csv"):
                app = os.path.splitext(file_name)[0]
                stats = pd.read_csv(os.path.join(stats_dir, file_name))
                metric_action_records, customer_records, total_outliers = (
                    find_outliers_feature_separate(stats, method, hyperparameters, app)
                )
                if total_outliers > 0:
                    application_outlier_summary.append(
                        {"Application": app, "TotalOutliers": total_outliers}
                    )
                    all_metric_action_records.extend(metric_action_records)
                    all_customer_records.extend(customer_records)

        # Save combined grouped by metric/action
        if all_metric_action_records:
            metric_action_path = os.path.join(
                output_dir, "outliers_by_metric_action.jsonl"
            )
            pd.DataFrame(all_metric_action_records).to_json(
                metric_action_path, orient="records", lines=True
            )

        # Save combined grouped by customer
        if all_customer_records:
            customer_path = os.path.join(output_dir, "outliers_by_customer.jsonl")
            pd.DataFrame(all_customer_records).to_json(
                customer_path, orient="records", lines=True
            )

        summary_and_params = {
            "experiment_params": experiment_params.copy(),
            "summary": application_outlier_summary,
        }
        summary_and_params["experiment_params"]["method"] = summary_and_params[
            "experiment_params"
        ]["method"][0]
        with open(os.path.join(output_dir, "experiment_summary.yaml"), "w") as f:
            yaml.dump(summary_and_params, f)

        return output_dir

    except Exception as e:
        if os.path.exists(output_dir):
            shutil.rmtree(output_dir)
        raise e


def find_outliers(stats, method, hyperparameters, output_dir, app, experiment_params):
    # For now, only feature_separate is implemented
    find_outliers_feature_separate(
        stats, method, hyperparameters, output_dir, app, experiment_params
    )


def find_outliers_feature_separate(stats, method, hyperparameters, app):
    metric_action_records = []
    customer_records = []
    for metric in METRICS_LIST:
        for action in ACTIONS_LIST:
            filtered_df = stats[
                (stats["Metric"] == metric) & (stats["Action"] == action)
            ]
            customer_mean_df = filtered_df[["CustomerName", "mean"]].copy()
            customer_mean_dict = customer_mean_df.set_index("CustomerName")[
                "mean"
            ].to_dict()

            detection_function = OUTLIER_DETECTION_METHODS.get(method[0])
            if not detection_function:
                raise ValueError(f"Unsupported method: {method[0]}")

            detected_outliers = detection_function(
                customer_mean_dict, **hyperparameters
            )
            detected_outlier_customers = [k for k, v in detected_outliers.items() if v]

            if detected_outlier_customers:
                metric_action_records.append(
                    {
                        "Application": app,
                        "Metric": metric,
                        "Action": action,
                        "Customers": detected_outlier_customers,
                    }
                )
                for cust in detected_outlier_customers:
                    customer_records.append(
                        {
                            "Application": app,
                            "CustomerName": cust,
                            "Metric": metric,
                            "Action": action,
                        }
                    )

    if not customer_records:
        return [], [], 0

    # Group by customer for output
    customer_grouped = pd.DataFrame(customer_records)
    grouped = (
        customer_grouped.groupby(["Application", "CustomerName"])
        .apply(lambda x: list(zip(x["Metric"], x["Action"])))
        .reset_index(name="Metric_Action")
    )
    customer_records_out = grouped.to_dict(orient="records")

    return (
        metric_action_records,
        customer_records_out,
        grouped["CustomerName"].nunique(),
    )


def find_outliers_feature_aggregate(stats, method, hyperparameters):
    # Implement the logic for feature_aggregate outlier detection
    pass
