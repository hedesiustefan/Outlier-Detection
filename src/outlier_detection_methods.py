import numpy as np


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
