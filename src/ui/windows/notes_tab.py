"""Notes workspace tab."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QListWidget, QListWidgetItem, QLineEdit
)
from PyQt6.QtCore import Qt

from src.config import DesignTokens
from src.db.repository import NotesRepository

class NotesTab(QWidget):
    """Notes workspace tab."""
    
    def __init__(self):
        super().__init__()
        self.repo = NotesRepository()
        self._current_note_id = None
        self._setup_ui()
        self._load_notes()
    
    def _setup_ui(self):
        """Setup UI components."""
        layout = QHBoxLayout(self)
        
        # Notes list (left panel)
        left_panel = QVBoxLayout()
        
        header = QHBoxLayout()
        label = QLabel("Notes")
        label.setStyleSheet(f"font-size: {DesignTokens.FONT_SIZE_BODY_LG}; font-weight: 500;")
        header.addWidget(label)
        
        new_btn = QPushButton("New")
        new_btn.clicked.connect(self._new_note)
        header.addWidget(new_btn)
        
        left_panel.addLayout(header)
        
        self.note_list = QListWidget()
        self.note_list.currentItemChanged.connect(self._on_note_selected)
        left_panel.addWidget(self.note_list)
        
        # Actions
        action_layout = QHBoxLayout()
        
        delete_btn = QPushButton("Delete")
        delete_btn.clicked.connect(self._delete_note)
        action_layout.addWidget(delete_btn)
        
        left_panel.addLayout(action_layout)
        
        layout.addLayout(left_panel, 1)
        
        # Editor (right panel)
        right_panel = QVBoxLayout()
        
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Note title")
        self.title_input.textChanged.connect(self._on_content_changed)
        right_panel.addWidget(self.title_input)
        
        self.editor = QTextEdit()
        self.editor.setPlaceholderText("Start typing...")
        self.editor.textChanged.connect(self._on_content_changed)
        right_panel.addWidget(self.editor)
        
        # Save status
        self.status_label = QLabel("Ready")
        right_panel.addWidget(self.status_label)
        
        layout.addLayout(right_panel, 3)
    
    def _load_notes(self):
        """Load notes from database."""
        self.note_list.clear()
        notes = self.repo.get_all()
        
        for note in notes:
            title = note.title or "Untitled"
            preview = note.contentPreview or ""
            item = QListWidgetItem(f"{title}")
            item.setData(Qt.ItemDataRole.UserRole, note.id)
            self.note_list.addItem(item)
    
    def _on_note_selected(self, current, previous):
        """Handle note selection."""
        if current:
            note_id = current.data(Qt.ItemDataRole.UserRole)
            self._load_note(note_id)
    
    def _load_note(self, note_id: int):
        """Load a note into the editor."""
        notes = self.repo.get_all()
        for note in notes:
            if note.id == note_id:
                self._current_note_id = note_id
                self.title_input.blockSignals(True)
                self.title_input.setText(note.title or "")
                self.title_input.blockSignals(False)
                
                self.editor.blockSignals(True)
                self.editor.setPlainText(note.content or "")
                self.editor.blockSignals(False)
                
                self.status_label.setText(f"Loaded note {note_id}")
                break
    
    def _new_note(self):
        """Create a new note."""
        note = self.repo.create("Untitled", "")
        self._load_notes()
        self._load_note(note.id)
    
    def _delete_note(self):
        """Delete the current note."""
        if self._current_note_id:
            self.repo.update(self._current_note_id, isDeleted=True)
            self._current_note_id = None
            self._load_notes()
            self.title_input.clear()
            self.editor.clear()
    
    def _on_content_changed(self):
        """Auto-save on content change."""
        if self._current_note_id:
            title = self.title_input.text()
            content = self.editor.toPlainText()
            self.repo.update(self._current_note_id, title=title, content=content)
            self.status_label.setText("Saved")
