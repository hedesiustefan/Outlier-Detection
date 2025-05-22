import numpy as np
from sklearn.cluster import KMeans
from sklearn.discriminant_analysis import StandardScaler
from scipy.spatial.distance import cdist
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM
import torch
import torch.nn as nn
import torch.optim as optim


def detect_outliers_zscore(data, threshold):
    """
    Detects outliers in a dictionary of key-value pairs using Z-scores.
    Args:
        data (dict): A dictionary where keys are identifiers and values are numerical data.
        threshold (float): The Z-score threshold to identify outliers (default is 3).
    Returns:
        dict: A dictionary containing the outliers with their corresponding keys, values, and explanations.
    """
    if not data:
        return {}

    # Extract values from the dictionary
    values = list(data.values())

    # Calculate mean and standard deviation
    mean = np.mean(values)
    std_dev = np.std(values)

    if std_dev == 0:
        return {}  # No outliers if all values are the same

    # Calculate Z-scores and find outliers with explanations
    outliers = {
        key: (
            value,
            f"For a mean of {mean} and a standard deviation of {std_dev}, value {value} is an outlier because its Z-score is {abs((value - mean) / std_dev):.2f}, which exceeds the threshold of {threshold}.",
        )
        for key, value in data.items()
        if abs((value - mean) / std_dev) > threshold
    }

    return outliers


def detect_outliers_iqr(data, multiplier):
    """
    Detects outliers in a dictionary of key-value pairs using the Interquartile Range (IQR) method.
    Args:
        data (dict): A dictionary where keys are identifiers and values are numerical data.
        multiplier (float): The multiplier for the IQR to identify outliers (default is 1.5).
    Returns:
        dict: A dictionary containing the outliers with their corresponding keys, values, and explanations.
    """
    if not data:
        return {}

    # Extract values from the dictionary
    values = list(data.values())

    # Calculate Q1 (25th percentile) and Q3 (75th percentile)
    q1 = np.percentile(values, 25)
    q3 = np.percentile(values, 75)

    # Calculate IQR
    iqr = q3 - q1

    # Define lower and upper bounds
    lower_bound = q1 - multiplier * iqr
    upper_bound = q3 + multiplier * iqr

    # Find outliers with explanations
    outliers = {
        key: (
            value,
            f"For Q1 = {q1}, Q3 = {q3}, and IQR = {iqr}, value {value} is an outlier because it is {'below' if value < lower_bound else 'above'} the bounds [{lower_bound}, {upper_bound}].",
        )
        for key, value in data.items()
        if value < lower_bound or value > upper_bound
    }

    return outliers


def detect_outliers_centroid_distance(data, n_clusters=3):
    """
    Detects outliers in a dictionary of key-value pairs using the Centroid Distance between Clusters created by KMeans method.
    Args:
        data (dict): A dictionary where keys are identifiers and values are numerical data.
        n_clusters (int): The optimal number of clusters taken from running the "plot_elbow_method" method.
    Returns:
        dict: A dictionary containing the outliers with their corresponding keys, values, and explanations.
    """

    if not data:
        return {}

    # Convert the dictionary to a 2D NumPy array where rows are customers and columns are their data
    client_names = list(data.keys())  # List of customer names (keys)
    data_matrix = np.array(list(data.values())).reshape(-1, 1)

    # Scale the data (Standardization)
    scaler = StandardScaler()
    scaled_data = scaler.fit_transform(data_matrix)

    # Apply KMeans clustering
    kmeans = KMeans(n_clusters=n_clusters, random_state=0)
    labels = kmeans.fit_predict(scaled_data)

    # Get the centroids of each cluster
    centroids = kmeans.cluster_centers_

    # Calculate the Euclidean distance between the centroids
    centroid_distances = cdist(centroids, centroids, "euclidean")

    # Calculate the mean and max distance between centroids
    mean_distance = np.mean(centroid_distances)
    max_distance = np.max(centroid_distances)

    # Identify clusters that are far away from others (outlier clusters)
    outlier_clusters = []
    for i, dist in enumerate(np.sum(centroid_distances, axis=1)):
        if dist > n_clusters * (
            1.2 * mean_distance
        ):  # Threshold: 1.2 times the mean centroid distance
            outlier_clusters.append(i)

    # Find the customers whose data points belong to the outlier clusters
    outlier_customers = {}
    for i, label in enumerate(labels):
        if label in outlier_clusters:
            customer_name = client_names[i]
            value = data[customer_name]
            # Create explanation for outlier detection based on centroid distance
            explanation = (
                f"The customer {customer_name} belongs to an outlier cluster. "
                f"Cluster {label} is far from others with a centroid distance greater than 1.2 times the mean distance. "
                f"The value for this customer is {value}."
            )
            outlier_customers[customer_name] = (value, explanation)

    return outlier_customers


