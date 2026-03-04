"""UI entry point for testing."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.main import main

if __name__ == "__main__":
    if "--test-ui" in sys.argv:
        print("UI test mode - launching application...")
    main()
