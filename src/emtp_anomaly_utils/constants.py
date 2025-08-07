"""
Constants and configuration for the EMTP outlier detection project.

This module contains all the constant values, dictionaries, and configuration
parameters used throughout the project for preprocessing, outlier detection,
and analysis of customer usage data.
"""

from pathlib import Path

# Project structure constants
PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT_RESULT_DIR = PROJECT_ROOT / "experiment_results"

# Demo data application dictionary - predefined list of applications for demo dataset
DEMO_APPLICATION_DICT = {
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
    "tpd": [],
    "traceability": [],
}

# Metrics available in the customer usage data
METRICS_LIST = [
    "CallCount",
    "ExecutionTime",
    "ObjectCount",
    "ObjectSize",
]

# Available action types in the customer usage data
ACTIONS_LIST = [
    "Application Edit",
    "BO Create",
    "BO Delete",
    "Blob Create",
    "Blob Delete",
    "Customer Edit",
    "Email Create",
    "IntegrationIn",
    "IntegrationOut",
    "Mobile Sync",
    "Monitoring",
    "Portal Execution",
    "Queue Create",
    "Queue Load",
    "Script",
    "User session",
    "Worker",
]

# Outlier detection methods configuration
# Each method includes its function name, hyperparameters, description, and mode
OUTLIER_METHODS = {
    "z-score": {
        "function": "detect_outliers_zscore",
        "hyperparameters": {
            "threshold": {
                "type": "float",
                "default": 3.0,
                "description": "The Z-score threshold to identify outliers.",
            }
        },
        "description": (
            "Detects outliers using the Z-score method. This statistical technique measures how many standard deviations a data point "
            "is from the mean. Data points with a Z-score above the specified threshold are considered outliers. "
            "It is best suited for normally distributed data and is simple to interpret. "
            "[Learn more on Wikipedia](https://en.wikipedia.org/wiki/Standard_score)."
        ),
        "mode": "univariate",
    },
    "iqr": {
        "function": "detect_outliers_iqr",
        "hyperparameters": {
            "multiplier": {
                "type": "float",
                "default": 1.5,
                "description": "The multiplier for the IQR to identify outliers.",
            }
        },
        "description": (
            "Detects outliers using the Interquartile Range (IQR) method. This approach identifies outliers as data points that fall "
            "below Q1 - (multiplier × IQR) or above Q3 + (multiplier × IQR), where IQR is the difference between the 75th and 25th percentiles. "
            "It is robust to non-normal data and less sensitive to extreme values. "
            "[Learn more on Wikipedia](https://en.wikipedia.org/wiki/Interquartile_range)."
        ),
        "mode": "univariate",
    },
    "centroid": {
        "function": "detect_outliers_centroid_distance",
        "hyperparameters": {
            "n_clusters": {
                "type": "int",
                "default": 3,
                "description": "The number of clusters for KMeans.",
            }
        },
        "description": (
            "Detects outliers based on the distance from cluster centroids using KMeans clustering. "
            "Data points that are farthest from their assigned cluster centroid are flagged as outliers. "
            "This method is useful for identifying points that do not fit well into any cluster. "
            "[Learn more on Wikipedia](https://en.wikipedia.org/wiki/K-means_clustering)."
        ),
        "mode": "univariate",
    },
    "isolation_forest": {
        "function": "detect_outliers_isolation_forest",
        "hyperparameters": {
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
        "description": (
            "Detects outliers using the Isolation Forest algorithm, which isolates anomalies instead of profiling normal data points. "
            "It works by randomly partitioning data and measuring how many splits are required to isolate a point. "
            "Fewer splits indicate a potential outlier. This method is efficient for high-dimensional datasets. "
            "[Learn more on Wikipedia](https://en.wikipedia.org/wiki/Isolation_forest)."
        ),
        "mode": "univariate",
    },
    "svm": {
        "function": "detect_outliers_svm",
        "hyperparameters": {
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
        "description": (
            "Detects outliers using the One-Class Support Vector Machine (SVM) algorithm. "
            "This method learns a decision function for outlier detection and is effective for high-dimensional data. "
            "It separates the majority of data from the origin in feature space, flagging points that fall outside the learned boundary as outliers. "
            "[Learn more on Wikipedia](https://en.wikipedia.org/wiki/Support_vector_machine#One-class_SVM)."
        ),
        "mode": "univariate",
    },
    "autoencoder": {
        "function": "detect_outliers_autoencoder",
        "hyperparameters": {
            "threshold": {
                "type": "float",
                "default": 2.0,
                "description": "Reconstruction error threshold to identify outliers.",
            },
        },
        "description": (
            "Detects outliers using an autoencoder neural network. The autoencoder is trained to reconstruct normal data, "
            "and data points with high reconstruction error (above the threshold) are considered outliers. "
            "This method is powerful for capturing complex, non-linear relationships in multivariate data. "
            "[Learn more on Wikipedia](https://en.wikipedia.org/wiki/Autoencoder)."
        ),
        "mode": "multivariate",
    },
    "mahalanobis": {
        "function": "detect_outliers_mahalanobis",
        "hyperparameters": {
            "threshold": {
                "type": "float",
                "default": 3.0,
                "description": "Mahalanobis distance threshold to identify outliers.",
            }
        },
        "description": (
            "Detects outliers using the Mahalanobis distance, which measures the distance of a point from the mean of a multivariate distribution, "
            "taking into account the correlations between variables. Points with a Mahalanobis distance above the threshold are flagged as outliers. "
            "This method is suitable for multivariate normal data. "
            "[Learn more on Wikipedia](https://en.wikipedia.org/wiki/Mahalanobis_distance)."
        ),
        "mode": "multivariate",
    },
    "intersection": {
        "function": None,
        "hyperparameters": {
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
        "description": (
            "Detects outliers by finding the intersection of multiple selected outlier detection methods. "
            "Only data points flagged as outliers by all chosen methods are considered final outliers. "
            "This approach increases robustness by combining the strengths of different algorithms. "
            "See [Outlier Detection](https://en.wikipedia.org/wiki/Anomaly_detection) for more information."
        ),
        "mode": "intersection",
    },
}

# List of all available outlier detection method names
OUTLIER_DETECTION_METHODS = list(OUTLIER_METHODS.keys())
