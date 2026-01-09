FROM python:3.11-slim

WORKDIR /app

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

# Copy requirements
COPY requirements.txt .

# Install Python dependencies (lightweight, SQLite + django-q2)
RUN pip install --no-cache-dir -r requirements.txt && \
    pip uninstall psycopg2-binary redis -y || true

# Copy application
COPY . .

# Create necessary directories
RUN mkdir -p logs && \
    mkdir -p db_data && \
    mkdir -p staticfiles

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/admin/login/', timeout=5)" || exit 1

# Default to development server
# Override with 'command:' in docker-compose for different services
CMD python manage.py migrate && \
    python manage.py runserver 0.0.0.0:8000
