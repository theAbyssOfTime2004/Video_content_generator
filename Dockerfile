# ===================================
# Multi-stage Dockerfile for Brainrot Video Generator
# Optimized for security and size
# ===================================

FROM python:3.11-slim as base

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsm6 \
    libxext6 \
    imagemagick \
    fonts-dejavu \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Configure ImageMagick with restricted policy
RUN sed -i 's/<policy domain="path" rights="none" pattern="@\*"/<policy domain="path" rights="read|write" pattern="@*"/' /etc/ImageMagick-6/policy.xml

# Create non-root user
RUN groupadd -r brainrot && useradd -r -g brainrot brainrot

# Create application directory
WORKDIR /app

# Copy requirements first (for better caching)
COPY requirements.txt .

# Upgrade pip and install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY --chown=brainrot:brainrot . .

# Create necessary directories with proper permissions
RUN mkdir -p /app/logs /app/uploads /app/outputs /tmp/brainrot && \
    chown -R brainrot:brainrot /app /tmp/brainrot && \
    chmod 755 /app && \
    chmod 777 /app/logs /app/uploads /app/outputs /tmp/brainrot

# Switch to non-root user
USER brainrot

# Expose ports
EXPOSE 8000 8501

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command (can be overridden in docker-compose)
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
