"""Home tab with recent transcripts and recording indicator."""
import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt, pyqtSignal

from src.config import DesignTokens
from src.db.repository import HistoryRepository

logger = logging.getLogger('My_Whisper.home_tab')

class HomeTab(QWidget):
    """Home tab showing recent transcripts and recording state."""
    
    record_toggled = pyqtSignal()
    
    def __init__(self, app_controller=None):
        super().__init__()
        self.app_controller = app_controller
        self._setup_ui()
        self._load_recent()
    
    def _setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        
        # Header with recording status
        header = QHBoxLayout()
        
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("heading")
        header.addWidget(self.status_label)
        
        header.addStretch()
        
        self.record_btn = QPushButton("Start Recording")
        self.record_btn.setCheckable(True)
        self.record_btn.clicked.connect(self._on_record_click)
        header.addWidget(self.record_btn)
        
        layout.addLayout(header)
        
        # Recent transcripts
        recent_label = QLabel("Recent Transcripts")
        recent_label.setStyleSheet(f"font-size: {DesignTokens.FONT_SIZE_BODY_LG}; font-weight: 500;")
        layout.addWidget(recent_label)
        
        self.transcript_list = QListWidget()
        layout.addWidget(self.transcript_list)
    
    def _load_recent(self):
        """Load recent transcripts from database."""
        try:
            repo = HistoryRepository()
            recent = repo.get_recent(limit=20)
            
            for record in recent:
                item = QListWidgetItem(f"{record.formattedText or record.asrText}")
                item.setData(Qt.ItemDataRole.UserRole, record.transcriptEntityId)
                self.transcript_list.addItem(item)
        except Exception as e:
            logger.error(f"Error loading recent: {e}")
    
    def _on_record_click(self):
        """Handle record button click."""
        self.record_toggled.emit()
    
    def update_recording_state(self, is_recording: bool):
        """Update UI for recording state."""
        if is_recording:
            self.status_label.setText("Recording...")
            self.record_btn.setText("Stop Recording")
            self.record_btn.setChecked(True)
        else:
            self.status_label.setText("Ready")
            self.record_btn.setText("Start Recording")
            self.record_btn.setChecked(False)
    
    def add_transcript(self, raw_text: str, formatted_text: str):
        """Add a new transcript to the list."""
        item = QListWidgetItem(formatted_text)
        item.setData(Qt.ItemDataRole.UserRole, formatted_text)
        self.transcript_list.insertItem(0, item)
