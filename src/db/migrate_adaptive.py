"""
Database migration for adaptive corrections table.

This migration adds support for the enhanced Vibe Coding feature's
adaptive learning capability.

Run with: python src/db/migrate_adaptive.py
"""
import sqlite3
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger('My_Whisper.migrate_adaptive')


def get_db_path() -> Path:
    """Get the database path."""
    return Path.home() / ".mywhisper" / "mywhisper.db"


def migrate():
    """Add AdaptiveCorrections table to the database."""
    db_path = get_db_path()
    
    if not db_path.exists():
        logger.error(f"Database not found at {db_path}")
        logger.error("Please run the main migration first.")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check if table already exists
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='AdaptiveCorrections'
        """)
        
        if cursor.fetchone():
            logger.info("AdaptiveCorrections table already exists")
            return True
        
        # Create AdaptiveCorrections table
        cursor.execute("""
            CREATE TABLE AdaptiveCorrections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_text TEXT NOT NULL,
                corrected_text TEXT NOT NULL,
                pattern TEXT,
                replacement TEXT,
                frequency INTEGER DEFAULT 1,
                confidence REAL DEFAULT 0.5,
                source TEXT DEFAULT 'user_correction',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(pattern, replacement)
            )
        """)
        
        # Create index for faster lookups
        cursor.execute("""
            CREATE INDEX idx_adaptive_pattern 
            ON AdaptiveCorrections(pattern)
        """)
        
        conn.commit()
        logger.info("AdaptiveCorrections table created successfully")
        return True
        
    except sqlite3.Error as e:
        logger.error(f"Migration failed: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def verify_migration():
    """Verify the migration was successful."""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        logger.info("Database tables:")
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            logger.info(f"  - {table}: {count} rows")
        
        return 'AdaptiveCorrections' in tables
    finally:
        conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logger.info("="*50)
    logger.info("Vibe Coding Adaptive Corrections Migration")
    logger.info("="*50)
    
    success = migrate()
    if success:
        verify_migration()
        logger.info("Migration complete!")
    else:
        logger.error("Migration failed")
