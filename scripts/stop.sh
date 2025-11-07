#!/bin/bash
# ===================================
# Stop script for Brainrot Video Generator
# ===================================

echo "🛑 Stopping Brainrot Video Generator..."

docker-compose down

echo "✅ All services stopped"
echo ""
echo "💡 To remove all data volumes, run:"
echo "   docker-compose down -v"
