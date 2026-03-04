"""Tests for formatter module."""
import pytest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.service.formatter import Formatter
from src.config import ensure_directories
from src.db.models import init_db, get_session, Dictionary, DictionarySource
from src.db.repository import DictionaryRepository

class TestFormatter:
    """Tests for Formatter class."""
    
    def setup_method(self):
        """Setup test database."""
        ensure_directories()
        init_db()
    
    def test_format_no_dictionary(self):
        """Test formatting with no dictionary entries."""
        f = Formatter()
        f.invalidate_cache()
        result = f.format("Hello world")
        assert result == "Hello world"
    
    def test_format_with_dictionary(self):
        """Test formatting with dictionary entry."""
        import uuid
        repo = DictionaryRepository()
        # Use unique phrase to avoid conflicts
        phrase = f"testphrase_{uuid.uuid4().hex[:8]}"
        repo.add_manual(phrase, "the")
        
        f = Formatter()
        f.invalidate_cache()
        
        result = f.format(f"I went to {phrase} store")
        assert "the store" in result.lower()
        
        # Cleanup
        repo.delete(phrase)
    
    def test_format_case_insensitive(self):
        """Test case-insensitive replacement."""
        import uuid
        repo = DictionaryRepository()
        # Use unique phrase to avoid conflicts
        phrase = f"testphrase_{uuid.uuid4().hex[:8]}"
        repo.add_manual(phrase, "the")
        
        f = Formatter()
        f.invalidate_cache()
        
        # Test with uppercase version of phrase
        result = f.format(f"{phrase.upper()} big house")
        assert "the" in result.lower()
        
        # Cleanup
        repo.delete(phrase)
    
    def test_invalidate_cache(self):
        """Test cache invalidation."""
        # Test with basic formatter (not vibe) since vibe uses different caching
        f = Formatter(use_vibe=False)
        assert not f._cache_valid
        f.format("test")
        assert f._cache_valid
        f.invalidate_cache()
        assert not f._cache_valid
