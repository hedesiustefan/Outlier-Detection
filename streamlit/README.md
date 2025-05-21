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

The .env.template file is pre-populated except for the password. If you do not have the password, please reach out to the group.

## Run the streamlit app

After installing the dependencies and setting up the database run:

```bash
poetry run streamlit run home.py
```

## Docker

To build and run the app in Docker:

```bash
# Build the Docker image
cd emtp-streamlit
     
docker build -t emtp-streamlit .

# Run the container (with .env file if needed)
docker run --env-file .env -p 8501:8501 emtp-streamlit
```

The app will be available at http://localhost:8501

If you need to override environment variables, edit the `.env` file before running the container.
