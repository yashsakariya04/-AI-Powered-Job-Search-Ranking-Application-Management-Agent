# ============================================================
# AI Job Search Agent — Backend Dockerfile
# Python 3.11 slim base for minimal image size
# ============================================================

FROM python:3.11-slim

# Prevent Python from writing .pyc files and buffer stdout
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# System dependencies for PDF parsing (pdfminer, poppler) and HTTP
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

# Install Python dependencies first (layer cache optimization)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY app/ ./app/

# Create directories that will be populated via volume mounts
RUN mkdir -p /app/config /app/resumes /app/logs

# Ownership
RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Health-check endpoint (defined in app/main.py)
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--log-level", "info"]
