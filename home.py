import streamlit as st
import os
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from collections import defaultdict
        

st.write("""
         # EMTP Streamlit App
         This is a simple EMTP Streamlit app.
         """)        

        
# Define base directories and valid applications
base_dir = "../data"
valid_applications = [
    "supplier-os-client.json",
    "supplier-os-hub.json",
    "landing-page.json",
    "double-materiality-assessment.json",
    "corporate-sustainability-reporting-directive.json",
    "carbon-border-adjustment-mechanism.json",
    "corporate-carbon-footprint.json",
    "cross-application.json",
    "eu-deforestation-regulation.json",
    "eu-taxonomy.json",
    "field-service-os.json",
    "tpd.json",
    "traceability.json",
    "product-compliance-browser.json"
]

@st.cache_data
def get_customers_and_applications():
    """Extract unique customers and applications from the data directory."""
    customers = set()
    applications = set(valid_applications)
    applications.add("different_apps")
    
    for filename in os.listdir(base_dir):
        if filename.startswith("Usage_Data_2024_CustomerId"):
            name_part = filename.replace("Usage_Data_2024_CustomerId", "")
            
            # Try to find the application name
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
def load_data(customer, application):
    """Load and filter data for the selected customer and application."""
    data_files = []
    
    for filename in os.listdir(base_dir):
        if filename.startswith("Usage_Data_2024_CustomerId"):
            name_part = filename.replace("Usage_Data_2024_CustomerId", "")
            
            # Determine if this file matches the customer and application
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
            
            # Check if this file matches our filter criteria
            if (customer == "All" or current_customer == customer) and \
                (application == "All" or current_app == application):
                data_files.append(os.path.join(base_dir, filename))
    
    # Load and combine all matching data files
    all_data = []
    for file_path in data_files:
        try:
            with open(file_path, 'r') as f:
                file_data = json.load(f)
                if isinstance(file_data, list):
                    all_data.extend(file_data)
                else:
                    all_data.append(file_data)
        except Exception as e:
            st.error(f"Error loading {file_path}: {e}")
    
    # Convert to DataFrame if we have data
    if all_data:
        try:
            df = pd.json_normalize(all_data)
            return df
        except Exception as e:
            st.error(f"Error normalizing data: {e}")
            return pd.DataFrame()
    return pd.DataFrame()

@st.cache_data
def get_available_metrics(df):
    """Get numerical columns that can be used for distribution analysis."""
    if df.empty:
        return []
    return [col for col in df.columns if pd.api.types.is_numeric_dtype(df[col])]

# Get unique customers and applications
customers, applications = get_customers_and_applications()

# Add "All" option to both lists
customers = ["All"] + customers
applications = ["All"] + applications

# Create filters in the sidebar
st.sidebar.header("Data Filters")
selected_customer = st.sidebar.selectbox("Select Customer", customers)
selected_application = st.sidebar.selectbox("Select Application", applications)

# Load filtered data
with st.spinner("Loading data..."):
    filtered_data = load_data(selected_customer, selected_application)

# Display data summary
if not filtered_data.empty:
    st.subheader("Data Summary")
    st.write(f"Found {len(filtered_data)} records for the selected filters")
    
    # Get available metrics for distribution analysis
    metrics = get_available_metrics(filtered_data)
    
    if metrics:
        st.subheader("Metric Distribution")
        selected_metric = st.selectbox("Select a metric to visualize", metrics)
        
        # Create a Gaussian distribution plot
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Filter out NaN values
        metric_data = filtered_data[selected_metric].dropna()
        
        if len(metric_data) > 0:
            # Plot histogram with KDE
            sns.histplot(metric_data, kde=True, ax=ax)
            
            # Add a fitted normal distribution curve
            mu, sigma = metric_data.mean(), metric_data.std()
            x = np.linspace(metric_data.min(), metric_data.max(), 100)
            y = ((1 / (np.sqrt(2 * np.pi) * sigma)) * 
                    np.exp(-0.5 * ((x - mu) / sigma) ** 2))
            ax.plot(x, y * len(metric_data) * (metric_data.max() - metric_data.min()) / 10, 
                    'r--', linewidth=2)
            
            ax.set_title(f'Distribution of {selected_metric}')
            ax.set_xlabel(selected_metric)
            ax.set_ylabel('Frequency')
            
            # Add statistical information
            stats_text = (f"Mean: {mu:.2f}\n"
                            f"Std Dev: {sigma:.2f}\n"
                            f"Min: {metric_data.min():.2f}\n"
                            f"Max: {metric_data.max():.2f}")
            ax.text(0.95, 0.95, stats_text, transform=ax.transAxes, 
                    verticalalignment='top', horizontalalignment='right',
                    bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))
            
            st.pyplot(fig)
        else:
            st.warning(f"No valid data for {selected_metric}")
    else:
        st.warning("No numerical metrics found in the data")
else:
    st.warning("No data found for the selected customer and application")

# Show raw data option
if not filtered_data.empty:
    if st.checkbox("Show raw data"):
        st.write(filtered_data)