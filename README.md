# EMTP Osapiens Outlier
___

This project implements various machine learning methods for detecting outliers and anomalies in customer usage data from Osapiens applications. It provides a Streamlit web interface for visualizing and analyzing usage patterns across different applications using techniques like autoencoders, isolation forests, clustering, and SVM.

## 🚀 Quick Start: View the Streamlit App with Docker

If you only want to view and use the Streamlit app (no development setup required), you can use the pre-built Docker image by following these steps:

1. **Create a GitHub PAT** with `read:packages` scope:  
   https://github.com/settings/tokens

2. **Login to GHCR:**
   ```bash
   echo YOUR_GITHUB_PAT | docker login ghcr.io -u YOUR_GITHUB_USERNAME --password-stdin
   ```

3. **Pull the image:**
   ```bash
   docker pull ghcr.io/adrianhagen/emtp-osapiens-outlier:latest
   ```

4. **Run the container:**
   ```bash
   docker run -p 8501:8501 ghcr.io/adrianhagen/emtp-osapiens-outlier:latest
   ```

5. **Access the app** at: http://localhost:8501

___

## 🛠️ Development Setup

!As the data on which the program works is confidential to Osapiens this setup will not work
as acces to the data is prohibitedbut for the quick test run the Docker imiage guide will work for anybody.!

