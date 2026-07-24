FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy requirements first (for caching)
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/

# Create data directory
RUN mkdir -p /app/data

# Expose port
EXPOSE 3001

# Run with gunicorn instead of the Flask dev server. --chdir puts src/ on
# the import path so `app:app` resolves the same way the bare `from config
# import Config` style imports in app.py already expect.
CMD ["gunicorn", "--bind", "0.0.0.0:3001", "--workers", "2", "--chdir", "src", "app:app"]
