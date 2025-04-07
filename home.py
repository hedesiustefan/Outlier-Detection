import streamlit as st
import os
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from collections import defaultdict
from scipy.stats import norm
import plotly.express as px

st.write("""
         # EMTP Osapiens Outlier Detection
         Here you can visualize the data and outliers for the Osapiens customers and applications.
         """)

base_dir = "data"
valid_applications = [
    "supplier-os-client.json", "supplier-os-hub.json", "landing-page.json",
    "double-materiality-assessment.json", "corporate-sustainability-reporting-directive.json",
    "carbon-border-adjustment-mechanism.json", "corporate-carbon-footprint.json",
    "cross-application.json", "eu-deforestation-regulation.json", "eu-taxonomy.json",
    "field-service-os.json", "tpd.json", "traceability.json", "product-compliance-browser.json"
]

@st.cache_data
def get_customers_and_applications():
    customers = set()
    applications = set(valid_applications)
    applications.add("different_apps")
    for filename in os.listdir(base_dir):
        if filename.startswith("Usage_Data_2024_CustomerId"):
            name_part = filename.replace("Usage_Data_2024_CustomerId", "")
            app_found = False
            for app in valid_applications:
                if name_part.endswith(app):
                    customer = name_part[: -len(app) - 1]
                    customers.add(customer)
                    app_found = True
                    break
            if not app_found:
                customer = name_part.split('-')[0]
                customers.add(customer)
    return sorted(list(customers)), sorted(list(applications))

@st.cache_data
def get_customer_id_to_name_map():
    id_to_name = {}
    for filename in os.listdir(base_dir):
        if filename.startswith("Usage_Data_2024_CustomerId"):
            name_part = filename.replace("Usage_Data_2024_CustomerId", "")
            for app in valid_applications:
                if name_part.endswith(app):
                    customer_name = name_part[: -len(app) - 1]
                    try:
                        with open(os.path.join(base_dir, filename), 'r') as f:
                            file_data = json.load(f)
                            if isinstance(file_data, dict):
                                for customer_id in file_data.keys():
                                    id_to_name[customer_id] = customer_name
                            elif isinstance(file_data, list):
                                for entry in file_data:
                                    for customer_id in entry.keys():
                                        id_to_name[customer_id] = customer_name
                    except Exception as e:
                        st.warning(f"Error reading {filename}: {e}")
                    break
    return id_to_name


@st.cache_data
def load_data(customer, application):
    data_files = []
    for filename in os.listdir(base_dir):
        if filename.startswith("Usage_Data_2024_CustomerId"):
            name_part = filename.replace("Usage_Data_2024_CustomerId", "")
            current_app = None
            current_customer = None
            for app in valid_applications:
                if name_part.endswith(app):
                    current_customer = name_part[: -len(app) - 1]
                    current_app = app
                    break
            if not current_app:
                current_customer = name_part.split('-')[0]
                current_app = "different_apps"
            if (customer == "All" or current_customer == customer) and \
               (application == "All" or current_app == application):
                data_files.append(os.path.join(base_dir, filename))

    all_data = []
    for file_path in data_files:
        try:
            with open(file_path, 'r') as f:
                file_data = json.load(f)
                all_data.extend(file_data if isinstance(file_data, list) else [file_data])
        except Exception as e:
            st.error(f"Error loading {file_path}: {e}")

    if all_data:
        try:
            flattened_rows = []
            for entry in all_data:
                for customer_id, data in entry.items():
                    for period in data.get("Usage_Stats", []):
                        for time_range, activity_data in period.items():
                            for activity, metrics in activity_data.items():
                                row = {"CustomerID": customer_id, "TimeRange": time_range, "Activity": activity}
                                row.update(metrics)
                                flattened_rows.append(row)
            return pd.DataFrame(flattened_rows)
        except Exception as e:
            st.error(f"Error normalizing data: {e}")
    return pd.DataFrame()

@st.cache_data
def get_available_metrics(df):
    return [col for col in df.columns if pd.api.types.is_numeric_dtype(df[col])]

# Sidebar Controls
scale_option = st.sidebar.radio("Y-axis Scale", ["linear", "log"], index=0)
apply_outlier_detection = st.sidebar.checkbox("Detect Outliers", value=False)
confidence_percent = None
z_score = None
if apply_outlier_detection:
    confidence_percent = st.sidebar.slider("Confidence Interval (%)", 50, 99, 95)
    z_score = norm.ppf((1 + confidence_percent / 100) / 2)

customers, applications = get_customers_and_applications()
customer_id_to_name = get_customer_id_to_name_map()
customers = ["All"] + customers
applications = ["All"] + applications

st.sidebar.header("Data Filters")
selected_customer = st.sidebar.selectbox("Select Customer", customers)
selected_application = st.sidebar.selectbox("Select Application", applications)

with st.spinner("Loading data..."):
    filtered_data = load_data(selected_customer, selected_application)

if not filtered_data.empty:
    activities = ["All"] + sorted(filtered_data["Activity"].unique())
    selected_activity = st.sidebar.selectbox("Select Activity Category", activities)
    if selected_activity != "All":
        filtered_data = filtered_data[filtered_data["Activity"] == selected_activity]

