# 🕵🍃 EMTP Osapiens Outlier Detection 🇷🇴🇩🇪
This is the EMTP Streamlit App to visualize the outlier detection.

## Project Setup

After cloning the project install the dependencies with:

```bash
poetry install --no-root
```

Create the .env file by copying the .env.template file:

```bash
cp .env.template .env
```

The .env.template file is pre-populated except for the password. If you do not have the password, please reach out to Adrian Hagen.

## Set Up the Database

To set up the database, simply unzip the two zip files in the `db` directory. This will create two databases, one for demo and one for prod data. Note that this zipping and the following way to create databases are just thought of as temporary solutions and will probably get replaced by calls to an external database.

Alternatively, the db files can be created by using the `data_to_db.py` script:
```bash
poetry run python data_to_db.py demo # For creating the demo db
poetry run python data_to_db.py prod # For creating the prod db
```
Make sure to set the paths in the script according to the type of data you want to create a database for (demo or prod).

## Run the streamlit app

After installing the dependencies and setting up the database run:

```bash
poetry run streamlit run home.py
```
