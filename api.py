"""
FastAPI Application - Brainrot Video Generator API
Provides REST API endpoints for video generation and management
"""
import os
import uuid
from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, File, UploadFile, Depends, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from prometheus_fastapi_instrumentator import Instrumentator

from config import settings, Constants
from database import get_db, Video, VideoStatus, VideoCreate, VideoResponse, VideoList, TaskStatus, init_db
from services import SubtitleService
from celery_app import celery_app, process_video_task
from utils.logger import get_logger
from utils.validation import validate_pdf, sanitize_filename
from utils.exceptions import BrainrotException
from utils.storage import get_storage_client

logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Brainrot Video Generator API",
    description="API for generating viral-style brainrot videos from PDF content",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add Prometheus monitoring
Instrumentator().instrument(app).expose(app)


# ===================================
# STARTUP & SHUTDOWN EVENTS
# ===================================

@app.on_event("startup")
async def startup_event():
    """Initialize database and services on startup"""
    logger.info("Starting API application...")
    try:
        init_db()
        logger.info("Database initialized")

        # Create necessary directories
        os.makedirs(Constants.TEMP_DIR, exist_ok=True)
        os.makedirs(Constants.UPLOAD_DIR, exist_ok=True)
        os.makedirs(Constants.OUTPUT_DIR, exist_ok=True)

        logger.info("API application started successfully")
    except Exception as e:
        logger.error(f"Startup failed: {e}", exc_info=True)
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down API application...")


# ===================================
# HEALTH & STATUS ENDPOINTS
# ===================================

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "Brainrot Video Generator API",
        "version": "2.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Comprehensive health check"""
    try:
        # Check database
        db = next(get_db())
        db.execute("SELECT 1")
        db_status = "healthy"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "unhealthy"

    # Check Celery
    try:
        celery_inspect = celery_app.control.inspect()
        celery_workers = celery_inspect.active()
        celery_status = "healthy" if celery_workers else "no_workers"
    except Exception as e:
        logger.error(f"Celery health check failed: {e}")
        celery_status = "unhealthy"

    # Check storage
    try:
        storage = get_storage_client()
        storage_status = "healthy"
    except Exception as e:
        logger.error(f"Storage health check failed: {e}")
        storage_status = "unhealthy"

    overall_status = "healthy" if all(
        s == "healthy" for s in [db_status, celery_status, storage_status]
    ) else "degraded"

    return {
        "status": overall_status,
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "database": db_status,
            "celery": celery_status,
            "storage": storage_status,
        }
    }


@app.head("/status")
async def head_status():
    """Status endpoint for uptime checks"""
    return {}


@app.get("/status")
async def get_status():
    """API status"""
    return {"status": "API is running"}


# ===================================
# VIDEO GENERATION ENDPOINTS
# ===================================

@app.post("/videos/", response_model=VideoResponse, status_code=201)
async def create_video(
    pdf: UploadFile = File(...),
    user_id: Optional[str] = None,
    video_duration: int = 50,
    playback_speed: float = 1.5,
    max_pdf_pages: int = 10,
    db: Session = Depends(get_db)
):
    """
    Create a new video generation job

    - **pdf**: PDF file to process
    - **user_id**: Optional user identifier
    - **video_duration**: Video duration in seconds (10-300)
    - **playback_speed**: Audio playback speed (0.5-2.0)
    - **max_pdf_pages**: Maximum PDF pages to process (1-100)
    """
    try:
        logger.info(f"Received video creation request: {pdf.filename}")

        # Validate inputs
        if video_duration < 10 or video_duration > 300:
            raise HTTPException(400, "Video duration must be between 10-300 seconds")

        if playback_speed < 0.5 or playback_speed > 2.0:
            raise HTTPException(400, "Playback speed must be between 0.5-2.0")

        if max_pdf_pages < 1 or max_pdf_pages > 100:
            raise HTTPException(400, "Max PDF pages must be between 1-100")

        # Sanitize filename
        safe_filename = sanitize_filename(pdf.filename)

        # Save uploaded PDF temporarily
        pdf_id = str(uuid.uuid4())
        pdf_path = os.path.join(Constants.UPLOAD_DIR, f"{pdf_id}.pdf")

        with open(pdf_path, "wb") as f:
            content = await pdf.read()
            f.write(content)

        # Validate PDF
        validate_pdf(pdf_path)

        # Create database record
        video = Video(
            user_id=user_id,
            pdf_name=safe_filename,
            pdf_size_bytes=len(content),
            video_duration=video_duration,
            playback_speed=playback_speed,
            max_pdf_pages=max_pdf_pages,
            status=VideoStatus.PENDING,
        )

        db.add(video)
        db.commit()
        db.refresh(video)

        logger.info(f"Created video record: {video.id}")

        # Start async processing task
        task = process_video_task.delay(
            video.id,
            pdf_path,
            safe_filename,
            max_pdf_pages,
            video_duration,
            playback_speed
        )

        # Update with task ID
        video.celery_task_id = task.id
        db.commit()

        logger.info(f"Started processing task: {task.id}")

        return video

    except HTTPException:
        raise
    except BrainrotException as e:
        logger.error(f"Brainrot error: {e}")
        raise HTTPException(500, str(e))
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        raise HTTPException(500, f"Internal server error: {str(e)}")


