"""Tests for transcriber module."""
import pytest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.service.transcriber import Transcriber

class TestTranscriber:
    """Tests for Transcriber class."""
    
    def test_init(self):
        """Test transcriber initialization."""
        t = Transcriber(model_name="base")
        assert t.model_name == "base"
        assert t._model is None
    
    def test_calc_avg_logprob_empty(self):
        """Test logprob calculation with empty segments."""
        t = Transcriber()
        result = {"segments": []}
        assert t._calc_avg_logprob(result) == 0.0
    
    def test_calc_avg_logprob_with_segments(self):
        """Test logprob calculation with segments."""
        t = Transcriber()
        result = {
            "segments": [
                {"avg_logprob": -0.5},
                {"avg_logprob": -0.3},
            ]
        }
        assert t._calc_avg_logprob(result) == pytest.approx(-0.4)
    
    def test_get_transcript_text(self):
        """Test text extraction from result."""
        t = Transcriber()
        result = {
            "segments": [
                {"text": "  Hello  "},
                {"text": "world  "},
            ]
        }
        assert t.get_transcript_text(result) == "Hello world"
