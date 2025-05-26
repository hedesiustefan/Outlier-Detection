# Use official Python image
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH="/usr/local/bin:$PATH"

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

# Copy project files (excluding most of data dir)
COPY . /app/

# Install Poetry
RUN pip install poetry

# Install dependencies
RUN poetry lock --no-interaction --no-ansi && poetry config virtualenvs.create false && poetry install --no-interaction --no-ansi

# Expose Streamlit port
EXPOSE 8501

# Set Streamlit entrypoint (adjust path if needed)
CMD ["poetry", "run", "streamlit", "run", "streamlit/home.py"]
