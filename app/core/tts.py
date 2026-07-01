"""Text-to-Speech service for Nexus AI Assistant."""

import os
import tempfile
from typing import Optional

from app.core.config import settings


class TTSService:
    """Text-to-Speech service using Piper TTS with pyttsx3 fallback."""

    def __init__(self):
        self.piper_available = False
        self.pyttsx3_available = False
        self._piper_model = None
        self._init_piper()
        self._init_pyttsx3()

    def _init_piper(self):
        """Initialize Piper TTS if available."""
        try:
            from piper import PiperVoice, PiperConfig
            model_path = settings.tts_model_path
            if model_path and os.path.exists(model_path):
                self._piper_model = PiperVoice.load(model_path)
                self.piper_available = True
        except ImportError:
            pass

    def _init_pyttsx3(self):
        """Initialize pyttsx3 fallback if available."""
        try:
            import pyttsx3
            self._pyttsx3_engine = pyttsx3.init()
            self.pyttsx3_available = True
        except ImportError:
            pass

    def synthesize_to_bytes(self, text: str) -> Optional[bytes]:
        """
        Synthesize text to speech and return audio bytes.

        Args:
            text: Text to convert to speech

        Returns:
            Audio bytes in WAV format or None if synthesis fails
        """
        if self.piper_available and self._piper_model:
            return self._synthesize_piper(text)
        elif self.pyttsx3_available:
            return self._synthesize_pyttsx3(text)
        return None

    def synthesize_to_file(self, text: str, output_path: str) -> bool:
        """
        Synthesize text to speech and save to file.

        Args:
            text: Text to convert to speech
            output_path: Path to save the audio file

        Returns:
            True if successful, False otherwise
        """
        try:
            audio_bytes = self.synthesize_to_bytes(text)
            if audio_bytes:
                with open(output_path, "wb") as f:
                    f.write(audio_bytes)
                return True
        except (ValueError, ConnectionError, TimeoutError) as e:
            pass
        return False

    def _synthesize_piper(self, text: str) -> bytes:
        """Synthesize using Piper TTS."""
        import wave
        import io

        with io.BytesIO() as wav_file:
            self._piper_model.synthesize(text, wav_file)
            wav_file.seek(0)
            return wav_file.read()

    def _synthesize_pyttsx3(self, text: str) -> bytes:
        """Synthesize using pyttsx3 fallback."""
        import wave
        import io

        if settings.tts_voice:
            self._pyttsx3_engine.setProperty(
                "voice", settings.tts_voice
            )
        if settings.tts_speed:
            speed = settings.tts_speed * 100
            self._pyttsx3_engine.setProperty(
                "rate", speed
            )

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            self._pyttsx3_engine.save_to_file(text, tmp_path)
            self._pyttsx3_engine.runAndWait()

            with open(tmp_path, "rb") as f:
                return f.read()
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def is_available(self) -> bool:
        """Check if TTS service is available."""
        return self.piper_available or self.pyttsx3_available

    def get_available_backends(self) -> list[str]:
        """Get list of available TTS backends."""
        backends = []
        if self.piper_available:
            backends.append("piper")
        if self.pyttsx3_available:
            backends.append("pyttsx3")
        return backends


tts_service = TTSService()
