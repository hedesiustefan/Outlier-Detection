# EMTP Osapiens Outlier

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

Access the app at: http://localhost:8501

---

## 🛠️ Development Setup

If you want to develop and experiment follow these steps:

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

The app will be available at the URL printed in your terminal (typically http://localhost:8501).

---

Feel free to commit any experiments you do as long as they do not interfere with others.
