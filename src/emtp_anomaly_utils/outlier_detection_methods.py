import numpy as np
from sklearn.cluster import KMeans
from sklearn.discriminant_analysis import StandardScaler
from scipy.spatial.distance import cdist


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
