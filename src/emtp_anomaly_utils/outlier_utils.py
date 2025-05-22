import pandas as pd
from emtp_anomaly_utils.constants import (
    ACTIONS_LIST,
    METRICS_LIST,
    SEPARATE_METHODS,
    AGGREGATE_METHODS,
)
from emtp_anomaly_utils.outlier_detection_methods import (
    detect_outliers_zscore,
    detect_outliers_iqr,
    detect_outliers_centroid_distance,
    detect_outliers_isolation_forest,
    detect_outliers_svm,
    detect_outliers_autoencoder,
    detect_outliers_intersection,
)

OUTLIER_DETECTION_METHODS = {
    "z-score": detect_outliers_zscore,
    "iqr": detect_outliers_iqr,
    "centroid": detect_outliers_centroid_distance,
    "isolation_forest": detect_outliers_isolation_forest,
    "svm": detect_outliers_svm,
    "autoencoder": detect_outliers_autoencoder,
    "intersection": detect_outliers_intersection,
}


def find_outliers(stats, method, hyperparameters, output_dir, app, experiment_params):
    if method in AGGREGATE_METHODS:
        return find_outliers_feature_aggregate(stats, method, hyperparameters)
    elif method in SEPARATE_METHODS:
        return find_outliers_feature_separate(stats, method, hyperparameters, app)
    else:
        raise ValueError(f"Unsupported method: {method}")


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

            detection_function = OUTLIER_DETECTION_METHODS.get(method)
            if not detection_function:
                raise ValueError(f"Unsupported method: {method}")

            if method == "intersection":
                # Pass selected_methods and params explicitly
                selected_methods = hyperparameters.get("selected_methods", [])
                params = hyperparameters.get("method_params", {})
                detected_outliers = detection_function(
                    customer_mean_dict, selected_methods, params
                )
            else:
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
    stats["Metric_Action"] = stats["Metric"] + "-" + stats["Action"]
    pivot_df = stats.pivot_table(
        index="CustomerName", columns="Metric_Action", values="mean", fill_value=0
    )
    # Convert to customer: list of values dict
    customer_feature_dict = {k: list(v) for k, v in pivot_df.iterrows()}
    detection_function = OUTLIER_DETECTION_METHODS.get(method)
    if not detection_function:
        raise ValueError(f"Unsupported method: {method}")
    detected_outliers = detection_function(customer_feature_dict, **hyperparameters)
    return detected_outliers.values(), detected_outliers.keys(), len(detected_outliers)
