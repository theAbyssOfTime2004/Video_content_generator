#!/bin/bash
# ===================================
# Startup script for Brainrot Video Generator
# ===================================

set -e

echo "🚀 Starting Brainrot Video Generator..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found! Copying from .env.example..."
    cp .env.example .env
    echo "✅ Please edit .env with your API keys and settings"
    exit 1
fi

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Check if docker-compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose is not installed. Please install it first."
    exit 1
fi

# Build and start services
echo "🔨 Building Docker images..."
docker-compose build

echo "🚀 Starting all services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check service health
echo "🏥 Checking service health..."

# Check API
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ API is healthy"
else
    echo "⚠️  API is not responding yet"
fi

# Check Streamlit
if curl -f http://localhost:8501 > /dev/null 2>&1; then
    echo "✅ Streamlit is running"
else
    echo "⚠️  Streamlit is not responding yet"
fi

echo ""
echo "======================================"
echo "🎉 Brainrot Video Generator is running!"
echo "======================================"
echo ""
echo "📊 Services:"
echo "  - Streamlit UI:      http://localhost:8501"
echo "  - API Docs:          http://localhost:8000/docs"
echo "  - MinIO Console:     http://localhost:9001 (minioadmin/minioadmin123)"
echo "  - Flower (Celery):   http://localhost:5555"
echo "  - Grafana:           http://localhost:3000 (admin/admin123)"
echo "  - Prometheus:        http://localhost:9090"
echo ""
echo "📝 Logs:"
echo "  docker-compose logs -f"
echo ""
echo "🛑 Stop:"
echo "  docker-compose down"
echo ""
