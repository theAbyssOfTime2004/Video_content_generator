# 🎬 Brainrot Video Generator v2.0

> Transform PDF documents into viral "brainrot" style videos with AI-powered text transformation, automatic narration, and subtitles.

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28-red.svg)](https://streamlit.io/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## ✨ What's New in v2.0

- **🆓 100% FREE Infrastructure** - Self-hosted with Docker Compose (PostgreSQL, Redis, MinIO, Prometheus, Grafana)
- **⚡ Async Processing** - Celery-based task queue for background video generation
- **📊 Real-time Progress Tracking** - Live progress updates in the UI
- **🎨 Modern UI** - Redesigned Streamlit interface with customization options
- **🔒 Enhanced Security** - Non-root Docker containers, input validation, sanitization
- **📈 Monitoring & Metrics** - Prometheus + Grafana dashboards
- **🏗️ Clean Architecture** - Service-based design with OOP, type hints, comprehensive error handling
- **💾 Persistent Storage** - MinIO S3-compatible object storage
- **🔄 Better Scalability** - Horizontal scaling support with load balancing

---

## 📋 Table of Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Prerequisites](#-prerequisites)
- [Quick Start](#-quick-start)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [API Documentation](#-api-documentation)
- [Monitoring](#-monitoring)
- [Development](#-development)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)

---

## 🚀 Features

### Core Features
- **📄 PDF Processing** - Extract and process text from PDF files (up to 50 pages)
- **🤖 AI Text Transformation** - Convert content to viral "brainrot" style using Groq LLM (Llama 3 70B)
- **🗣️ Text-to-Speech** - Generate natural-sounding audio with Google TTS (adjustable speed)
- **🎥 Video Downloads** - Fetch random background videos from YouTube playlists
- **📝 Auto-Subtitles** - Generate accurate subtitles using OpenAI Whisper
- **🎬 Video Composition** - Combine video, audio, and subtitles into final output

### Technical Features
- **Async Task Processing** - Non-blocking video generation with Celery
- **Database Tracking** - PostgreSQL for video history and metadata
- **Object Storage** - MinIO for scalable file storage
- **Caching** - Redis for improved performance
- **API-First Design** - RESTful API with FastAPI
- **Monitoring** - Prometheus metrics + Grafana dashboards
- **Containerization** - Full Docker Compose stack

---

## 🏗️ Architecture

```
┌─────────────────┐
│  Streamlit UI   │  ← User Interface
└────────┬────────┘
         │
         ↓
┌─────────────────┐
│   FastAPI API   │  ← REST API + Websockets
└────────┬────────┘
         │
         ↓
┌─────────────────┐
│  Celery Worker  │  ← Async Task Processing
└────────┬────────┘
         │
    ┌────┴─────┬──────────┬──────────┐
    ↓          ↓          ↓          ↓
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│ PDF    │ │ LLM    │ │ TTS    │ │ Video  │
│Service │ │Service │ │Service │ │Service │
└────────┘ └────────┘ └────────┘ └────────┘
         │
    ┌────┴─────┬──────────┬──────────┐
    ↓          ↓          ↓          ↓
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│Postgres│ │ Redis  │ │ MinIO  │ │External│
│   DB   │ │ Cache  │ │Storage │ │  APIs  │
└────────┘ └────────┘ └────────┘ └────────┘
```

### Services

| Service | Purpose | Port | FREE? |
|---------|---------|------|-------|
| **Streamlit** | Web UI | 8501 | ✅ |
| **FastAPI** | REST API | 8000 | ✅ |
| **PostgreSQL** | Database | 5432 | ✅ |
| **Redis** | Cache + Queue | 6379 | ✅ |
| **MinIO** | Object Storage | 9000/9001 | ✅ |
| **Celery Worker** | Async Tasks | - | ✅ |
| **Flower** | Celery Monitor | 5555 | ✅ |
| **Prometheus** | Metrics | 9090 | ✅ |
| **Grafana** | Dashboards | 3000 | ✅ |

**Total Monthly Cost: $0** 🎉

---

## 📦 Prerequisites

- **Docker** (20.10+) and **Docker Compose** (2.0+)
- **4GB+ RAM** recommended
- **10GB+ Disk Space**
- **Groq API Key** (FREE at [console.groq.com](https://console.groq.com))
- **YouTube Playlist URL** (optional, default provided)

---

## 🚀 Quick Start

### 1. Clone Repository

```bash
git clone <repository-url>
cd Video_content_generator
```

### 2. Configure Environment

```bash
# Copy example env file
cp .env.example .env

# Edit .env with your settings
nano .env  # or use your preferred editor
```

**Required Settings:**
- `GROQ_API_KEY` - Get FREE key at https://console.groq.com
- `YOUTUBE_PLAYLIST_URL` - (Optional) Your YouTube playlist URL

### 3. Start All Services

```bash
# Make scripts executable
chmod +x scripts/*.sh

# Start everything
./scripts/start.sh
```

This will:
- Build Docker images
- Start all services
- Initialize databases
- Create MinIO bucket
- Check health

### 4. Access Applications

- **🎨 Web UI**: http://localhost:8501
- **📚 API Docs**: http://localhost:8000/docs
- **🪣 MinIO Console**: http://localhost:9001 (minioadmin/minioadmin123)
- **🌸 Flower (Celery)**: http://localhost:5555
- **📊 Grafana**: http://localhost:3000 (admin/admin123)
- **📈 Prometheus**: http://localhost:9090

---

## ⚙️ Configuration

### Environment Variables

Edit `.env` file:

```bash
# API Keys
GROQ_API_KEY=your_groq_api_key_here

# YouTube
YOUTUBE_PLAYLIST_URL=https://www.youtube.com/playlist?list=YOUR_PLAYLIST_ID

# Application Settings
MAX_PDF_PAGES=10                # Max pages to process
DEFAULT_VIDEO_DURATION=50       # Video length in seconds
DEFAULT_PLAYBACK_SPEED=1.5      # Audio speed multiplier
WHISPER_MODEL_SIZE=base         # tiny/base/small/medium/large
MAX_UPLOAD_SIZE_MB=50           # Max PDF upload size

# Database (default values work with Docker Compose)
DATABASE_URL=postgresql://brainrot:brainrot123@postgres:5432/brainrot_db

# Redis
REDIS_URL=redis://redis:6379/0

# MinIO
MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin123

# Logging
LOG_LEVEL=INFO                  # DEBUG/INFO/WARNING/ERROR
LOG_FORMAT=json                 # json/text

# Environment
ENVIRONMENT=development         # development/production
DEBUG=true
```

---

## 💻 Usage

### Web Interface (Recommended)

1. Open http://localhost:8501
2. Configure settings in sidebar:
   - Video duration
   - Audio playback speed
   - Max PDF pages
3. Upload PDF file
4. Click "Generate Video"
5. Monitor progress in real-time
6. Download completed video

### API (Advanced)

#### Create Video

```bash
curl -X POST http://localhost:8000/videos/ \
  -F "pdf=@document.pdf" \
  -F "video_duration=60" \
  -F "playback_speed=1.5" \
  -F "max_pdf_pages=10"
```

Response:
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "status": "pending",
  "celery_task_id": "abc123...",
  "created_at": "2024-01-01T12:00:00"
}
```

#### Check Task Status

```bash
curl http://localhost:8000/tasks/{task_id}
```

Response:
```json
{
  "task_id": "abc123...",
  "status": "PROCESSING",
  "progress": 65,
  "current_step": "Generating subtitles"
}
```

#### Get Video Details

```bash
curl http://localhost:8000/videos/{video_id}
```

---

## 📚 API Documentation

Full API documentation available at:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Main Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/videos/` | Create new video |
| GET | `/videos/` | List all videos |
| GET | `/videos/{id}` | Get video details |
| DELETE | `/videos/{id}` | Delete video |
| GET | `/tasks/{task_id}` | Get task status |
| GET | `/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

---

## 📊 Monitoring

### Prometheus Metrics

Access at http://localhost:9090

Available metrics:
- API request rates
- Response times
- Task queue length
- Worker status
- Error rates

### Grafana Dashboards

Access at http://localhost:3000 (admin/admin123)

Pre-configured dashboards for:
- API performance
- Task processing
- System resources
- Error tracking

---

## 🛠️ Development

### Local Development (Without Docker)

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start services locally
./scripts/dev.sh
```

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-cov

# Run tests
pytest

# With coverage
pytest --cov=. --cov-report=html
```

### Project Structure

```
Video_content_generator/
├── api.py                 # FastAPI application
├── app.py                 # Streamlit frontend
├── config.py              # Configuration management
├── requirements.txt       # Python dependencies
├── Dockerfile            # Docker image definition
├── docker-compose.yml    # Multi-container setup
├── services/             # Service modules
│   ├── pdf_service.py
│   ├── llm_service.py
│   ├── tts_service.py
│   ├── video_service.py
│   └── subtitle_service.py
├── utils/                # Utility modules
│   ├── logger.py
│   ├── validation.py
│   ├── exceptions.py
│   └── storage.py
├── database/             # Database models
│   ├── models.py
│   ├── schemas.py
│   └── database.py
├── celery_app/           # Celery tasks
│   ├── celery_config.py
│   └── tasks.py
├── scripts/              # Helper scripts
│   ├── start.sh
│   ├── stop.sh
│   ├── dev.sh
│   └── init-minio.sh
├── monitoring/           # Monitoring configs
│   ├── prometheus.yml
│   └── grafana/
└── tests/                # Test files
    ├── unit/
    └── integration/
```

---

## 🐛 Troubleshooting

### Common Issues

#### 1. API Key Error
```
Error: GROQ_API_KEY not found
```
**Solution**: Edit `.env` and add your Groq API key

#### 2. Docker Build Fails
```
Error: Cannot connect to Docker daemon
```
**Solution**: Start Docker Desktop first

#### 3. Services Not Starting
```bash
# Check service logs
docker-compose logs -f

# Restart specific service
docker-compose restart api
```

#### 4. MinIO Bucket Not Created
```bash
# Run initialization script
./scripts/init-minio.sh
```

#### 5. Celery Worker Not Processing
```bash
# Check Celery logs
docker-compose logs celery-worker

# Restart worker
docker-compose restart celery-worker
```

### Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api
docker-compose logs -f celery-worker

# Application logs
tail -f logs/app.log
tail -f logs/errors.log
```

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

---

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

---

## 🙏 Acknowledgments

Built with these amazing technologies:

- **[FastAPI](https://fastapi.tiangolo.com/)** - Modern Python web framework
- **[Streamlit](https://streamlit.io/)** - Interactive web UI
- **[Groq](https://groq.com/)** - Ultra-fast LLM inference
- **[OpenAI Whisper](https://github.com/openai/whisper)** - Speech-to-text
- **[MoviePy](https://zulko.github.io/moviepy/)** - Video editing
- **[Celery](https://docs.celeryq.dev/)** - Distributed task queue
- **[MinIO](https://min.io/)** - S3-compatible object storage
- **[PostgreSQL](https://www.postgresql.org/)** - Relational database
- **[Redis](https://redis.io/)** - In-memory data store
- **[Prometheus](https://prometheus.io/)** - Monitoring system
- **[Grafana](https://grafana.com/)** - Analytics platform

---

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/your-repo/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-repo/discussions)
- **Email**: your-email@example.com

---

Made with ❤️ by [Your Name]