@app.get("/videos/", response_model=VideoList)
async def list_videos(
    skip: int = 0,
    limit: int = 100,
    status: Optional[VideoStatus] = None,
    user_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List all videos with optional filtering"""
    try:
        query = db.query(Video).filter(Video.is_deleted == False)

        if status:
            query = query.filter(Video.status == status)

        if user_id:
            query = query.filter(Video.user_id == user_id)

        total = query.count()
        videos = query.order_by(Video.created_at.desc()).offset(skip).limit(limit).all()

        return VideoList(total=total, videos=videos)

    except Exception as e:
        logger.error(f"Error listing videos: {e}")
        raise HTTPException(500, str(e))


@app.get("/videos/{video_id}", response_model=VideoResponse)
async def get_video(video_id: str, db: Session = Depends(get_db)):
    """Get video details by ID"""
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(404, "Video not found")

    return video


@app.delete("/videos/{video_id}")
async def delete_video(video_id: str, db: Session = Depends(get_db)):
    """Soft delete a video"""
    video = db.query(Video).filter(Video.id == video_id).first()

    if not video:
        raise HTTPException(404, "Video not found")

    video.is_deleted = True
    db.commit()

    return {"message": "Video deleted successfully"}


# ===================================
# TASK STATUS ENDPOINTS
# ===================================

@app.get("/tasks/{task_id}", response_model=TaskStatus)
async def get_task_status(task_id: str):
    """Get Celery task status"""
    try:
        task = celery_app.AsyncResult(task_id)

        response = TaskStatus(
            task_id=task_id,
            status=task.state,
        )

        if task.state == "PENDING":
            response.current_step = "Waiting to start"
            response.progress = 0
        elif task.state == "PROCESSING":
            info = task.info or {}
            response.current_step = info.get("current_step", "Processing")
            response.progress = info.get("progress", 0)
        elif task.state == "SUCCESS":
            response.result = task.result
            response.progress = 100
        elif task.state == "FAILURE":
            response.error = str(task.result)
            response.progress = 0

        return response

    except Exception as e:
        logger.error(f"Error getting task status: {e}")
        raise HTTPException(500, str(e))


# ===================================
# LEGACY SUBTITLE ENDPOINT (DEPRECATED)
# ===================================

@app.post("/add_subtitles/", deprecated=True)
async def add_subtitles_legacy(
    video: UploadFile = File(...),
    subtitle: UploadFile = File(...),
    audio: UploadFile = File(...)
):
    """
    Legacy endpoint for adding subtitles to video
    DEPRECATED: Use new async video generation endpoint instead
    """
    try:
        logger.warning("Using deprecated /add_subtitles/ endpoint")

        # Save uploaded files
        video_id = str(uuid.uuid4())
        video_path = os.path.join(Constants.TEMP_DIR, f"{video_id}_{video.filename}")
        subtitle_path = os.path.join(Constants.TEMP_DIR, f"{video_id}_{subtitle.filename}")
        audio_path = os.path.join(Constants.TEMP_DIR, f"{video_id}_{audio.filename}")
        output_path = os.path.join(Constants.OUTPUT_DIR, f"output_{video_id}.mp4")

        # Save files
        with open(video_path, "wb") as f:
            f.write(await video.read())

        with open(subtitle_path, "wb") as f:
            f.write(await subtitle.read())

        with open(audio_path, "wb") as f:
            f.write(await audio.read())

        # Process subtitles
        subtitle_service = SubtitleService()
        subtitle_service.add_subtitles_to_video(
            video_path,
            subtitle_path,
            audio_path,
            output_path
        )

        # Return file
        return FileResponse(
            output_path,
            media_type="video/mp4",
            filename=f"output_{video.filename}"
        )

    except Exception as e:
        logger.error(f"Error in legacy endpoint: {e}", exc_info=True)
        raise HTTPException(500, str(e))


# ===================================
# ERROR HANDLERS
# ===================================

@app.exception_handler(BrainrotException)
async def brainrot_exception_handler(request, exc: BrainrotException):
    """Handle custom Brainrot exceptions"""
    logger.error(f"Brainrot error: {exc}")
    return JSONResponse(
        status_code=400,
        content={
            "error": exc.message,
            "details": exc.details
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.error(f"Unexpected error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": str(exc) if settings and settings.debug else "An error occurred"
        }
    )


if __name__ == "__main__":
    import uvicorn

    port = settings.api_port if settings else 8000
    host = settings.api_host if settings else "0.0.0.0"

    logger.info(f"Starting API server on {host}:{port}")

    uvicorn.run(
        "api:app",
        host=host,
        port=port,
        reload=settings.debug if settings else True,
        log_level=settings.log_level.lower() if settings else "info"
    )
