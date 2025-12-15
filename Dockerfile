# Use Python 3.9 slim image for a smaller footprint
FROM python:3.9-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Install system dependencies required for audio processing and phonemizer
RUN apt-get update && apt-get install -y \
    espeak-ng \
    libsndfile1 \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first to leverage Docker cache
COPY requirements.lock requirements.txt ./

# Install Python dependencies
# We use requirements.lock for reproducibility, falling back to requirements.txt if needed
RUN pip install --upgrade pip && \
    pip install -r requirements.lock || pip install -r requirements.txt

# Download spaCy English model
RUN python -m spacy download en_core_web_sm

# Copy the rest of the application
COPY . .

# Expose the port the app runs on
EXPOSE 8080

# Command to run the application
CMD ["python", "web_interface.py"]
