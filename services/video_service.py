"""
Video Processing Service
Handles YouTube downloads and video processing
"""
import os
import random
from typing import Optional, List
import yt_dlp
from moviepy.editor import VideoFileClip, AudioFileClip, CompositeVideoClip

from config import settings, Constants
from utils.logger import get_logger
from utils.exceptions import VideoProcessingError, YouTubeDownloadError
from utils.validation import validate_video_duration

logger = get_logger(__name__)


class VideoService:
    """Service for video processing operations"""

    def __init__(self, playlist_url: Optional[str] = None):
        """
        Initialize video service

        Args:
            playlist_url: YouTube playlist URL (default from config)
        """
        self.playlist_url = playlist_url or (
            settings.youtube_playlist_url if settings else None
        )
        logger.info(f"VideoService initialized")

    def get_random_video_from_playlist(
        self,
        playlist_url: Optional[str] = None
    ) -> str:
        """
        Get random video URL from YouTube playlist

        Args:
            playlist_url: Override default playlist URL

        Returns:
            Random video URL

        Raises:
            YouTubeDownloadError: If fetching fails
        """
        playlist_url = playlist_url or self.playlist_url

        if not playlist_url:
            raise YouTubeDownloadError("No playlist URL provided")

        try:
            logger.info(f"Fetching playlist: {playlist_url}")

            ydl_opts = {
                'quiet': True,
                'extract_flat': True,
                'no_warnings': True,
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(playlist_url, download=False)

            if not info or 'entries' not in info:
                raise YouTubeDownloadError(
                    "No videos found in playlist",
                    {"playlist_url": playlist_url}
                )

            video_urls = [entry["url"] for entry in info["entries"] if "url" in entry]

            if not video_urls:
                raise YouTubeDownloadError(
                    "No valid video URLs in playlist",
                    {"playlist_url": playlist_url}
                )

            random_url = random.choice(video_urls)

            logger.info(f"Selected random video from {len(video_urls)} videos")

            return random_url

        except YouTubeDownloadError:
            raise
        except Exception as e:
            raise YouTubeDownloadError(
                f"Failed to fetch playlist: {str(e)}",
                {"playlist_url": playlist_url}
            )

    def download_video_clip(
        self,
        url: str,
        output_path: str,
        duration: Optional[int] = None
    ) -> str:
        """
        Download video from YouTube with duration limit

        Args:
            url: Video URL
            output_path: Output file path
            duration: Maximum duration in seconds

        Returns:
            Path to downloaded video

        Raises:
            YouTubeDownloadError: If download fails
        """
        try:
            duration = duration or (
                settings.default_video_duration if settings else 50
            )

            # Validate duration
            validate_video_duration(duration)

            logger.info(f"Downloading video (max {duration}s): {url}")

            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

            ydl_opts = {
                'format': Constants.YTDLP_FORMAT,
                'outtmpl': output_path,
                'download_sections': [f"*0-{duration}"],
                'quiet': True,
                'no_warnings': True,
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            if not os.path.exists(output_path):
                raise YouTubeDownloadError(
                    "Video file not created after download",
                    {"url": url, "output_path": output_path}
                )

            logger.info(f"Video downloaded: {output_path}")

            return output_path

        except YouTubeDownloadError:
            raise
        except Exception as e:
            raise YouTubeDownloadError(
                f"Failed to download video: {str(e)}",
                {"url": url, "error": str(e)}
            )

    def combine_video_audio(
        self,
        video_path: str,
        audio_path: str,
        output_path: str
    ) -> str:
        """
        Combine video with audio

        Args:
            video_path: Path to video file
            audio_path: Path to audio file
            output_path: Output file path

        Returns:
            Path to output video

        Raises:
            VideoProcessingError: If processing fails
        """
        try:
            logger.info(f"Combining video and audio")

            # Validate inputs
            if not os.path.exists(video_path):
                raise VideoProcessingError(f"Video file not found: {video_path}")

            if not os.path.exists(audio_path):
                raise VideoProcessingError(f"Audio file not found: {audio_path}")

            if os.path.getsize(video_path) == 0:
                raise VideoProcessingError("Video file is empty")

            if os.path.getsize(audio_path) == 0:
                raise VideoProcessingError("Audio file is empty")

            # Load video and audio
            video = VideoFileClip(video_path)
            audio = AudioFileClip(audio_path)

            # Get minimum duration
            min_duration = min(video.duration, audio.duration)

            if min_duration <= 0:
                raise VideoProcessingError("Invalid video/audio duration")

            logger.debug(f"Duration: {min_duration}s")

            # Trim video to match audio
            video = video.subclip(0, min_duration)

            # Set audio
            video = video.set_audio(audio)

            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)

            # Write output
            video.write_videofile(
                output_path,
                codec=Constants.VIDEO_CODEC,
                audio_codec=Constants.AUDIO_CODEC,
                logger=None  # Suppress moviepy logging
            )

            # Close clips
            video.close()
            audio.close()

            logger.info(f"Video and audio combined: {output_path}")

            return output_path

        except VideoProcessingError:
            raise
        except Exception as e:
            raise VideoProcessingError(
                f"Failed to combine video and audio: {str(e)}",
                {"video": video_path, "audio": audio_path}
            )

    def get_video_duration(self, video_path: str) -> float:
        """
        Get duration of video file

        Args:
            video_path: Path to video file

        Returns:
            Duration in seconds

        Raises:
            VideoProcessingError: If reading fails
        """
        try:
            video = VideoFileClip(video_path)
            duration = video.duration
            video.close()

            logger.debug(f"Video duration: {duration}s")

            return duration

        except Exception as e:
            raise VideoProcessingError(
                f"Failed to get video duration: {str(e)}",
                {"video_path": video_path}
            )

    def trim_video(
        self,
        video_path: str,
        output_path: str,
        start_time: float = 0,
        end_time: Optional[float] = None
    ) -> str:
        """
        Trim video to specified duration

        Args:
            video_path: Input video path
            output_path: Output video path
            start_time: Start time in seconds
            end_time: End time in seconds (None = end of video)

        Returns:
            Path to trimmed video

        Raises:
            VideoProcessingError: If trimming fails
        """
        try:
            logger.info(f"Trimming video: {start_time}s to {end_time}s")

            video = VideoFileClip(video_path)

            if end_time is None:
                end_time = video.duration

            trimmed = video.subclip(start_time, end_time)

            trimmed.write_videofile(
                output_path,
                codec=Constants.VIDEO_CODEC,
                audio_codec=Constants.AUDIO_CODEC,
                logger=None
            )

            video.close()
            trimmed.close()

            logger.info(f"Video trimmed: {output_path}")

            return output_path

        except Exception as e:
            raise VideoProcessingError(
                f"Failed to trim video: {str(e)}",
                {"video_path": video_path}
            )


__all__ = ["VideoService"]
