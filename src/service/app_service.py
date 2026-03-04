"""Main application service with push-to-talk and overlay."""
import sys
import uuid
import os
import wave
import tempfile
from pathlib import Path
from typing import Optional, List, Callable
import pyperclip

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.config import APP_NAME, APP_VERSION, ensure_directories, setup_logging, get_logger
from src.db.models import init_db, get_session, History
from src.db.repository import HistoryRepository, DictionaryRepository
from src.db.settings_manager import SettingsManager
from src.service.transcriber import Transcriber
from src.service.audio_capture import AudioCapture
from src.service.formatter import Formatter
from src.service.scheduler import scheduler
from src.injection.push_to_talk import PushToTalkListener
from src.injection.text_injector import TextInjector
from src.ui.overlay import TranscriptOverlay

logger = get_logger('service')


class MyWhisperService:
    """Main application service orchestrating all components."""
    
    def __init__(self, with_overlay: bool = True):
        """Initialize the service.
        
        Args:
            with_overlay: Whether to show the overlay window
        """
        # Initialize logging first
        setup_logging()
        self.logger = get_logger('app_service')
        
        ensure_directories()
        init_db()
        
        self.session = get_session()
        self.settings = SettingsManager(self.session)
        self.history_repo = HistoryRepository(self.session)
        self.dict_repo = DictionaryRepository(self.session)
        
        self.transcriber = Transcriber(
            model_name=self.settings.get("default_model", "base")
        )
        self.formatter = Formatter()
        self.audio_capture = AudioCapture(on_level_callback=self._on_audio_level)
        
        self.is_recording = False
        self._audio_level = 0.0
        self._current_audio_path: Optional[str] = None
        
        # Initialize hotkey listener
        self.hotkey_listener = PushToTalkListener(
            on_record_start=self.start_recording,
            on_record_stop=self.stop_recording,
            on_hotkey_triggered=self._on_favorite_hotkey
        )
        
        # Initialize overlay
        self.overlay: Optional[TranscriptOverlay] = None
        if with_overlay:
            self.overlay = TranscriptOverlay(
                get_transcripts=self.get_recent_transcripts,
                on_copy_callback=self._on_copy,
                on_toggle_favorite=self._toggle_favorite
            )
        
        # Start scheduler
        scheduler.start()
        
        # Load favorite hotkeys
        self._load_favorite_hotkeys()
    
    def _on_audio_level(self, level: float):
        """Handle audio level updates."""
        self._audio_level = level
    
    def _on_copy(self, text: str):
        """Handle copy event."""
        self.logger.debug(f"Copied: {text[:50]}...")
    
    def _load_favorite_hotkeys(self):
        """Load favorite transcripts with assigned hotkeys."""
        favorites = self.session.query(History).filter(
            History.isFavorite == True,
            History.hotkey != None
        ).all()
        
        for fav in favorites:
            self._register_favorite_hotkey(fav)
    
    def _register_favorite_hotkey(self, transcript: History):
        """Register a hotkey for a favorite transcript."""
        if transcript.hotkey:
            self.hotkey_listener.register_favorite_hotkey(
                transcript.hotkey,
                lambda t=transcript: self._paste_favorite(t)
            )
    
    def _on_favorite_hotkey(self, hotkey: str):
        """Handle favorite hotkey triggered."""
        self.logger.debug(f"Favorite hotkey triggered: {hotkey}")
    
    def _paste_favorite(self, transcript: History):
        """Paste a favorite transcript."""
        text = transcript.formattedText or transcript.asrText
        if TextInjector.inject(text):
            self.logger.info(f"Pasted favorite: {text[:50]}...")
        else:
            pyperclip.copy(text)
            self.logger.warning(f"Copied favorite (injection failed): {text[:50]}...")
    
    def _toggle_favorite(self, transcript_id: int):
        """Toggle favorite status."""
        transcript = self.session.query(History).filter_by(id=transcript_id).first()
        if transcript:
            transcript.isFavorite = not transcript.isFavorite
            if not transcript.isFavorite:
                # Remove hotkey when unfavoriting
                if transcript.hotkey:
                    self.hotkey_listener.unregister_favorite_hotkey(transcript.hotkey)
                    transcript.hotkey = None
                    transcript.hotkeyLabel = None
            self.session.commit()
    
    def get_recent_transcripts(self, limit: int = 10) -> List[History]:
        """Get recent transcripts for display."""
        return self.history_repo.get_recent(limit=limit)
    
    def start(self):
        """Start the service."""
        self.hotkey_listener.start()
        
        if self.overlay:
            self.overlay.run_in_thread()
        
        label = self.settings.get("hotkey_dictate_label", "Ctrl+Option")
        self.logger.info(f"{APP_NAME} v{APP_VERSION} started")
        self.logger.info(f"Hold {label} to dictate")
        
        if self.overlay:
            self.logger.info("Overlay window active - showing recent transcripts")
    
    def stop(self):
        """Stop the service."""
        self.hotkey_listener.stop()
        scheduler.stop()
        self.logger.info("Service stopped")
    
    def start_recording(self):
        """Start audio capture."""
        if self.is_recording:
            return
        
        self.is_recording = True
        self.audio_capture.start_recording()
        self.logger.info("Recording started - speak now")
    
    def stop_recording(self):
        """Stop audio capture and transcribe."""
        if not self.is_recording:
            return
        
        self.is_recording = False
        self._current_audio_path = self.audio_capture.stop_recording()
        self.logger.info("Recording stopped. Transcribing...")
        
        # Transcribe in background (for now, synchronous)
        self._transcribe_and_inject()
    
    def _transcribe_and_inject(self):
        """Transcribe audio and inject text."""
        if not self._current_audio_path:
            return
        
        try:
            # Transcribe
            result = self.transcriber.transcribe(self._current_audio_path)
            raw_text = self.transcriber.get_transcript_text(result)
            
            if not raw_text.strip():
                self.logger.warning("No speech detected")
                return
            
            # Format
            formatted_text = self.formatter.format(raw_text)
            
            # Calculate duration
            with wave.open(self._current_audio_path, 'rb') as wf:
                frames = wf.getnframes()
                rate = wf.getframerate()
                duration = frames / float(rate)
            
            language = result.get("language", "en")
            
            # Inject
            if self.settings.get_bool("auto_inject", True):
                if TextInjector.inject(formatted_text):
                    self.logger.info(f"Injected: {formatted_text[:50]}...")
                else:
                    import pyperclip
                    pyperclip.copy(formatted_text)
                    self.logger.warning(f"Copied (injection failed): {formatted_text[:50]}...")
            elif self.settings.get_bool("copy_to_clipboard", True):
                import pyperclip
                pyperclip.copy(formatted_text)
                self.logger.info(f"Copied: {formatted_text[:50]}...")
            
            # Save to history
            record = self.history_repo.create(
                uuid=str(uuid.uuid4()),
                asr_text=raw_text,
                formattedText=formatted_text,
                pastedText=formatted_text,
                durationSeconds=duration,
                numWords=len(formatted_text.split()),
                language=language,
                modelUsed=self.transcriber.model_name,
                avgLogprob=result.get('avg_logprob', 0)
            )
            
            # Refresh overlay
            if self.overlay:
                self.overlay.refresh()
            
            self.logger.info(f"Saved to history (ID: {record.id})")
            
        except Exception as e:
            self.logger.error(f"Transcription error: {e}")
        finally:
            # Cleanup temp file
            if self._current_audio_path and os.path.exists(self._current_audio_path):
                os.unlink(self._current_audio_path)
                self._current_audio_path = None
    
    def assign_favorite_hotkey(self, transcript_id: int, hotkey: str, label: str):
        """Assign a hotkey to a favorite transcript."""
        transcript = self.session.query(History).filter_by(id=transcript_id).first()
        if not transcript:
            return False
        
        # Unregister old hotkey if exists
        if transcript.hotkey:
            self.hotkey_listener.unregister_favorite_hotkey(transcript.hotkey)
        
        # Update database
        transcript.isFavorite = True
        transcript.hotkey = hotkey
        transcript.hotkeyLabel = label
        self.session.commit()
        
        # Register new hotkey
        self._register_favorite_hotkey(transcript)
        
        return True
    
    def remove_favorite_hotkey(self, transcript_id: int):
        """Remove hotkey from a transcript."""
        transcript = self.session.query(History).filter_by(id=transcript_id).first()
        if not transcript or not transcript.hotkey:
            return False
        
        self.hotkey_listener.unregister_favorite_hotkey(transcript.hotkey)
        transcript.hotkey = None
        transcript.hotkeyLabel = None
        self.session.commit()
        
        return True


def main():
    """Run the service standalone."""
    import argparse
    
    parser = argparse.ArgumentParser(description="My Whisper Service")
    parser.add_argument("--no-overlay", action="store_true", help="Disable overlay window")
    args = parser.parse_args()
    
    service = MyWhisperService(with_overlay=not args.no_overlay)
    service.start()
    
    # Keep running
    try:
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        service.stop()


if __name__ == "__main__":
    main()
