"""Main application entry point."""
import sys
import uuid
from pathlib import Path
from typing import Optional

from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import QObject, pyqtSignal, QThread

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import APP_NAME, APP_VERSION, ensure_directories
from src.db.models import init_db
from src.db.repository import HistoryRepository
from src.service.transcriber import Transcriber
from src.service.audio_capture import AudioCapture
from src.service.formatter import Formatter
from src.service.scheduler import scheduler
from src.injection.hotkey import HotkeyListener
from src.injection.text_injector import TextInjector

class TranscriptionWorker(QThread):
    """Background worker for transcription."""
    finished = pyqtSignal(str, str, float, str)  # raw_text, formatted_text, duration, language
    error = pyqtSignal(str)
    
    def __init__(self, audio_path: str, transcriber: Transcriber, formatter: Formatter):
        super().__init__()
        self.audio_path = audio_path
        self.transcriber = transcriber
        self.formatter = formatter
    
    def run(self):
        import os
        try:
            result = self.transcriber.transcribe(self.audio_path)
            raw_text = self.transcriber.get_transcript_text(result)
            formatted_text = self.formatter.format(raw_text)
            
            # Calculate duration from audio
            import wave
            with wave.open(self.audio_path, 'rb') as wf:
                frames = wf.getnframes()
                rate = wf.getframerate()
                duration = frames / float(rate)
            
            language = result.get("language", "en")
            self.finished.emit(raw_text, formatted_text, duration, language)
            
            # Cleanup temp audio file
            os.unlink(self.audio_path)
        except Exception as e:
            self.error.emit(str(e))

class MyWhisperApp(QObject):
    """Main application controller."""
    
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal()
    transcription_ready = pyqtSignal(str, str)  # raw_text, formatted_text
    
    def __init__(self):
        super().__init__()
        ensure_directories()
        init_db()
        
        self.transcriber = Transcriber()
        self.audio_capture = AudioCapture(on_level_callback=self._on_audio_level)
        self.formatter = Formatter()
        self.hotkey_listener = HotkeyListener(self.toggle_recording)
        self.history_repo = HistoryRepository()
        
        self.is_recording = False
        self._worker: Optional[TranscriptionWorker] = None
        self._audio_level = 0.0
        
    def start(self):
        """Start the application."""
        self.hotkey_listener.start()
        scheduler.start()
        print(f"{APP_NAME} v{APP_VERSION} started")
        print(f"Press Cmd+Shift+Space to start/stop recording")
    
    def _on_audio_level(self, level: float):
        """Handle audio level updates for visualization."""
        self._audio_level = level
    
    def toggle_recording(self):
        """Toggle recording state."""
        if self.is_recording:
            self.stop_recording()
        else:
            self.start_recording()
    
    def start_recording(self):
        """Start audio capture."""
        self.is_recording = True
        self.audio_capture.start_recording()
        self.recording_started.emit()
        print("Recording started...")
    
    def stop_recording(self):
        """Stop audio capture and transcribe."""
        self.is_recording = False
        audio_path = self.audio_capture.stop_recording()
        self.recording_stopped.emit()
        print("Recording stopped. Transcribing...")
        
        # Start transcription in background
        self._worker = TranscriptionWorker(
            audio_path, self.transcriber, self.formatter
        )
        self._worker.finished.connect(self._on_transcription_done)
        self._worker.error.connect(self._on_transcription_error)
        self._worker.start()
    
    def _on_transcription_done(self, raw_text: str, formatted_text: str, duration: float, language: str):
        """Handle completed transcription."""
        self.transcription_ready.emit(raw_text, formatted_text)
        
        # Inject into active application
        if TextInjector.inject(formatted_text):
            print(f"Injected: {formatted_text[:50]}...")
        else:
            print("Injection failed - text copied to clipboard")
            import pyperclip
            pyperclip.copy(formatted_text)
        
        # Save to history
        self._save_to_history(raw_text, formatted_text, duration, language)
    
    def _on_transcription_error(self, error: str):
        """Handle transcription error."""
        print(f"Transcription error: {error}")
    
    def _save_to_history(self, raw_text: str, formatted_text: str, duration: float, language: str):
        """Save transcription to history database."""
        self.history_repo.create(
            uuid=str(uuid.uuid4()),
            asr_text=raw_text,
            formattedText=formatted_text,
            durationSeconds=duration,
            numWords=len(formatted_text.split()),
            language=language,
            modelUsed=self.transcriber.model_name
        )
        print("Saved to history")

def main():
    """Application entry point."""
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    # Apply stylesheet
    from src.ui.styles import get_stylesheet
    app.setStyleSheet(get_stylesheet())
    
    # Create system tray icon
    tray_menu = QMenu()
    
    show_action = QAction("Show Window", app)
    quit_action = QAction("Quit", app)
    quit_action.triggered.connect(app.quit)
    
    tray_menu.addAction(show_action)
    tray_menu.addSeparator()
    tray_menu.addAction(quit_action)
    
    tray_icon = QSystemTrayIcon()
    tray_icon.setContextMenu(tray_menu)
    tray_icon.setToolTip(f"{APP_NAME}")
    tray_icon.show()
    
    # Start main app
    main_app = MyWhisperApp()
    main_app.start()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
