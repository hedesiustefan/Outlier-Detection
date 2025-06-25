# =====================================================================================
#                                      IMPORTS & CONSTANTS
# =====================================================================================
import numpy as np
from scipy.spatial import distance
from sklearn.cluster import KMeans
from sklearn.discriminant_analysis import StandardScaler
from scipy.spatial.distance import cdist
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM
import os
import torch
import torch.nn as nn
import torch.optim as optim
import pandas as pd
from emtp_anomaly_utils.constants import (
    METRICS_LIST,
    ACTIONS_LIST,
    OUTLIER_METHODS,
    PROJECT_ROOT,
)
from dataclasses import dataclass


# =====================================================================================
#                                         DATA CLASSES
# =====================================================================================
@dataclass
class OutlierRecord:
    CustomerName: str
    Reason: str


# =====================================================================================
#                                    TOP LEVEL METHODS
# =====================================================================================
def detect_outliers(data, method, hyperparameters):
    """
    Dispatches to the correct outlier detection method based on the mode.

    Args:
        data: Input data, typically a DataFrame or dict, depending on the method.
        method: String key for the outlier detection method (must be in OUTLIER_METHODS).
        hyperparameters: Dict of hyperparameters for the selected method.

    Returns:
        List of OutlierRecord or list of outlier keys, depending on the method.
    """
    method_info = OUTLIER_METHODS.get(method)
    if not method_info:
        raise ValueError(f"Unsupported method: {method}")
    mode = method_info.get("mode")
    if mode == "intersection":
        return detect_outliers_intersection(data, hyperparameters)
    elif mode == "univariate" or mode == "multivariate":
        func = globals()[method_info["function"]]
        if mode == "univariate":
            return detect_outliers_univariate(data, func, hyperparameters)
        else:
            return detect_outliers_multivariate(data, func, hyperparameters)
    else:
        raise ValueError(f"Unsupported mode: {mode}")


def detect_outliers_univariate(data, func, hyperparameters):
    """
    Runs a univariate outlier detection function for each metric-action pair.

    Args:
        data: DataFrame with columns ['Metric', 'Action', 'CustomerName', 'mean'].
        func: Univariate outlier detection function.
        hyperparameters: Dict of hyperparameters for the function.

    Returns:
        List of OutlierRecord for detected outliers.
    """
    outlier_records = []
    for metric in METRICS_LIST:
        for action in ACTIONS_LIST:
            metric_action_df = data[
                (data["Metric"] == metric) & (data["Action"] == action)
            ]
            customer_mean_values_df = metric_action_df[["CustomerName", "mean"]].copy()
            customer_to_mean = customer_mean_values_df.set_index("CustomerName")[
                "mean"
            ].to_dict()
            if not customer_to_mean:
                continue
            outlier_customers = func(customer_to_mean, **hyperparameters)
            for customer_name in outlier_customers:
                outlier_records.append(
                    OutlierRecord(
                        CustomerName=customer_name, Reason=f"{metric}-{action}"
                    )
                )
    return outlier_records


def detect_outliers_multivariate(data, func, hyperparameters):
    """
    Runs a multivariate outlier detection function on pivoted customer data.

    Args:
        data: DataFrame with columns ['Metric', 'Action', 'CustomerName', 'mean'].
        func: Multivariate outlier detection function.
        hyperparameters: Dict of hyperparameters for the function.

    Returns:
        Output of the multivariate outlier detection function (typically a list of outlier keys or OutlierRecord).
    """
    data["Metric_Action"] = data["Metric"] + "-" + data["Action"]
    pivot_df = data.pivot_table(
        index="CustomerName", columns="Metric_Action", values="mean", fill_value=0
    )
    customer_feature_dict = {k: list(v) for k, v in pivot_df.iterrows()}
    return func(customer_feature_dict, **hyperparameters)


def detect_outliers_intersection(data, params):
    """
    Returns customers flagged as outliers by all selected methods, with combined explanations.

    Args:
        data: Input data for outlier detection.
        params: Dict mapping method names to their hyperparameters.

    Returns:
        List of OutlierRecord for customers flagged as outliers by all selected methods.
    """
    all_outliers = {}
    selected_methods = list(params.keys())
    outlier_sets = []
    for method in selected_methods:
        outlier_records = detect_outliers(data, method, params[method])
        all_outliers[method] = outlier_records
        outlier_sets.append(set(r.CustomerName for r in outlier_records))
    if not outlier_sets:
        return []
    common_outliers = set.intersection(*outlier_sets)
    outliers = []
    for customer in common_outliers:
        explanations = []
        for method in selected_methods:
            reasons = [
                r.Reason for r in all_outliers[method] if r.CustomerName == customer
            ]
            explanations.extend([f"{method}: {reason}" for reason in reasons])
        outliers.append(
            OutlierRecord(CustomerName=customer, Reason="; ".join(explanations))
        )
    return outliers


# =====================================================================================
#                                    UNIVARIATE METHODS
# =====================================================================================
def detect_outliers_zscore(data, threshold):
    values = list(data.values())
    mean = np.mean(values)
    std_dev = np.std(values)
    if std_dev == 0:
        return []
    return [
        key for key, value in data.items() if abs((value - mean) / std_dev) > threshold
    ]


