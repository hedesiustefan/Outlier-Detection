from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT_RESULT_DIR = PROJECT_ROOT / "experiment_results"

METRICS_LIST = [
    "CallCount",
    "ExecutionTime",
    "ObjectCount",
    "ObjectSize",
]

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
        "description": "Detects outliers using Z-score method.",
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
        "description": "Detects outliers using IQR method.",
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
        "description": "Detects outliers using centroid distance (KMeans).",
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
        "description": "Detects outliers using Isolation Forest.",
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
        "description": "Detects outliers using One-Class SVM.",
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
        "description": "Detects outliers using an autoencoder neural network.",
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
        "description": "Intersection of multiple outlier detection methods.",
        "mode": "other",
    },
}

OUTLIER_DETECTION_METHODS = list(OUTLIER_METHODS.keys())
