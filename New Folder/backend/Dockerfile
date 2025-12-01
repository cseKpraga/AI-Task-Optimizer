FROM python:3.11-slim

WORKDIR /app

# Install system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy backend sources
COPY . /app

RUN pip install --upgrade pip
RUN pip install -r requirements.txt

# Create data directory
RUN mkdir -p /app/data

EXPOSE 8000

CMD ["sh", "-c", "python scripts/init_db.py && uvicorn app:app --host 0.0.0.0 --port 8000"]
