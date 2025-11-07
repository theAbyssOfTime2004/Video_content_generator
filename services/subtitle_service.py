"""
Subtitle Service
Handles subtitle generation using Whisper AI and video composition
"""
import os
from typing import Optional
from datetime import timedelta
import whisper
from moviepy.editor import VideoFileClip, AudioFileClip, CompositeVideoClip, TextClip
from moviepy.video.tools.subtitles import SubtitlesClip

from config import settings, Constants
from utils.logger import get_logger
from utils.exceptions import SubtitleGenerationError, VideoProcessingError

logger = get_logger(__name__)


class SubtitleService:
    """Service for subtitle generation and video composition"""

    def __init__(self, model_size: Optional[str] = None):
        """
        Initialize subtitle service

        Args:
            model_size: Whisper model size (tiny, base, small, medium, large)
        """
        self.model_size = model_size or (
            settings.whisper_model_size if settings else "base"
        )
        self._model = None
        logger.info(f"SubtitleService initialized with model={self.model_size}")

    @property
    def model(self):
        """Lazy load Whisper model"""
        if self._model is None:
            logger.info(f"Loading Whisper model: {self.model_size}")
            try:
                self._model = whisper.load_model(self.model_size)
                logger.info("Whisper model loaded successfully")
            except Exception as e:
                raise SubtitleGenerationError(
                    f"Failed to load Whisper model: {str(e)}",
                    {"model_size": self.model_size}
                )
        return self._model

    def generate_srt_from_audio(
        self,
        audio_path: str,
        output_srt: str
    ) -> str:
        """
        Generate SRT subtitle file from audio using Whisper

        Args:
            audio_path: Path to audio file
            output_srt: Output SRT file path

        Returns:
            Path to generated SRT file

        Raises:
            SubtitleGenerationError: If generation fails
        """
        try:
            logger.info(f"Generating subtitles from audio: {audio_path}")

            # Remove existing file if exists
            if os.path.exists(output_srt):
                os.remove(output_srt)

            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_srt) if os.path.dirname(output_srt) else ".", exist_ok=True)

            # Transcribe audio
            logger.debug("Transcribing audio with Whisper...")
            transcribe = self.model.transcribe(audio=audio_path, fp16=False)
            segments = transcribe["segments"]

            if not segments:
                raise SubtitleGenerationError(
                    "No speech detected in audio",
                    {"audio_path": audio_path}
                )

            logger.info(f"Found {len(segments)} subtitle segments")

            # Write SRT file
            with open(output_srt, "a", encoding="utf-8") as f:
                for seg in segments:
                    start = str(timedelta(seconds=int(seg["start"]))) + ",000"
                    end = str(timedelta(seconds=int(seg["end"]))) + ",000"
                    text = seg["text"].strip()
                    segment_id = seg["id"] + 1

                    f.write(f"{segment_id}\n{start} --> {end}\n{text}\n\n")

            logger.info(f"Subtitles generated: {output_srt}")

            return output_srt

        except SubtitleGenerationError:
            raise
        except Exception as e:
            raise SubtitleGenerationError(
                f"Failed to generate subtitles: {str(e)}",
                {"audio_path": audio_path, "error": str(e)}
            )

    def add_subtitles_to_video(
        self,
        video_path: str,
        subtitle_path: str,
        audio_path: str,
        output_video: str,
        font: Optional[str] = None,
        font_size: Optional[int] = None,
        font_color: Optional[str] = None,
        stroke_color: Optional[str] = None,
        stroke_width: Optional[int] = None,
        position_y: Optional[float] = None
    ) -> str:
        """
        Add subtitles to video with custom styling

        Args:
            video_path: Path to video file
            subtitle_path: Path to SRT file
            audio_path: Path to audio file
            output_video: Output video path
            font: Font name (default from Constants)
            font_size: Font size (default from Constants)
            font_color: Font color (default from Constants)
            stroke_color: Stroke color (default from Constants)
            stroke_width: Stroke width (default from Constants)
            position_y: Vertical position (0-1, default from Constants)

        Returns:
            Path to output video with subtitles

        Raises:
            VideoProcessingError: If composition fails
        """
        try:
            logger.info("Adding subtitles to video")

            # Use defaults from Constants if not provided
            font = font or Constants.SUBTITLE_FONT
            font_size = font_size or Constants.SUBTITLE_FONT_SIZE
            font_color = font_color or Constants.SUBTITLE_COLOR
            stroke_color = stroke_color or Constants.SUBTITLE_STROKE_COLOR
            stroke_width = stroke_width or Constants.SUBTITLE_STROKE_WIDTH
            position_y = position_y or Constants.SUBTITLE_POSITION_Y

            # Load video
            video_clip = VideoFileClip(video_path)

            # Create subtitle generator function
            def generator(txt):
                return TextClip(
                    txt,
                    font=font,
                    fontsize=font_size,
                    color=font_color,
                    stroke_color=stroke_color,
                    stroke_width=stroke_width,
                    method='caption',
                    size=(video_clip.w * 0.9, None),
                    align='center'
                )

            # Create subtitles clip
            subtitles = SubtitlesClip(subtitle_path, generator)

            # Composite video with subtitles
            video_with_subtitles = CompositeVideoClip([
                video_clip,
                subtitles.set_position(('center', position_y), relative=True)
            ])

            # Load and set audio
            audio_clip = AudioFileClip(audio_path)
            video_with_subtitles = video_with_subtitles.set_audio(audio_clip)

            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_video) if os.path.dirname(output_video) else ".", exist_ok=True)

            # Export video
            video_with_subtitles.write_videofile(
                output_video,
                codec=Constants.VIDEO_CODEC,
                audio_codec=Constants.AUDIO_CODEC,
                logger=None
            )

            # Close clips
            video_clip.close()
            audio_clip.close()
            video_with_subtitles.close()

            logger.info(f"Video with subtitles created: {output_video}")

            return output_video

        except Exception as e:
            raise VideoProcessingError(
                f"Failed to add subtitles to video: {str(e)}",
                {
                    "video_path": video_path,
                    "subtitle_path": subtitle_path,
                    "error": str(e)
                }
            )

    def parse_srt_file(self, srt_path: str) -> list:
        """
        Parse SRT file and return subtitle data

        Args:
            srt_path: Path to SRT file

        Returns:
            List of subtitle dictionaries with id, start, end, text

        Raises:
            SubtitleGenerationError: If parsing fails
        """
        try:
            logger.debug(f"Parsing SRT file: {srt_path}")

            import pysrt

            subs = pysrt.open(srt_path)

            parsed = []
            for sub in subs:
                parsed.append({
                    "id": sub.index,
                    "start": sub.start.to_time(),
                    "end": sub.end.to_time(),
                    "text": sub.text
                })

            logger.debug(f"Parsed {len(parsed)} subtitles")

            return parsed

        except Exception as e:
            raise SubtitleGenerationError(
                f"Failed to parse SRT file: {str(e)}",
                {"srt_path": srt_path}
            )


__all__ = ["SubtitleService"]
