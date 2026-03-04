"""Tests for scheduler module."""
import pytest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.service.scheduler import Scheduler

class TestScheduler:
    """Tests for Scheduler class."""
    
    def test_init(self):
        """Test scheduler initialization."""
        s = Scheduler()
        assert not s._started
    
    def test_start_stop(self):
        """Test scheduler start and stop."""
        s = Scheduler()
        s.start()
        assert s._started
        s.stop()
        assert not s._started
    
    def test_start_idempotent(self):
        """Test that start is idempotent."""
        s = Scheduler()
        s.start()
        s.start()  # Should not raise
        assert s._started
        s.stop()