def detect_outliers_isolation_forest(data, contamination=0.1, random_state=42):
    """
    Detects outliers in a dictionary of key-value pairs using the Isolation Forest method.
    Args:
        data (dict): A dictionary where keys are identifiers and values are numerical data.
        contamination (float): The proportion of outliers in the data set (used by Isolation Forest).
        random_state (int): Random seed for reproducibility.
    Returns:
        dict: A dictionary containing the outliers with their corresponding keys, values, and explanations.
    """
    if not data:
        return {}

    client_names = list(data.keys())
    values = np.array(list(data.values())).reshape(-1, 1)

    # Standardize the values
    scaler = StandardScaler()
    scaled_values = scaler.fit_transform(values)

    # Fit the Isolation Forest
    iso_forest = IsolationForest(contamination=contamination, random_state=random_state)
    preds = iso_forest.fit_predict(scaled_values)
    scores = iso_forest.decision_function(scaled_values)

    # Collect outliers and create explanations
    outliers = {}
    for i, pred in enumerate(preds):
        if pred == -1:  # -1 means outlier
            customer = client_names[i]
            value = values[i][0]
            score = scores[i]
            explanation = (
                f"Customer '{customer}' with value {value} was flagged as an outlier by Isolation Forest "
                f"(anomaly score: {score:.4f}, contamination: {contamination})."
            )
            outliers[customer] = (value, explanation)

    return outliers


def detect_outliers_svm(data, nu=0.1, kernel="rbf", gamma="scale"):
    """
    Detects outliers in a dictionary of key-value pairs using One-Class SVM.
    Args:
        data (dict): A dictionary where keys are identifiers and values are numerical data.
        nu (float): An upper bound on the fraction of training errors and a lower bound of the fraction of support vectors.
        kernel (str): Specifies the kernel type to be used in the algorithm.
        gamma (str or float): Kernel coefficient.
    Returns:
        dict: A dictionary containing the outliers with their corresponding keys, values, and explanations.
    """
    if not data:
        return {}

    client_names = list(data.keys())
    values = np.array(list(data.values())).reshape(-1, 1)

    # Standardize the values
    scaler = StandardScaler()
    scaled_values = scaler.fit_transform(values)

    # Fit One-Class SVM
    svm = OneClassSVM(nu=nu, kernel=kernel, gamma=gamma)
    preds = svm.fit_predict(scaled_values)
    scores = svm.decision_function(scaled_values)

    # Collect outliers and create explanations
    outliers = {}
    for i, pred in enumerate(preds):
        if pred == -1:  # -1 indicates an outlier
            customer = client_names[i]
            value = values[i][0]
            score = scores[i]
            explanation = (
                f"Customer '{customer}' with value {value} was detected as an outlier by One-Class SVM "
                f"(anomaly score: {score:.4f}, nu: {nu}, kernel: '{kernel}', gamma: {gamma})."
            )
            outliers[customer] = (value, explanation)

    return outliers