### 1. Environment Setup
- This repository uses [Poetry](https://python-poetry.org/) for dependency management.
- To install Poetry:
  - Using Homebrew: `brew install poetry`
  - Otherwise, follow the installation guide [here](https://python-poetry.org/docs/#installation)
- After installing Poetry, set up the local environment by running:
  ```sh
  poetry install
  ```
- To add new packages, use:
  ```sh
  poetry add package-name
  ```

### 2. Data Setup
- Download the demo data (`data/Data.zip`) and the prod data (`data/2024_prod_usage_data.zip`) from the following links:
  - [Demo-Data](https://osapiens1-my.sharepoint.com/:f:/g/personal/felix_koehler_osapiens_com/Ei5rFWOHreJIpsb04p9X6mUBEisjvp5e7lgVGsATWOFUoQ?e=5%3aJWfGpf&at=9)
  - [Prod-Data](https://osapiens1-my.sharepoint.com/:f:/g/personal/felix_koehler_osapiens_com/ElylXyEgutxJpoqEbBapJB0BrvQ63ZqyKtJfvv7ycFGQCw?xsdata=MDV8MDJ8YWRyaWFuLmhhZ2VuQHNhcC5jb218MTAwYjVhOTdlYzI0NDM0OGU4NGQwOGRkODMzYWFkMWF8NDJmNzY3NmNmNDU1NDIzYzgyZjZkYzJkOTk3OTFhZjd8MHwwfDYzODgxMTAxMDI0NTU1ODQzMnxVbmtub3dufFRXRnBiR1pzYjNkOGV5SkZiWEIwZVUxaGNHa2lPblJ5ZFdVc0lsWWlPaUl3TGpBdU1EQXdNQ0lzSWxBaU9pSlhhVzR6TWlJc0lrRk9Jam9pVFdGcGJDSXNJbGRVSWpveWZRPT18MHx8fA%3d%3d&sdata=Wmp3MjBSRGtmajJobllYUTlsVXI1eDgrWHhzVng5OFRQTFg0Q0ppSVRJZz0%3d)
- Place the downloaded folders inside the `/data` directory.
- Unzip the files, then preprocess the data (this may take a while):
  ```sh
  make run-preprocessor DATA_TYPE=demo # for demo data
  make run-preprocessor DATA_TYPE=prod # for prod data
  ```
- Your data folder should now contain the following files:
  ```
  /data/demo_customer_usage_data/all_demo_json_files
  /data/demo_data_grouped_by_app/all_demo_apps_as_csv_files
  /data/demo_data_stats/all_demo_apps_as_csv_files
  /data/prod_customer_usage_data/all_prod_json_files
  /data/prod_data_grouped_by_app/all_prod_apps_as_csv_files
  /data/prod_data_stats/all_prod_apps_as_csv_files
  ```
- You should also see a `db` folder which contains these files:
    ```
    db/demo_data.db
    db/prod_data.db
    ```
- Note that you can remove the `/data/demo_customer_usage_data/` and the `/data/prod_customer_usage_data/` directories if you like as they are not needed anywhere in the project.

### 3. Running the Streamlit App (Development)

To launch the Streamlit app for development and live editing, run:

```sh
make streamlit-app
```

Or directly with Poetry:

```sh
poetry run streamlit run streamlit/home.py
```

The app will be available at the URL printed in your terminal (streamlit typically uses http://localhost:8501).

### 4. Documentation

This project includes comprehensive documentation built with MkDocs. To view the documentation:

```sh
make documentation
```

This will automatically start the documentation server and open it in Chrome at http://localhost:8000/.

Alternatively, you can run the documentation server manually:

```sh
mkdocs serve
```

The documentation includes:
- **Project Overview**: Introduction and setup instructions
- **Streamlit App Guide**: Detailed walkthrough of all 7 application pages:
  - Home Page (data import and navigation)
  - Visualization Page (interactive charts and data exploration) 
  - Outlier Detection Page (anomaly detection with multiple methods)
  - Data Description Page (metrics and actions reference)
  - Deep Analysis Page (statistical distribution analysis)
  - Group Management Page (data organization)
  - Live Demo Page (real-time simulation)
- **User Personas**: Real-world usage scenarios with step-by-step user journeys
- **Visual Documentation**: Screenshots and diagrams for each feature

___

## 📊 Data
For a detailed explanation of the dataset structure, metrics, and data point types, please refer to the [Data Description PDF](./info_material/MTP25_Data_Description.pdf).

The dataset consists of usage and operational metrics collected from various components of the osapiens HUB platform. Each data point typically includes the following metrics:

- **ObjectSize**: Size of the object or data processed (e.g., code length, file size).
- **ExecutionTime**: Time taken to execute the operation.
- **CallCount**: Number of times the operation was called.
- **ObjectCount**: Number of objects affected or processed.

### Data Point Types

- **Script (execute)**: Metrics for dynamic scripts that define worker and integration behavior.
- **Worker / CustomWorker (execute)**: Metrics for asynchronous or scheduled code execution.
- **BO Create/Delete**: Operations on Business Objects, similar to database table entries.
- **Blob Create/Delete**: File storage operations in Blob Storage.
- **IntegrationIn/IntegrationOut**: Incoming and outgoing integrations with external systems.
- **Queue Create/Load**: Operations related to queueing data for processing.
- **Email Create**: Email creation events.
- **Application Edit**: Application update events (release counts).
- **Customer Edit**: Customer subscription or profile changes.
- **Mobile Sync**: Synchronization events from the osapiens mobile app.
- **Monitoring**: Monitoring message events.
- **Portal Execution**: Portal client logon attempts and errors.
- **User Session**: User login events.

___

## 🕵️‍♀️ Outlier Detection

The project provides several statistical and machine learning methods to detect outliers in the osapiens HUB usage data. Outlier detection can be performed via the Streamlit app, allowing you to select the method and tune its parameters interactively.

### Available Methods

- **Z-Score**: Flags data points that are a specified number of standard deviations away from the mean. Best for normally distributed data.
- **IQR (Interquartile Range)**: Identifies outliers outside the typical range between the 25th and 75th percentiles. Robust to non-normal data.
- **Centroid Distance**: Uses KMeans clustering to flag points farthest from their cluster centroid.
- **Isolation Forest**: An ensemble method that isolates anomalies by random partitioning.
- **SVM (Support Vector Machine)**: Uses a one-class SVM to separate outliers from normal data.
- **Autoencoder**: Trains a neural network to reconstruct normal data; high reconstruction error indicates outliers (multivariate).
- **Mahalanobis Distance**: Measures distance from the mean, accounting for correlations between variables (multivariate).
- **Intersection**: Flags only those data points identified as outliers by all selected methods, increasing robustness.  
  *This approach allows you to combine both univariate and multivariate methods, leveraging the strengths of each: you get the traceability of univariate methods (knowing which metric-action pair is responsible) and the holistic view of multivariate methods (capturing complex relationships). By requiring consensus across methods, intersection provides a more reliable and interpretable set of outliers—offering the best of both worlds.*

### Modes

Outlier detection is performed on the metrics and data point types described in the [Data Description](#data-description) section above.

- **Univariate Methods**: Analyze each metric-action pair independently (e.g., Z-Score, IQR, Centroid, Isolation Forest, SVM). These methods are fast and allow you to trace which metric-action pair (such as `CallCount` for `BO Create`) is responsible for an outlier.
- **Multivariate Methods**: Consider all metrics together for a given data point type (e.g., Autoencoder, Mahalanobis). These can capture complex relationships between metrics like `ObjectSize`, `ExecutionTime`, etc., but are less traceable to individual metrics.
- **Intersection**: Combines results from multiple methods, showing only data points flagged by all.  
  *This enables you to harness both the detailed traceability of univariate methods and the comprehensive detection power of multivariate methods, resulting in a robust and interpretable outlier set.*
