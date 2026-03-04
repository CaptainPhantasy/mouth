"""Database migration script."""
import sys
import sqlite3
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.db import models
from src.config import ensure_directories, DB_PATH

logger = logging.getLogger('My_Whisper.migrate')

def migrate():
    """Run database migrations."""
    logger.info(f"Initializing database at {DB_PATH}")
    ensure_directories()
    
    # First, run SQLAlchemy model creation (creates new tables)
    engine = models.init_db()
    
    # Then, run manual migrations for column additions
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get existing columns
    cursor.execute('PRAGMA table_info(History)')
    existing_columns = {row[1] for row in cursor.fetchall()}
    
    # Add missing columns (for schema upgrades)
    column_migrations = [
        ('History', 'hotkey', 'VARCHAR(50)'),
        ('History', 'hotkeyLabel', 'VARCHAR(20)'),
    ]
    
    for table, col_name, col_type in column_migrations:
        if col_name not in existing_columns:
            logger.debug(f"Adding column: {table}.{col_name}")
            cursor.execute(f'ALTER TABLE {table} ADD COLUMN {col_name} {col_type}')
    
    # Create indexes if not exist
    indexes = [
        ('ix_history_hotkey', 'History(hotkey)'),
    ]
    
    for idx_name, idx_def in indexes:
        try:
            cursor.execute(f'CREATE INDEX IF NOT EXISTS {idx_name} ON {idx_def}')
        except sqlite3.OperationalError:
            pass  # Index already exists
    
    conn.commit()
    conn.close()
    
    # Verify tables
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = sorted(inspector.get_table_names())
    
    expected = ["Dictionary", "History", "Notes", "Settings"]
    success = True
    for t in expected:
        if t in tables:
            logger.info(f"Table '{t}' ready")
        else:
            logger.error(f"Table '{t}' FAILED")
            success = False
    
    if success:
        logger.info(f"Migration complete. Tables: {', '.join(tables)}")
        return 0
    return 1

if __name__ == "__main__":
    sys.exit(migrate())