def detect_outliers_autoencoder(
    data, threshold=2.0, epochs=100, learning_rate=0.01, hidden_dim=8, random_state=42
):
    """
    Detects outliers in a dictionary of key-value pairs using a simple Autoencoder neural network.
    Args:
        data (dict): A dictionary where keys are identifiers and values are numerical data.
        threshold (float): The reconstruction error threshold to identify outliers.
        epochs (int): Number of training epochs for the autoencoder.
        learning_rate (float): Learning rate for the optimizer.
        hidden_dim (int): Number of hidden units in the autoencoder.
        random_state (int): Random seed for reproducibility.
    Returns:
        dict: A dictionary containing the outliers with their corresponding keys, values, and explanations.
    """
    if not data:
        return {}

    torch.manual_seed(random_state)
    client_names = list(data.keys())
    values = np.array(list(data.values()), dtype=np.float32).reshape(-1, 1)

    # Standardize the values
    scaler = StandardScaler()
    scaled_values = scaler.fit_transform(values)
    X = torch.tensor(scaled_values, dtype=torch.float32)

    # Define a simple autoencoder
    class Autoencoder(nn.Module):
        def __init__(self, input_dim, hidden_dim):
            super().__init__()
            self.encoder = nn.Linear(input_dim, hidden_dim)
            self.decoder = nn.Linear(hidden_dim, input_dim)

        def forward(self, x):
            encoded = torch.relu(self.encoder(x))
            decoded = self.decoder(encoded)
            return decoded

    input_dim = X.shape[1]
    model = Autoencoder(input_dim, hidden_dim)
    criterion = nn.MSELoss()
    optimizer = optim.Adam(model.parameters(), lr=learning_rate)

    # Train the autoencoder
    for epoch in range(epochs):
        optimizer.zero_grad()
        outputs = model(X)
        loss = criterion(outputs, X)
        loss.backward()
        optimizer.step()

    # Compute reconstruction errors
    with torch.no_grad():
        reconstructed = model(X)
        errors = torch.mean((X - reconstructed) ** 2, dim=1).numpy()

    # Find outliers
    outliers = {}
    for i, error in enumerate(errors):
        if error > threshold:
            customer = client_names[i]
            value = values[i][0]
            explanation = (
                f"Customer '{customer}' with value {value} was detected as an outlier by Autoencoder "
                f"(reconstruction error: {error:.4f}, threshold: {threshold})."
            )
            outliers[customer] = (value, explanation)
    return outliers


def detect_outliers_intersection(data, selected_methods, params):
    """
    Runs multiple outlier detection methods and returns only the intersecting outliers.

    Args:
        data (dict): Dictionary of key-value pairs to analyze.
        selected_methods (list): List of method names to use. Options: "z-score", "iqr", "centroid", "isolation_forest", "svm".
        params (dict): Dictionary of hyperparameters for each method. Keys: method names.

    Returns:
        dict: Dictionary of customers flagged as outliers by all selected methods, with combined explanations.
    """
    outlier_keys = []
    all_outliers = {}

    if "z-score" in selected_methods:
        z_outliers = detect_outliers_zscore(
            data, params.get("z-score", {}).get("threshold", 3.0)
        )
        outlier_keys.append(set(z_outliers.keys()))
        all_outliers["z-score"] = z_outliers

    if "iqr" in selected_methods:
        iqr_outliers = detect_outliers_iqr(
            data, params.get("iqr", {}).get("multiplier", 1.5)
        )
        outlier_keys.append(set(iqr_outliers.keys()))
        all_outliers["iqr"] = iqr_outliers

    if "centroid" in selected_methods:
        centroid_outliers = detect_outliers_centroid_distance(
            data, params.get("centroid", {}).get("n_clusters", 3)
        )
        outlier_keys.append(set(centroid_outliers.keys()))
        all_outliers["centroid"] = centroid_outliers

    if "isolation_forest" in selected_methods:
        iso_outliers = detect_outliers_isolation_forest(
            data, params.get("isolation_forest", {}).get("contamination", 0.1)
        )
        outlier_keys.append(set(iso_outliers.keys()))
        all_outliers["isolation_forest"] = iso_outliers

    if "svm" in selected_methods:
        svm_params = params.get("svm", {})
        svm_outliers = detect_outliers_svm(
            data,
            nu=svm_params.get("nu", 0.1),
            kernel=svm_params.get("kernel", "rbf"),
            gamma=svm_params.get("gamma", "scale"),
        )
        outlier_keys.append(set(svm_outliers.keys()))
        all_outliers["svm"] = svm_outliers

    if "autoencoder" in selected_methods:
        auto_params = params.get("autoencoder", {})
        auto_outliers = detect_outliers_autoencoder(
            data,
            threshold=auto_params.get("threshold", 2.0),
            epochs=auto_params.get("epochs", 100),
            learning_rate=auto_params.get("learning_rate", 0.01),
            hidden_dim=auto_params.get("hidden_dim", 8),
            random_state=auto_params.get("random_state", 42),
        )
        outlier_keys.append(set(auto_outliers.keys()))
        all_outliers["autoencoder"] = auto_outliers

    if not outlier_keys:
        return {}

    # Find intersection of all selected methods' outlier sets
    common_outliers = set.intersection(*outlier_keys)

    # Build combined output with aggregated explanations
    combined_outliers = {}
    for customer in common_outliers:
        value = data[customer]
        explanations = []

        for method_name in selected_methods:
            method_outliers = all_outliers.get(method_name, {})
            if customer in method_outliers:
                explanations.append(method_outliers[customer][1])

        combined_outliers[customer] = (value, "\n".join(explanations))

    return combined_outliers


