"""Whisper transcription wrapper."""
import whisper
from typing import Optional, Dict, Any
from pathlib import Path

from src.config import DEFAULT_MODEL, get_logger

logger = get_logger('transcriber')

class Transcriber:
    """Wrapper for Whisper transcription."""
    
    def __init__(self, model_name: str = DEFAULT_MODEL):
        self.model_name = model_name
        self._model = None
    
    @property
    def model(self):
        """Lazy-load model on first access."""
        if self._model is None:
            logger.info(f"Loading Whisper model: {self.model_name}")
            self._model = whisper.load_model(self.model_name)
        return self._model
    
    def transcribe(
        self,
        audio_path: str,
        language: Optional[str] = None,
        task: str = "transcribe",
        word_timestamps: bool = True,
        temperature: float = 0.0,
        **kwargs
    ) -> Dict[str, Any]:
        """Transcribe audio file with fallback logic."""
        # First attempt at temperature 0
        result = self.model.transcribe(
            audio_path,
            language=language,
            task=task,
            word_timestamps=word_timestamps,
            temperature=temperature,
            **kwargs
        )
        
        # Check if fallback needed (low confidence)
        avg_logprob = self._calc_avg_logprob(result)
        if avg_logprob < -1.0:
            # Retry with higher temperature
            logger.debug(f"Low confidence ({avg_logprob:.2f}), retrying with temperature=0.2")
            result = self.model.transcribe(
                audio_path,
                language=language,
                task=task,
                word_timestamps=word_timestamps,
                temperature=0.2,
                **kwargs
            )
        
        result['avg_logprob'] = self._calc_avg_logprob(result)
        return result
    
    def _calc_avg_logprob(self, result: Dict[str, Any]) -> float:
        """Calculate average log probability from segments."""
        segments = result.get("segments", [])
        if not segments:
            return 0.0
        probs = [s.get("avg_logprob", 0) for s in segments if "avg_logprob" in s]
        return sum(probs) / len(probs) if probs else 0.0
    
    def get_transcript_text(self, result: Dict[str, Any]) -> str:
        """Extract plain text from transcription result."""
        return " ".join(seg["text"].strip() for seg in result.get("segments", []))
