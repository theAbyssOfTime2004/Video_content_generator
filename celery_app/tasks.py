"""
Celery tasks for async video processing
"""
import os
import time
from datetime import datetime
from celery import Task
from .celery_config import celery_app
from database.database import SessionLocal
from database.models import Video, VideoStatus
from services import PDFService, LLMService, TTSService, VideoService, SubtitleService
from utils.logger import get_logger
from utils.storage import get_storage_client
from utils.exceptions import BrainrotException

logger = get_logger(__name__)


class VideoProcessingTask(Task):
    """Custom task base class with error handling"""

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Handle task failure"""
        logger.error(f"Task {task_id} failed: {exc}")

        video_id = args[0] if args else None
        if video_id:
            db = SessionLocal()
            try:
                video = db.query(Video).filter(Video.id == video_id).first()
                if video:
                    video.status = VideoStatus.FAILED
                    video.error_message = str(exc)
                    video.completed_at = datetime.utcnow()
                    db.commit()
            except Exception as e:
                logger.error(f"Failed to update video status: {e}")
            finally:
                db.close()


@celery_app.task(base=VideoProcessingTask, bind=True, name="process_video")
def process_video_task(
    self,
    video_id: str,
    pdf_path: str,
    pdf_name: str,
    max_pages: int = 10,
    video_duration: int = 50,
    playback_speed: float = 1.5
):
    """
    Main video processing task (runs asynchronously)

    Args:
        self: Task instance (bound)
        video_id: Database video record ID
        pdf_path: Path to uploaded PDF file
        pdf_name: Original PDF filename
        max_pages: Maximum PDF pages to process
        video_duration: Video duration in seconds
        playback_speed: Audio playback speed multiplier

    Returns:
        Dict with processing results
    """
    logger.info(f"Starting video processing task: {video_id}")

    db = SessionLocal()
    storage = get_storage_client()
    start_time = time.time()

    try:
        # Get video record
        video = db.query(Video).filter(Video.id == video_id).first()
        if not video:
            raise Exception(f"Video record not found: {video_id}")

        # Update status
        video.status = VideoStatus.PROCESSING
        video.started_at = datetime.utcnow()
        video.celery_task_id = self.request.id
        db.commit()

        # Update task state
        self.update_state(
            state="PROCESSING",
            meta={"current_step": "Extracting PDF text", "progress": 10}
        )

        # ===================================
        # STEP 1: Extract PDF text
        # ===================================
        logger.info("Step 1: Extracting PDF text")
        step_start = time.time()

        pdf_service = PDFService(max_pages=max_pages)
        text = pdf_service.process_pdf(pdf_path, preprocess=True, max_pages=max_pages)

        video.pdf_extraction_time = time.time() - step_start
        db.commit()

        # ===================================
        # STEP 2: Transform to brainrot text
        # ===================================
        self.update_state(
            state="PROCESSING",
            meta={"current_step": "Transforming text to brainrot style", "progress": 25}
        )

        logger.info("Step 2: Transforming text to brainrot")
        step_start = time.time()

        llm_service = LLMService()
        brainrot_text = llm_service.generate_brainrot_text(text)

        video.brainrot_text = brainrot_text
        video.brainrot_text_length = len(brainrot_text)
        video.llm_generation_time = time.time() - step_start
        db.commit()

        # ===================================
        # STEP 3: Generate audio from text
        # ===================================
        self.update_state(
            state="PROCESSING",
            meta={"current_step": "Generating audio", "progress": 40}
        )

        logger.info("Step 3: Generating audio")
        step_start = time.time()

        tts_service = TTSService(default_speed=playback_speed)
        audio_path = f"/tmp/audio_{video_id}.mp3"
        tts_service.text_to_speech(
            brainrot_text,
            audio_path,
            playback_speed=playback_speed
        )

        video.tts_generation_time = time.time() - step_start

        # Upload audio to storage
        audio_storage_name = f"audio/{video_id}.mp3"
        storage.upload_file(audio_path, audio_storage_name)
        video.audio_storage_path = audio_storage_name
        db.commit()

        # ===================================
        # STEP 4: Download random video
        # ===================================
        self.update_state(
            state="PROCESSING",
            meta={"current_step": "Downloading background video", "progress": 55}
        )

        logger.info("Step 4: Downloading video")
        step_start = time.time()

        video_service = VideoService()
        random_video_url = video_service.get_random_video_from_playlist()
        video_path = f"/tmp/video_{video_id}.mp4"
        video_service.download_video_clip(random_video_url, video_path, video_duration)

        video.video_download_time = time.time() - step_start

        # Upload video to storage
        video_storage_name = f"videos/{video_id}_bg.mp4"
        storage.upload_file(video_path, video_storage_name)
        video.video_storage_path = video_storage_name
        db.commit()

        # ===================================
        # STEP 5: Combine video and audio
        # ===================================
        self.update_state(
            state="PROCESSING",
            meta={"current_step": "Combining video and audio", "progress": 70}
        )

        logger.info("Step 5: Combining video and audio")
        combined_video_path = f"/tmp/combined_{video_id}.mp4"
        video_service.combine_video_audio(video_path, audio_path, combined_video_path)

        # ===================================
        # STEP 6: Generate subtitles
        # ===================================
        self.update_state(
            state="PROCESSING",
            meta={"current_step": "Generating subtitles", "progress": 85}
        )

        logger.info("Step 6: Generating subtitles")
        step_start = time.time()

        subtitle_service = SubtitleService()
        subtitle_path = f"/tmp/subtitles_{video_id}.srt"
        subtitle_service.generate_srt_from_audio(audio_path, subtitle_path)

        video.subtitle_generation_time = time.time() - step_start

        # Upload subtitles to storage
        subtitle_storage_name = f"subtitles/{video_id}.srt"
        storage.upload_file(subtitle_path, subtitle_storage_name)
        video.subtitle_storage_path = subtitle_storage_name
        db.commit()

        # ===================================
        # STEP 7: Add subtitles to video
        # ===================================
        self.update_state(
            state="PROCESSING",
            meta={"current_step": "Adding subtitles to video", "progress": 95}
        )

        logger.info("Step 7: Adding subtitles to video")
        step_start = time.time()

        final_video_path = f"/tmp/final_{video_id}.mp4"
        subtitle_service.add_subtitles_to_video(
            combined_video_path,
            subtitle_path,
            audio_path,
            final_video_path
        )

        video.video_composition_time = time.time() - step_start

        # Upload final video to storage
        final_storage_name = f"final/{video_id}.mp4"
        storage.upload_file(final_video_path, final_storage_name)
        video.final_video_storage_path = final_storage_name

        # Generate presigned URL (expires in 7 days)
        video.final_video_url = storage.get_url(final_storage_name, expires_seconds=604800)

        db.commit()

        # ===================================
        # STEP 8: Cleanup and finalize
        # ===================================
        logger.info("Step 8: Cleaning up temporary files")

        # Remove temporary files
        for temp_file in [pdf_path, audio_path, video_path, combined_video_path, subtitle_path, final_video_path]:
            if os.path.exists(temp_file):
                os.remove(temp_file)

        # Update final status
        total_time = time.time() - start_time
        video.processing_time_seconds = total_time
        video.status = VideoStatus.COMPLETED
        video.completed_at = datetime.utcnow()
        db.commit()

        logger.info(f"Video processing completed in {total_time:.2f}s: {video_id}")

        return {
            "video_id": video_id,
            "status": "completed",
            "final_video_url": video.final_video_url,
            "processing_time": total_time
        }

    except BrainrotException as e:
        logger.error(f"Brainrot error in task: {e}")
        video.status = VideoStatus.FAILED
        video.error_message = e.message
        video.error_details = str(e.details)
        video.completed_at = datetime.utcnow()
        db.commit()
        raise

    except Exception as e:
        logger.error(f"Unexpected error in task: {e}", exc_info=True)
        video.status = VideoStatus.FAILED
        video.error_message = str(e)
        video.completed_at = datetime.utcnow()
        db.commit()
        raise

    finally:
        db.close()


__all__ = ["process_video_task"]
