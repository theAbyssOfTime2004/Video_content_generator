"""
Text-to-Speech Service
Handles audio generation from text
"""
import os
import time
from typing import Optional
from pathlib import Path
from gtts import gTTS
from pydub import AudioSegment

from config import settings, Constants
from utils.logger import get_logger
from utils.exceptions import AudioProcessingError

logger = get_logger(__name__)


class TTSService:
    """Service for text-to-speech operations"""

    def __init__(self, default_speed: Optional[float] = None):
        """
        Initialize TTS service

        Args:
            default_speed: Default playback speed multiplier
        """
        self.default_speed = default_speed or (
            settings.default_playback_speed if settings else 1.5
        )
        logger.info(f"TTSService initialized with speed={self.default_speed}")

    def text_to_speech(
        self,
        text: str,
        output_file: str,
        playback_speed: Optional[float] = None,
        language: str = "en",
        slow: bool = False
    ) -> str:
        """
        Convert text to speech audio file

        Args:
            text: Text to convert
            output_file: Output file path
            playback_speed: Speed multiplier (1.0 = normal, 1.5 = 1.5x faster)
            language: Language code (default: en)
            slow: Whether to use slow speech

        Returns:
            Path to generated audio file

        Raises:
            AudioProcessingError: If generation fails
        """
        try:
            logger.info(f"Converting text to speech (length: {len(text)} chars)")

            playback_speed = playback_speed or self.default_speed

            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_file) if os.path.dirname(output_file) else ".", exist_ok=True)

            # Generate temporary MP3
            temp_mp3_path = f"{output_file}.temp.mp3"

            # Generate speech
            tts = gTTS(text=text, lang=language, slow=slow)
            tts.save(temp_mp3_path)

            # Wait for file to be fully written
            max_wait = 10  # seconds
            wait_time = 0
            while not os.path.exists(temp_mp3_path) and wait_time < max_wait:
                time.sleep(0.5)
                wait_time += 0.5

            if not os.path.exists(temp_mp3_path):
                raise AudioProcessingError(
                    "Failed to generate TTS file",
                    {"output_file": temp_mp3_path}
                )

            # Modify playback speed if needed
            if abs(playback_speed - 1.0) > 0.01:  # If speed is not 1.0
                logger.debug(f"Adjusting playback speed to {playback_speed}x")
                self._adjust_playback_speed(temp_mp3_path, output_file, playback_speed)
                os.remove(temp_mp3_path)  # Clean up temp file
            else:
                # No speed adjustment needed
                os.rename(temp_mp3_path, output_file)

            logger.info(f"TTS audio generated: {output_file}")

            return output_file

        except AudioProcessingError:
            raise
        except Exception as e:
            raise AudioProcessingError(
                f"Failed to convert text to speech: {str(e)}",
                {"text_length": len(text), "error": str(e)}
            )

    def _adjust_playback_speed(
        self,
        input_file: str,
        output_file: str,
        speed: float
    ) -> None:
        """
        Adjust audio playback speed

        Args:
            input_file: Input audio file
            output_file: Output audio file
            speed: Speed multiplier

        Raises:
            AudioProcessingError: If speed adjustment fails
        """
        try:
            # Load audio
            audio = AudioSegment.from_file(input_file, format="mp3")

            # Modify frame rate to change speed
            modified_audio = audio._spawn(
                audio.raw_data,
                overrides={"frame_rate": int(audio.frame_rate * speed)}
            )

            # Set back to original frame rate (affects playback)
            modified_audio = modified_audio.set_frame_rate(audio.frame_rate)

            # Export
            modified_audio.export(output_file, format="mp3")

            logger.debug(f"Speed adjusted: {speed}x")

        except Exception as e:
            raise AudioProcessingError(
                f"Failed to adjust playback speed: {str(e)}",
                {"speed": speed, "error": str(e)}
            )

    def get_audio_duration(self, audio_file: str) -> float:
        """
        Get duration of audio file in seconds

        Args:
            audio_file: Path to audio file

        Returns:
            Duration in seconds

        Raises:
            AudioProcessingError: If reading fails
        """
        try:
            audio = AudioSegment.from_file(audio_file)
            duration = len(audio) / 1000.0  # Convert ms to seconds

            logger.debug(f"Audio duration: {duration}s")

            return duration

        except Exception as e:
            raise AudioProcessingError(
                f"Failed to get audio duration: {str(e)}",
                {"audio_file": audio_file}
            )

    def combine_audio_files(
        self,
        audio_files: list,
        output_file: str
    ) -> str:
        """
        Combine multiple audio files

        Args:
            audio_files: List of audio file paths
            output_file: Output file path

        Returns:
            Path to combined audio file

        Raises:
            AudioProcessingError: If combination fails
        """
        try:
            logger.info(f"Combining {len(audio_files)} audio files")

            combined = AudioSegment.empty()

            for audio_file in audio_files:
                audio = AudioSegment.from_file(audio_file)
                combined += audio

            combined.export(output_file, format="mp3")

            logger.info(f"Audio files combined: {output_file}")

            return output_file

        except Exception as e:
            raise AudioProcessingError(
                f"Failed to combine audio files: {str(e)}",
                {"num_files": len(audio_files)}
            )


__all__ = ["TTSService"]
