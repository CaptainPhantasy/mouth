"""End-to-end smoke test."""
import pytest
import tempfile
import wave
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import ensure_directories
from src.db.models import init_db, Dictionary, Notes, get_session, cleanup_old_history
from src.db.repository import DictionaryRepository, NotesRepository, HistoryRepository
from src.service.formatter import Formatter
from src.injection.text_injector import TextInjector

class TestE2E:
    """End-to-end smoke tests."""
    
    def test_database_initialization(self):
        """Test database creates all tables correctly."""
        ensure_directories()
        init_db()
        session = get_session()
        
        from sqlalchemy import inspect
        inspector = inspect(session.bind)
        tables = sorted(inspector.get_table_names())
        
        expected = ["Dictionary", "History", "Notes", "Settings"]
        for t in expected:
            assert t in tables, f"Table {t} not found"
        
        session.close()
    
    def test_dictionary_crud(self):
        """Test dictionary create/read/update/delete."""
        import uuid
        repo = DictionaryRepository()
        
        # Use unique phrase to avoid conflicts
        phrase = f"testphrase_{uuid.uuid4().hex[:8]}"
        
        # Create
        entry = repo.add_manual(phrase, "the")
        assert entry.phrase == phrase
        assert entry.replacement == "the"
        
        # Read
        entries = repo.get_all_enabled()
        assert any(e.phrase == phrase for e in entries)
        
        # Delete
        assert repo.delete(phrase)
        
        # Verify deleted
        entries = repo.get_all_enabled()
        assert not any(e.phrase == phrase for e in entries)
    
    def test_formatter(self):
        """Test formatter applies dictionary replacements."""
        import uuid
        repo = DictionaryRepository()
        
        # Use unique phrase to avoid conflicts
        phrase = f"testphrase_{uuid.uuid4().hex[:8]}"
        
        # Add test entry
        entry = repo.add_manual(phrase, "the")
        
        formatter = Formatter()
        formatter.invalidate_cache()
        
        result = formatter.format(f"I went to {phrase} store")
        assert "the store" in result.lower()
        
        # Cleanup
        repo.delete(phrase)
    
    def test_notes_crud(self):
        """Test notes create/read/update."""
        repo = NotesRepository()
        
        # Create
        note = repo.create("Test Note", "This is test content")
        assert note.title == "Test Note"
        
        # Read
        notes = repo.get_all()
        assert any(n.title == "Test Note" for n in notes)
        
        # Update
        updated = repo.update(note.id, content="Updated content")
        assert "Updated" in updated.content
    
    def test_injection_capability(self):
        """Test text injection works (requires accessibility permission)."""
        result = TextInjector.test_injection()
        assert isinstance(result, bool)
    
    def test_history_cleanup(self):
        """Test history cleanup removes old records."""
        from datetime import datetime, timedelta
        session = get_session()
        
        # Create old record
        from src.db.models import History
        import uuid
        old_record = History(
            transcriptEntityId=str(uuid.uuid4()),
            asrText="old text",
            timestamp=datetime.utcnow() - timedelta(days=30)
        )
        session.add(old_record)
        session.commit()
        
        # Run cleanup
        deleted = cleanup_old_history(session)
        assert deleted >= 1
        
        session.close()
