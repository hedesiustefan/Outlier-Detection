import streamlit as st
from src.openai_utils import query
import os
import pandas as pd
from src.constants import ACTIONS_LIST, METRICS_LIST, APPLICATIONS_LIST
from src.outlier_detection_methods import (
    detect_outliers_zscore,
    detect_outliers_iqr,
)

if st.button("Go to Visualization page"):
    st.session_state["application"] = "eu-taxonomy"
    st.session_state["action"] = "Application Edit"
    st.session_state["metric"] = "CallCount"
    st.switch_page("pages/1_Data_Visualization.py")

st.title("Outlier Detection")

OUTLIER_DETECTION_METHODS = {
    "z-score": detect_outliers_zscore,
    "iqr": detect_outliers_iqr,
}


def detect_outliers(params):
    method = params["method"]
    hyperparameters = params["hyperparameters"]

    customer_outliers = []
    application_outlier_summary = []

    data_dir = "data/stats"

    # Iterate through applications and metrics
    for app in APPLICATIONS_LIST:
        stats = pd.read_csv(os.path.join(data_dir, f"{app}.csv"))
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
                    detected_outliers.items(), columns=["CustomerName", "Outlier"]
                )

                customer_outliers.append(
                    {
                        "Metric": metric,
                        "Action": action,
                        "Customers": detected_outliers_df["CustomerName"].tolist(),
                    }
                )

        customer_outliers_df = pd.DataFrame(customer_outliers)

        # Save grouped by customer
        exploded_df = customer_outliers_df.explode("Customers")
        exploded_df = exploded_df.rename(columns={"Customers": "CustomerName"})
        grouped_df = (
            exploded_df.groupby("CustomerName")
            .apply(lambda x: list(zip(x["Metric"], x["Action"])))
            .reset_index(name="Metric_Action")
        )

        total_outliers = exploded_df["CustomerName"].nunique()
        application_outlier_summary.append(
            {"Application": app, "TotalOutliers": total_outliers}
        )

    return grouped_df, pd.DataFrame(application_outlier_summary)


params = {
    "method": "z-score",
    "hyperparameters": {"threshold": 3},
}

# # Detect outliers and get results
# grouped_outliers, app_summary = detect_outliers(params)

# # Display results in Streamlit
# st.subheader("Grouped Outliers by Customer")
# st.dataframe(grouped_outliers)

# st.subheader("Application Outlier Summary")
# st.dataframe(app_summary)
