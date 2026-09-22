# Contract Compliance Auditor — container image
#
# Serves the Flask web UI via gunicorn. Defaults to DEMO_MODE=1 so the image
# runs with zero credentials (ideal for a public demo). To run against a live
# Amazon Bedrock model, set DEMO_MODE=0 and provide AWS credentials
# (e.g. -e AWS_ACCESS_KEY_ID=... -e AWS_SECRET_ACCESS_KEY=... -e AWS_REGION=...).

FROM python:3.11-slim

# Keep Python lean and unbuffered for container logs.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    DEMO_MODE=1

WORKDIR /app

# Install dependencies first for better layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code.
COPY . .

# Run as a non-root user.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 5000

# gunicorn serves the Flask `app` object in web/server.py.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "120", "web.server:app"]
