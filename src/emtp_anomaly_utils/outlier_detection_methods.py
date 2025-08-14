# =====================================================================================
#                                      IMPORTS & CONSTANTS
# =====================================================================================
import os
from dataclasses import dataclass

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from scipy.spatial import distance
from scipy.spatial.distance import cdist
from sklearn.cluster import KMeans
from sklearn.discriminant_analysis import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM

from emtp_anomaly_utils.constants import (
    ACTIONS_LIST,
    METRICS_LIST,
    OUTLIER_METHODS,
    PROJECT_ROOT,
)


# =====================================================================================
#                                         DATA CLASSES
# =====================================================================================
@dataclass
class OutlierRecord:
    Outlier: str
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
        data: DataFrame with columns ['Metric', 'Action', 'CustomerName or TimeRange', 'mean'].
        func: Univariate outlier detection function.
        hyperparameters: Dict of hyperparameters for the function.

    Returns:
        List of OutlierRecord for detected outliers.
    """
    outlier_records = []
    # Determine the grouping column: 'CustomerName' or 'TimeRange'
    if "CustomerName" in data.columns:
        group_col = "CustomerName"
    elif "TimeRange" in data.columns:
        group_col = "TimeRange"
    else:
        raise ValueError(
            "Data must contain either 'CustomerName' or 'TimeRange' column."
        )

    for metric in METRICS_LIST:
        for action in ACTIONS_LIST:
            metric_action_df = data[
                (data["Metric"] == metric) & (data["Action"] == action)
            ]
            group_mean_values_df = metric_action_df[[group_col, "mean"]].copy()
            group_to_mean = group_mean_values_df.set_index(group_col)["mean"].to_dict()
            if not group_to_mean:
                continue
            outlier_groups = func(group_to_mean, **hyperparameters)
            for group_name in outlier_groups:
                outlier_records.append(
                    OutlierRecord(Outlier=group_name, Reason=f"{metric}-{action}")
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
    # Determine the grouping column: 'CustomerName' or 'TimeRange'
    if "CustomerName" in data.columns:
        group_col = "CustomerName"
    elif "TimeRange" in data.columns:
        group_col = "TimeRange"
    else:
        raise ValueError(
            "Data must contain either 'CustomerName' or 'TimeRange' column."
        )
    pivot_df = data.pivot_table(
        index=group_col, columns="Metric_Action", values="mean", fill_value=0
    )
    group_feature_dict = {k: list(v) for k, v in pivot_df.iterrows()}
    return func(group_feature_dict, **hyperparameters)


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
    # For each method, collect the set of Outlier values (could be CustomerName or TimeRange)
    for method in selected_methods:
        outlier_records = detect_outliers(data, method, params[method])
        all_outliers[method] = outlier_records
        outlier_sets.append(set(r.Outlier for r in outlier_records))
    if not outlier_sets:
        return []
    common_outliers = set.intersection(*outlier_sets)
    outliers = []
    for outlier_value in common_outliers:
        explanations = []
        for method in selected_methods:
            reasons = [
                r.Reason for r in all_outliers[method] if r.Outlier == outlier_value
            ]
            explanations.extend([f"{method}: {reason}" for reason in reasons])
        outliers.append(
            OutlierRecord(Outlier=outlier_value, Reason="; ".join(explanations))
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
    data_type=None,
    app_name=None,
):
    if isinstance(data, dict):
        data = pd.DataFrame.from_dict(data, orient="index")
    else:
        data = data.copy()

    # First pass to determine input dimension for model path
    if isinstance(data, dict):
        group_keys = list(data.keys())
        values_list = list(data.values())
    elif isinstance(data, pd.DataFrame):
        group_keys = list(data.index)
        values_list = data.values.tolist()
    else:
        raise ValueError("Unsupported data type for autoencoder outlier detection")
    
    values = np.array(values_list)
    input_dim = values.shape[1]
    
    # Include input dimension in model path to avoid conflicts
    model_path = f"{PROJECT_ROOT}/models/autoencoder_{data_type}_{app_name}_dim{input_dim}.pt"

    print(f"Using model path: {model_path}")
    torch.manual_seed(random_state)
    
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
    
    # Check if we have enough features for autoencoder
    if input_dim < 2:
        return []  # Autoencoder needs multiple features
    
    model = SimpleAutoencoder(input_dim, hidden_dim)
    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=learning_rate)
    
    # Check if model exists and has compatible dimensions
    model_compatible = False
    if os.path.exists(model_path):
        try:
            checkpoint = torch.load(model_path)
            # Check if the saved model has the same input dimension
            if 'encoder.weight' in checkpoint:
                saved_input_dim = checkpoint['encoder.weight'].shape[1]
                if saved_input_dim == input_dim:
                    model.load_state_dict(checkpoint)
                    model.eval()
                    model_compatible = True
                else:
                    print(f"Model dimension mismatch: saved={saved_input_dim}, current={input_dim}. Retraining...")
        except Exception as e:
            print(f"Failed to load model: {e}. Retraining...")
    
    if not model_compatible:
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
    outliers = []
    for i, error in enumerate(errors):
        if error > threshold:
            # Try to use TimeRange or CustomerName as Outlier identifier
            identifier = None
            if isinstance(group_keys[i], (tuple, list)) and len(group_keys[i]) > 0:
                identifier = group_keys[i][0]
            else:
                identifier = group_keys[i]
            outliers.append(
                OutlierRecord(Outlier=str(identifier), Reason=error - threshold)
            )
    return outliers


def detect_outliers_mahalanobis(data, threshold=3.0):
    if isinstance(data, dict):
        data = pd.DataFrame.from_dict(data, orient="index")
    else:
        data = data.copy()
    X = data.values
    
    # Check if we have enough data and dimensions
    if X.shape[0] < 2:
        return []  # Need at least 2 samples
    if X.shape[1] < 2:
        return []  # Need at least 2 features for multivariate analysis
    
    mean = np.mean(X, axis=0)
    cov = np.cov(X, rowvar=False)
    
    # Handle scalar covariance (1D case)
    if np.isscalar(cov) or cov.ndim == 0:
        return []
    
    try:
        inv_covmat = np.linalg.inv(cov)
    except np.linalg.LinAlgError:
        # Add regularization for singular matrices
        if cov.ndim == 2:
            cov += np.eye(cov.shape[0]) * 1e-6
            try:
                inv_covmat = np.linalg.inv(cov)
            except np.linalg.LinAlgError:
                return []  # Still singular, return no outliers
        else:
            return []
    
    dists = np.array([distance.mahalanobis(x, mean, inv_covmat) for x in X])
    outliers = []
    for i in range(len(dists)):
        identifier = data.index[i]
        outliers.append(
            OutlierRecord(Outlier=str(identifier), Reason=dists[i] - threshold)
        )
    return [o for o in outliers if float(o.Reason) > 0]
