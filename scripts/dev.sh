#!/bin/bash
# ===================================
# Development mode script
# Runs services locally without Docker
# ===================================

set -e

echo "🔧 Starting in development mode..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found!"
    cp .env.example .env
    echo "✅ Created .env from .env.example"
    echo "Please edit .env with your settings"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Start services in background
echo "🚀 Starting services..."

# Start Redis (assuming it's installed locally)
if command -v redis-server &> /dev/null; then
    echo "Starting Redis..."
    redis-server --daemonize yes
fi

# Start Celery worker
echo "Starting Celery worker..."
celery -A celery_app.celery_config worker --loglevel=info &
CELERY_PID=$!

# Start API
echo "Starting FastAPI..."
uvicorn api:app --reload --port 8000 &
API_PID=$!

# Wait a bit for API to start
sleep 3

# Start Streamlit
echo "Starting Streamlit..."
streamlit run app.py --server.port 8501

# Cleanup on exit
trap "kill $CELERY_PID $API_PID 2>/dev/null" EXIT