if not filtered_data.empty:
    st.subheader("Data Summary")
    st.write(f"Found {len(filtered_data)} records for the selected filters")

    metrics = get_available_metrics(filtered_data)
    if metrics:
        st.subheader("Metric Distribution")
        selected_metric = st.selectbox("Select a metric to visualize", metrics)

        fig, ax = plt.subplots(figsize=(10, 6))
        metric_data = filtered_data[selected_metric].dropna()

        if len(metric_data) > 0:
            mu, sigma = metric_data.mean(), metric_data.std()
            outliers = pd.Series([False]*len(metric_data), index=metric_data.index)

            if apply_outlier_detection:
                lower_bound = mu - z_score * sigma
                upper_bound = mu + z_score * sigma
                outliers = (metric_data < lower_bound) | (metric_data > upper_bound)
                st.info(f"Outliers = values outside {mu:.2f} ± {z_score:.2f} × {sigma:.2f} ({confidence_percent}% CI)")
                st.write(f"Number of outliers: {outliers.sum()}")

            sns.histplot(metric_data, kde=True, ax=ax, label="Histogram with KDE")

            ax.set_yscale(scale_option)

            # Normal distribution overlay
            x = np.linspace(metric_data.min(), metric_data.max(), 100)
            y = ((1 / (np.sqrt(2 * np.pi) * sigma)) * np.exp(-0.5 * ((x - mu) / sigma) ** 2))
            y_scaled = y * len(metric_data) * (metric_data.max() - metric_data.min()) / 10
            ax.plot(x, y_scaled, 'r--', linewidth=2, label="Normal Dist.")

            if apply_outlier_detection:
                ax.axvline(lower_bound, color='red', linestyle='--', label='Lower Bound')
                ax.axvline(upper_bound, color='red', linestyle='--', label='Upper Bound')

            ax.legend()

            ax.set_title(f'Distribution of {selected_metric}')
            ax.set_xlabel(selected_metric)
            ax.set_ylabel(f'Frequency ({scale_option} scale)')
            st.pyplot(fig)

            # Time Series Plot
            st.subheader("Metric Over Time")
            time_metric_df = filtered_data[["TimeRange", selected_metric, "CustomerID"]].copy()
            time_metric_df["CustomerName"] = time_metric_df["CustomerID"].map(customer_id_to_name)

            def extract_start_time(time_range_str):
                try:
                    start_ms = int(time_range_str.split("-")[0])
                    return pd.to_datetime(start_ms, unit='ms')
                except:
                    return pd.NaT

            time_metric_df["Date"] = time_metric_df["TimeRange"].apply(extract_start_time)
            time_metric_df = time_metric_df.dropna(subset=["Date", selected_metric])
            time_metric_df = time_metric_df.sort_values(by="Date")

            if apply_outlier_detection:
                time_metric_df["Outlier"] = (time_metric_df[selected_metric] < lower_bound) | (time_metric_df[selected_metric] > upper_bound)
                outlier_fig = px.scatter(
                time_metric_df,
                x="Date",
                y=selected_metric,
                color="Outlier",
                symbol="Outlier",
                color_discrete_map={True: "red", False: "blue"},
                symbol_map={True: "x", False: "circle"},
                hover_data=["CustomerName", selected_metric, "Date"],
                title=f"{selected_metric} over Time (Interactive with Outliers)",
                labels={
                    "Outlier": "Is Outlier",
                    selected_metric: selected_metric,
                    "Date": "Timestamp",
                    "CustomerName": "Customer"
                }
            )
                outlier_fig.update_layout(
                    legend_title_text='Point Type',
                    legend=dict(
                        itemsizing='constant',
                        orientation="v",
                        x=1.02,
                        xanchor="left"
                    )
                )
                st.plotly_chart(outlier_fig, use_container_width=True)
            else:
                fig2, ax2 = plt.subplots(figsize=(10, 5))

                # Plot line with CI
                lineplot = sns.lineplot(
                    data=time_metric_df,
                    x="Date",
                    y=selected_metric,
                    ax=ax2,
                    label="Metric Value or Mean",
                    ci=95
                )

                # Create a dummy handle for the CI legend entry
                from matplotlib.patches import Patch
                ci_patch = Patch(facecolor='lightblue', edgecolor='none', label='95% Confidence Interval')
                handles, labels = ax2.get_legend_handles_labels()
                handles.append(ci_patch)
                labels.append('95% Confidence Interval')

                ax2.legend(handles=handles, labels=labels, loc='upper right')

                ax2.set_title(f"{selected_metric} over Time")
                ax2.set_xlabel("Date")
                ax2.set_ylabel(selected_metric)
                st.pyplot(fig2)


            if st.checkbox("Show raw data"):
                st.write(filtered_data)
        else:
            st.warning(f"No valid data for {selected_metric}")
    else:
        st.warning("No numerical metrics found in the data")
else:
    st.warning("No data found for the selected customer and application")