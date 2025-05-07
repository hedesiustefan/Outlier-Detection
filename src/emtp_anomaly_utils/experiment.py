import os
import shutil
import yaml
import pandas as pd
from emtp_anomaly_utils.constants import ACTIONS_LIST, METRICS_LIST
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
    dir_name = f"{data_type}_data/{method}_{'_'.join([f'{k}{v}' for k, v in hyperparameters.items()])}"
    return dir_name

def run_experiment_elbow(experiment_params, data_dir, output_base_dir):
    """
    Runs the experiment based on the provided parameters, a new version made for running 
    the centroid method with the elbow method implemented.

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
    output_dir_name = directory_name_from_config(experiment_params)
    print(f"Method: {method}")
    print(f"Hyperparameters: {hyperparameters}")
    print(f"Running experiment, output dir: {output_dir_name}")

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    full_data_dir = os.path.join(base_dir, data_dir)
    full_output_dir = os.path.join(base_dir, output_base_dir, output_dir_name)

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
        os.makedirs(full_output_dir, exist_ok=True)
        application_outlier_summary = []

        # Step 1: Aggregate all values
        data_by_app_action_metric = {}

        for app in APPLICATIONS_LIST:
            app_file_path = os.path.join(full_data_dir, f"{app}.csv")
            print(app_file_path)
            if not os.path.isfile(app_file_path):
                print(f"⚠️ Warning: {app_file_path} not found. Skipping.")
                continue

            stats = pd.read_csv(app_file_path)

            for action in ACTIONS_LIST:
                filtered_df = stats[stats["Action"].str.strip() == action]
                if filtered_df.empty:
                    continue

                for metric in METRICS_LIST:
                    if metric not in filtered_df.columns:
                        continue

                    customer_metric_df = filtered_df[["CustomerName", metric]].dropna()
                    customer_metric_dict = customer_metric_df.set_index("CustomerName")[metric].to_dict()

                    if not customer_metric_dict:
                        continue

                    key = (app, action, metric)
                    data_by_app_action_metric[key] = customer_metric_dict

        # Step 2: Run detection using elbow method
        for (app, action, metric), customer_metric_dict in data_by_app_action_metric.items():
            values = list(customer_metric_dict.values())

            if method == "kmeans_auto":
                optimal_k = find_optimal_k_elbow(values, max_k=hyperparameters.get("max_k", 10))
                detection_function = detect_outliers_centroid_distance
                detected_outliers = detection_function(customer_metric_dict, n_clusters=optimal_k)
            else:
                detection_function = OUTLIER_DETECTION_METHODS.get(method)
                if detection_function is None:
                    raise ValueError(f"Unsupported method: {method}")
                detected_outliers = detection_function(customer_metric_dict, **hyperparameters)

            # Save output per application
            if detected_outliers:
                outlier_customers = list(detected_outliers.keys())
                customer_outliers_df = pd.DataFrame([{
                    "Metric": metric,
                    "Action": action,
                    "Customers": outlier_customers,
                }])

                # Grouped by metric/action
                grouped_by_metric_action_dir = os.path.join(full_output_dir, "grouped_by_metric_action")
                os.makedirs(grouped_by_metric_action_dir, exist_ok=True)
                grouped_by_metric_action_file = os.path.join(
                    grouped_by_metric_action_dir, f"{app}_outliers.jsonl"
                )
                mode = 'a' if os.path.exists(grouped_by_metric_action_file) else 'w'
                customer_outliers_df.to_json(grouped_by_metric_action_file, orient="records", lines=True, mode=mode)

                # Grouped by customer
                exploded_df = customer_outliers_df.explode("Customers").rename(columns={"Customers": "CustomerName"})
                grouped_df = (
                    exploded_df.groupby("CustomerName")
                    .apply(lambda x: list(zip(x["Metric"], x["Action"])))
                    .reset_index(name="Metric_Action")
                )

                grouped_by_customer_dir = os.path.join(full_output_dir, "grouped_by_customer")
                os.makedirs(grouped_by_customer_dir, exist_ok=True)
                grouped_by_customer_path = os.path.join(
                    grouped_by_customer_dir, f"{app}_grouped_by_outlier.jsonl"
                )
                mode = 'a' if os.path.exists(grouped_by_customer_path) else 'w'
                grouped_df.to_json(grouped_by_customer_path, orient="records", lines=True, mode=mode)

                # Update app-level summary
                application_outlier_summary.append({
                    "Application": app,
                    "TotalOutliers": len(outlier_customers)
                })

        # Write summary
        if application_outlier_summary:
            summary_file = os.path.join(full_output_dir, "summary.jsonl")
            summary_df = pd.DataFrame(application_outlier_summary)
            summary_df.to_json(summary_file, orient="records", lines=True)

        # Save config
        with open(os.path.join(full_output_dir, "params.yaml"), "w") as f:
            yaml.dump(experiment_params, f)

        return full_output_dir

    except Exception as e:
        if os.path.exists(full_output_dir):
            shutil.rmtree(full_output_dir)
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

    try:
        os.makedirs(output_dir, exist_ok=True)

        customer_outliers = []
        application_outlier_summary = []

        # Iterate through all CSV files in the {data_type}_data_stats directory
        stats_dir = f"../data/{data_type}_data_stats"
        for file_name in os.listdir(stats_dir):
            if file_name.endswith(".csv"):
                app = os.path.splitext(file_name)[
                    0
                ]  # Extract the application name from the file name
                stats = pd.read_csv(os.path.join(stats_dir, file_name))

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
                            detected_outliers.items(),
                            columns=["CustomerName", "Outlier"],
                        )

                        customer_outliers.append(
                            {
                                "Metric": metric,
                                "Action": action,
                                "Customers": detected_outliers_df[
                                    "CustomerName"
                                ].tolist(),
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

                grouped_by_customer_dir = os.path.join(
                    output_dir, "grouped_by_customer"
                )
                os.makedirs(grouped_by_customer_dir, exist_ok=True)
                grouped_by_customer_path = os.path.join(
                    grouped_by_customer_dir, f"{app}_grouped_by_outlier.jsonl"
                )
                grouped_df.to_json(
                    grouped_by_customer_path, orient="records", lines=True
                )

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
