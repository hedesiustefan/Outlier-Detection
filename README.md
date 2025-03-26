# EMTP Data Science Experiments

Repository for exploring data and experimenting with models and approaches. Feel free to commit any experiments you do as long as they do not interfere with others.

## Setup

### Environment
- This repository uses [Poetry](https://python-poetry.org/) for dependency management.
- To install Poetry:
  - Using Homebrew: `brew install poetry`
  - Otherwise, follow the installation guide [here](https://python-poetry.org/)
- After installing Poetry, set up the local environment by running:
  
  ```sh
  poetry install
  poetry run pre-commit install 
  ```
- To add new packages, use:
  
  ```sh
  poetry add package-name
  ```

### Data
- The data can be obtained by following this [link](https://osapiens1-my.sharepoint.com/personal/felix_koehler_osapiens_com/_layouts/15/onedrive.aspx?id=%2Fpersonal%2Ffelix%5Fkoehler%5Fosapiens%5Fcom%2FDocuments%2FData%2DScience%2FUniProject%2FSS25&ga=1)
- Download the Data folder from the link, place it inside the local `/data` directory, and rename it to `/customer_usage_data`
- The structure of the project with respect to the data folder should now look like:
  
  ```
  /data/customer_usage_data/all_jsonfiles
  ```

---

## Contributing

To contribute to this repository, please ensure the following:

1. **Strip Jupyter Notebook Outputs**  
   Before committing changes, strip the outputs of your Jupyter notebooks. You can do this by running the following command:

   ```sh
   make strip-notebooks
   ```
2. **Pre-Commit Hook**
  If you accidentally commit notebooks with outputs, the pre-commit configuration will automatically strip the outputs for you.
  After this, you will need to stage and commit the changes again.