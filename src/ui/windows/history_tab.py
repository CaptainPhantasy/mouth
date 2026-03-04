"""History browser tab."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt

from src.config import DesignTokens
from src.db.repository import HistoryRepository

class HistoryTab(QWidget):
    """History browser with search."""
    
    def __init__(self):
        super().__init__()
        self.repo = HistoryRepository()
        self._setup_ui()
        self._load_history()
    
    def _setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        
        # Header with search
        header = QHBoxLayout()
        
        label = QLabel("Transcription History")
        label.setStyleSheet(f"font-size: {DesignTokens.FONT_SIZE_BODY_LG}; font-weight: 500;")
        header.addWidget(label)
        
        header.addStretch()
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search history...")
        self.search_input.textChanged.connect(self._on_search)
        self.search_input.setMaximumWidth(300)
        header.addWidget(self.search_input)
        
        layout.addLayout(header)
        
        # History list
        self.history_list = QListWidget()
        layout.addWidget(self.history_list)
        
        # Actions
        action_layout = QHBoxLayout()
        
        copy_btn = QPushButton("Copy Selected")
        copy_btn.clicked.connect(self._copy_selected)
        action_layout.addWidget(copy_btn)
        
        action_layout.addStretch()
        layout.addLayout(action_layout)
    
    def _load_history(self):
        """Load history from database."""
        self.history_list.clear()
        records = self.repo.get_recent(limit=100)
        
        for record in records:
            text = f"[{record.timestamp.strftime('%Y-%m-%d %H:%M')}] {record.formattedText or record.asrText}"
            item = QListWidgetItem(text[:200])
            item.setData(Qt.ItemDataRole.UserRole, record.formattedText or record.asrText)
            self.history_list.addItem(item)
    
    def _on_search(self, query: str):
        """Search history."""
        if len(query) < 2:
            self._load_history()
            return
        
        self.history_list.clear()
        results = self.repo.search(query, limit=50)
        
        for record in results:
            text = f"[{record.timestamp.strftime('%Y-%m-%d %H:%M')}] {record.formattedText or record.asrText}"
            item = QListWidgetItem(text[:200])
            item.setData(Qt.ItemDataRole.UserRole, record.formattedText or record.asrText)
            self.history_list.addItem(item)
    
    def _copy_selected(self):
        """Copy selected text to clipboard."""
        item = self.history_list.currentItem()
        if item:
            text = item.data(Qt.ItemDataRole.UserRole)
            from PyQt6.QtWidgets import QApplication
            QApplication.clipboard().setText(text)
