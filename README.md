# 🕵🍃 EMTP Osapiens Outlier Detection 🇷🇴🇩🇪
This is the EMTP Streamlit App to visualize the outlier detection.

## Project Setup

After cloning the project install the dependencies with:

```bash
poetry install --no-root
```


## Important Note: Working with Git LFS

This repository uses Git LFS (Large File Storage) to manage large files. If you do not have Git LFS set up, you may encounter issues when cloning the repository or accessing large files. To work with this repository without Git LFS:

1. Install Git LFS:
   ```bash
   brew install git-lfs  # For macOS
   git lfs install
   ```
2. If you cannot install Git LFS, you may see placeholder text files instead of the actual large files.
3. To avoid issues, ensure Git LFS is set up before cloning the repository:
```bash
git lfs clone <repository-url>
```

## Set Up the Database

To set up the database, simply unzip the two zip files in the `db` directory. This will create two databases, one for demo and one for prod data. Note that this zipping and the following way to create databases are just thought of as temporary solutions and will probably get replaced by calls to an external database.

Alternatively, the db files can be created by using the `data_to_db.py` script:
```bash
poetry run python data_to_db.py demo # For creating the demo db
poetry run python data_to_db.py prod # For creating the prod db
```
Make sure to set the paths in the script according to the type of data you want to create a database for (demo or prod).

## Run the streamlit app

After installing the dependencies, setting up Git LFS and the database run:

```bash
poetry run streamlit run home.py
```