# Dictionary mapping method names to their required hyperparameters and descriptions
OUTLIER_METHOD_HYPERPARAMETERS = {
    "z-score": {
        "threshold": {
            "type": "float",
            "default": 3.0,
            "description": "The Z-score threshold to identify outliers.",
        }
    },
    "iqr": {
        "multiplier": {
            "type": "float",
            "default": 1.5,
            "description": "The multiplier for the IQR to identify outliers.",
        }
    },
    "centroid": {
        "n_clusters": {
            "type": "int",
            "default": 3,
            "description": "The number of clusters for KMeans.",
        }
    },
    "isolation_forest": {
        "contamination": {
            "type": "float",
            "default": 0.1,
            "description": "The proportion of outliers in the data set.",
        },
        "random_state": {
            "type": "int",
            "default": 42,
            "description": "Random seed for reproducibility.",
        },
    },
    "svm": {
        "nu": {
            "type": "float",
            "default": 0.1,
            "description": "Upper bound on the fraction of training errors.",
        },
        "kernel": {
            "type": "str",
            "default": "rbf",
            "description": "Specifies the kernel type to be used in the algorithm.",
        },
        "gamma": {
            "type": "str or float",
            "default": "scale",
            "description": "Kernel coefficient.",
        },
    },
    "autoencoder": {
        "threshold": {
            "type": "float",
            "default": 0.1,
            "description": "Reconstruction error threshold to identify outliers.",
        },
        "epochs": {
            "type": "int",
            "default": 100,
            "description": "Number of training epochs for the autoencoder.",
        },
        "learning_rate": {
            "type": "float",
            "default": 0.01,
            "description": "Learning rate for the optimizer.",
        },
        "hidden_dim": {
            "type": "int",
            "default": 2,
            "description": "Number of hidden units in the autoencoder.",
        },
        "random_state": {
            "type": "int",
            "default": 42,
            "description": "Random seed for reproducibility.",
        },
    },
    "intersection": {
        "selected_methods": {
            "type": "list",
            "default": ["z-score", "iqr"],
            "description": "List of outlier detection methods to use for intersection.",
        },
        "params": {
            "type": "dict",
            "default": {},
            "description": "Dictionary of hyperparameters for each method.",
        },
    },
}


def get_method_hyperparameters(method_name):
    """
    Returns the hyperparameter specification for a given outlier detection method.
    Args:
        method_name (str): The name of the outlier detection method.
    Returns:
        dict: Hyperparameter specification for the method.
    """
    return OUTLIER_METHOD_HYPERPARAMETERS.get(method_name, {})
