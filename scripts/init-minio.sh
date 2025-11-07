#!/bin/bash
# ===================================
# Initialize MinIO bucket
# ===================================

echo "🪣 Initializing MinIO bucket..."

# Wait for MinIO to be ready
sleep 5

# Install MinIO client if not present
if ! command -v mc &> /dev/null; then
    echo "📥 Installing MinIO client..."
    wget https://dl.min.io/client/mc/release/linux-amd64/mc -O /usr/local/bin/mc
    chmod +x /usr/local/bin/mc
fi

# Configure MinIO client
mc alias set myminio http://localhost:9000 minioadmin minioadmin123

# Create bucket
mc mb myminio/brainrot-videos --ignore-existing

# Set bucket policy to public (for development)
mc anonymous set download myminio/brainrot-videos

echo "✅ MinIO bucket 'brainrot-videos' created"
