"""Transcript display widget."""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt, pyqtSignal

from src.config import DesignTokens

class TranscriptView(QWidget):
    """Display a single transcript with actions."""
    
    copy_clicked = pyqtSignal(str)
    edit_clicked = pyqtSignal(str)
    
    def __init__(self, raw_text: str, formatted_text: str, parent=None):
        super().__init__(parent)
        self.raw_text = raw_text
        self.formatted_text = formatted_text
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        
        # Transcript text
        self.text_label = QLabel(self.formatted_text)
        self.text_label.setWordWrap(True)
        self.text_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.text_label)
        
        # Actions
        actions = QVBoxLayout()
        
        copy_btn = QPushButton("Copy")
        copy_btn.clicked.connect(lambda: self.copy_clicked.emit(self.formatted_text))
        actions.addWidget(copy_btn)
        
        layout.addLayout(actions)
