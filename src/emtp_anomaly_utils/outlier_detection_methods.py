from abc import ABC, abstractmethod
from typing import List, Tuple
import numpy as np


class OutlierDetection(ABC):
    """
    Abstract base class for outlier detection methods.
    """

    @abstractmethod
    def detect_outliers(self, data: List[Tuple[str, float]]) -> List[Tuple[str, float]]:
        """
        Detects outliers in the given data.

        Args:
            data (List[Tuple[str, float]]): A list of key-value pairs where the key is a string
                                            and the value is a numeric value.

        Returns:
            List[Tuple[str, float]]: A list of key-value pairs identified as outliers.
        """
        pass


class IQRBasedOutlierDetection(OutlierDetection):
    """
    Outlier detection using the Interquartile Range (IQR) method.
    """

    def __init__(self, multiplier: float = 1.5):
        """
        Initializes the IQR-based outlier detection method.

        Args:
            multiplier (float): The multiplier for the IQR to define the outlier range (default is 1.5).
        """
        self.multiplier = multiplier

    def detect_outliers(self, data: List[Tuple[str, float]]) -> List[Tuple[str, float]]:
        """
        Detects outliers using the IQR method.

        Args:
            data (List[Tuple[str, float]]): A list of key-value pairs where the key is a string
                                            and the value is a numeric value.

        Returns:
            List[Tuple[str, float]]: A list of key-value pairs identified as outliers.
        """
        if len(data) < 2:
            return []  # Not enough data to determine outliers

        # Extract values from the data
        values = np.array([value for _, value in data])

        # Calculate Q1 (25th percentile) and Q3 (75th percentile)
        q1 = np.percentile(values, 25)
        q3 = np.percentile(values, 75)

        # Calculate the IQR
        iqr = q3 - q1

        # Define the lower and upper bounds for outliers
        lower_bound = q1 - self.multiplier * iqr
        upper_bound = q3 + self.multiplier * iqr

        # Identify outliers
        outliers = [
            (str(int(key)), value)
            for key, value in data
            if value < lower_bound or value > upper_bound
        ]

        return outliers
