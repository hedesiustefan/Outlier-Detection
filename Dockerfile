# Build stage
FROM python:3.12-slim AS builder

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install system dependencies for building
RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install poetry

# Set work directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml poetry.lock ./
COPY src/ ./src/

# Install dependencies and build wheels
RUN poetry config virtualenvs.create false && \
    poetry install --only=main --no-interaction --no-ansi

# Runtime stage
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH="/usr/local/bin:$PATH"

# Set work directory
WORKDIR /app

# Copy only the installed packages from builder stage
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy only necessary application files
COPY streamlit/ ./streamlit/
COPY src/ ./src/
COPY data/demo_data_stats/ ./data/demo_data_stats/
COPY data/prod_data_stats/ ./data/prod_data_stats/
COPY db/ ./db/
COPY models/ ./models/

# Expose Streamlit port
EXPOSE 8501

# Set Streamlit entrypoint
CMD ["streamlit", "run", "streamlit/home.py"]