def detect_outliers_iqr(data, multiplier):
    values = list(data.values())
    q1 = np.percentile(values, 25)
    q3 = np.percentile(values, 75)
    iqr = q3 - q1
    lower_bound = q1 - multiplier * iqr
    upper_bound = q3 + multiplier * iqr
    return [
        key for key, value in data.items() if value < lower_bound or value > upper_bound
    ]


def detect_outliers_centroid_distance(data, n_clusters):
    client_names = list(data.keys())
    data_matrix = np.array(list(data.values())).reshape(-1, 1)
    scaler = StandardScaler()
    scaled_data = scaler.fit_transform(data_matrix)
    kmeans = KMeans(n_clusters=n_clusters, random_state=0)
    labels = kmeans.fit_predict(scaled_data)
    centroids = kmeans.cluster_centers_
    centroid_distances = cdist(centroids, centroids, "euclidean")
    mean_distance = np.mean(centroid_distances)
    outlier_clusters = [
        i
        for i, dist in enumerate(np.sum(centroid_distances, axis=1))
        if dist > n_clusters * (1.2 * mean_distance)
    ]
    return [
        client_names[i] for i, label in enumerate(labels) if label in outlier_clusters
    ]


def detect_outliers_isolation_forest(data, contamination=0.1, random_state=42):
    if not data:
        return {}
    client_names = list(data.keys())
    values = np.array(list(data.values())).reshape(-1, 1)
    scaler = StandardScaler()
    scaled_values = scaler.fit_transform(values)
    iso_forest = IsolationForest(contamination=contamination, random_state=random_state)
    preds = iso_forest.fit_predict(scaled_values)
    return [client_names[i] for i, pred in enumerate(preds) if pred == -1]


def detect_outliers_svm(data, nu=0.1, kernel="rbf", gamma="scale"):
    if not data:
        return {}
    client_names = list(data.keys())
    values = np.array(list(data.values())).reshape(-1, 1)
    scaler = StandardScaler()
    scaled_values = scaler.fit_transform(values)
    svm = OneClassSVM(nu=nu, kernel=kernel, gamma=gamma)
    preds = svm.fit_predict(scaled_values)
    return [client_names[i] for i, pred in enumerate(preds) if pred == -1]


# =====================================================================================
#                                   MULTIVARIATE METHODS
# =====================================================================================
def detect_outliers_autoencoder(
    data,
    threshold=0.01,
    epochs=100,
    learning_rate=0.001,
    hidden_dim=8,
    random_state=42,
    model_path=None,
    app_name=None,
):
    if not data:
        return []
    if model_path is None:
        if app_name is not None:
            model_path = f"{PROJECT_ROOT}/models/autoencoder_{app_name}.pt"
        else:
            model_path = f"{PROJECT_ROOT}/models/autoencoder_model.pt"
    torch.manual_seed(random_state)
    client_names = list(data.keys())
    values_list = list(data.values())
    values = np.array(values_list)
    scaler = StandardScaler()
    scaled_values = scaler.fit_transform(values)
    X = torch.tensor(scaled_values, dtype=torch.float32)

    class SimpleAutoencoder(nn.Module):
        def __init__(self, input_dim, hidden_dim):
            super().__init__()
            self.encoder = nn.Linear(input_dim, hidden_dim)
            self.decoder = nn.Linear(hidden_dim, input_dim)

        def forward(self, x):
            encoded = torch.relu(self.encoder(x))
            return self.decoder(encoded)

    input_dim = X.shape[1]
    model = SimpleAutoencoder(input_dim, hidden_dim)
    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=learning_rate)
    if os.path.exists(model_path):
        model.load_state_dict(torch.load(model_path))
        model.eval()
    else:
        for _ in range(epochs):
            optimizer.zero_grad()
            outputs = model(X)
            loss = criterion(outputs, X)
            loss.backward()
            optimizer.step()
        torch.save(model.state_dict(), model_path)
    with torch.no_grad():
        reconstructed = model(X)
        errors = torch.mean((X - reconstructed) ** 2, dim=1).numpy()
    return [
        OutlierRecord(CustomerName=client_names[i], Reason=errors[i] - threshold)
        for i, error in enumerate(errors)
        if error > threshold
    ]


def detect_outliers_mahalanobis(data, threshold=3.0):
    if isinstance(data, dict):
        data = pd.DataFrame.from_dict(data, orient="index")
    else:
        data = data.copy()
    X = data.values
    mean = np.mean(X, axis=0)
    cov = np.cov(X, rowvar=False)
    try:
        inv_covmat = np.linalg.inv(cov)
    except np.linalg.LinAlgError:
        cov += np.eye(cov.shape[0]) * 1e-6
        inv_covmat = np.linalg.inv(cov)
    dists = np.array([distance.mahalanobis(x, mean, inv_covmat) for x in X])
    return [
        OutlierRecord(CustomerName=data.index[i], Reason=dists[i] - threshold)
        for i in range(len(dists))
        if dists[i] > threshold
    ]
