# 🕵🍃 EMTP Osapiens Outlier Detection 🇷🇴🇩🇪
This is the EMTP Streamlit App to visualize the outlier detection.

## Project Setup

After cloning the project install the dependencies with:

```bash
poetry install
```


## Important Note: Working Without Git LFS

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

To set up the database, create a folder `db` in the repository and run the `data_to_db.py` script by executing the following command in your terminal:

```bash
python data_to_db.py
```
After executing this command, a SQLite database will be created containing the necessary data.

## Run the streamlit app

After installing the dependencies, setting up Git LFS and the database run:

```bash
streamlit run Home.py
```
