"""Tests for text injection module."""
import pytest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.injection.text_injector import TextInjector

class TestTextInjector:
    """Tests for TextInjector class."""
    
    def test_inject_returns_bool(self):
        """Test that inject returns a boolean."""
        result = TextInjector.inject("test")
        assert isinstance(result, bool)
    
    def test_test_injection_returns_bool(self):
        """Test that test_injection returns a boolean."""
        result = TextInjector.test_injection()
        assert isinstance(result, bool)
