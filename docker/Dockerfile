# Dockerfile for Agentic Calendar RAG System

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create data directory if it doesn't exist
RUN mkdir -p /data/docs

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV DOCS_PATH=/data/docs
ENV GOOGLE_CREDENTIALS_PATH=/app/credentials.json

# Expose port (if needed for future web interface)
EXPOSE 8000

# Run the application
CMD ["python", "app/main.py"]


