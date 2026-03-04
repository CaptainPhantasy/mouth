"""Main application service with push-to-talk and overlay."""
import sys
import uuid
import os
import wave
import tempfile
import threading
from pathlib import Path
from typing import Optional, List, Callable
import pyperclip

# Add the project root to path if not already there
script_dir = Path(__file__).parent.parent.parent.resolve()
script_dir_str = str(script_dir)
if script_dir_str not in sys.path:
    sys.path.insert(0, script_dir_str)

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
            model_name=self.settings.get("default_model", "small")
        )
        self.formatter = Formatter(session=self.session)
        self.audio_capture = AudioCapture(on_level_callback=self._on_audio_level)

        # Prime the transcriber with user dictionary terms for vocabulary biasing
        self._prime_transcriber_vocabulary()
        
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
    
    def _prime_transcriber_vocabulary(self):
        """Feed user dictionary terms into the transcriber's initial_prompt.

        This is the key accuracy lever: Whisper's decoder is biased by the
        initial_prompt. By feeding it terms from the user's dictionary, recent
        history, and project-specific vocabulary, Whisper will *hear* those
        terms correctly instead of guessing common English words.
        """
        try:
            # Collect terms from user dictionary
            extra_terms = []
            entries = self.dict_repo.get_all_enabled()
            for entry in entries:
                extra_terms.append(entry.replacement)
                if entry.phrase != entry.replacement:
                    extra_terms.append(entry.phrase)

            # Collect terms from recent history (last 5 transcripts)
            recent_context = None
            recent = self.history_repo.get_recent(limit=5)
            if recent:
                texts = [r.formattedText or r.asrText for r in recent if r.asrText]
                recent_context = " ".join(texts[-2:]) if texts else None

            self.transcriber.set_extra_vocabulary(
                terms=extra_terms,
                recent_context=recent_context,
            )
            self.logger.info(f"Primed transcriber with {len(extra_terms)} extra vocabulary terms")
        except Exception as e:
            self.logger.warning(f"Failed to prime transcriber vocabulary: {e}")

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
            
            # Start clipboard-delta correction detection
            self._watch_for_correction(formatted_text)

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

            # Re-prime vocabulary with fresh context for next transcription
            self._prime_transcriber_vocabulary()

            self.logger.info(f"Saved to history (ID: {record.id})")
            
        except Exception as e:
            self.logger.error(f"Transcription error: {e}")
        finally:
            # Cleanup temp file
            if self._current_audio_path and os.path.exists(self._current_audio_path):
                os.unlink(self._current_audio_path)
                self._current_audio_path = None
    
    def _watch_for_correction(self, injected_text: str):
        """Watch clipboard for user corrections after injection.

        Starts a 4-second daemon thread that checks if the user corrected
        the injected text (via copy). If the clipboard differs but has >40%
        word overlap, it's treated as a correction and fed to the learning pipeline.
        """
        def _check():
            import time
            time.sleep(4)
            try:
                clipboard = pyperclip.paste()
                if not clipboard or clipboard == injected_text:
                    return

                # Check word overlap — must be >40% to be a correction (not unrelated copy)
                orig_words = set(injected_text.lower().split())
                clip_words = set(clipboard.lower().split())
                if not orig_words:
                    return
                overlap = len(orig_words & clip_words) / len(orig_words)
                if overlap > 0.4:
                    self.formatter.persist_correction(injected_text, clipboard)
                    self.logger.info(f"Clipboard correction detected (overlap={overlap:.0%})")
            except Exception as e:
                self.logger.debug(f"Clipboard correction check failed: {e}")

        t = threading.Thread(target=_check, daemon=True)
        t.start()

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
