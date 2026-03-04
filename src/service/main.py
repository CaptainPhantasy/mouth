"""Background service entry point."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.service.scheduler import scheduler

def main():
    """Start the background service."""
    print("Starting background service...")
    scheduler.start()
    
    try:
        # Keep running
        import time
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Shutting down...")
        scheduler.stop()

if __name__ == "__main__":
    if "--test" in sys.argv:
        print("Testing scheduler...")
        scheduler.start()
        print("Scheduler started successfully")
        scheduler.stop()
        print("Scheduler stopped successfully")
    else:
        main()
