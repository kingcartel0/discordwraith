#!/usr/bin/env python3
"""
Backup all SQLite databases before migration
Creates compressed backups with timestamps
"""

import os
import shutil
import sqlite3
import tarfile
import logging
from datetime import datetime
import glob

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def backup_sqlite_databases():
    """Create backup of all SQLite databases"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = f"sqlite_backup_{timestamp}"
    
    try:
        os.makedirs(backup_dir, exist_ok=True)
        logger.info(f"Created backup directory: {backup_dir}")
        
        # Find all .db files
        db_files = glob.glob("**/*.db", recursive=True)
        backed_up = 0
        
        for db_file in db_files:
            if os.path.exists(db_file) and os.path.getsize(db_file) > 0:
                try:
                    # Test database integrity
                    conn = sqlite3.connect(db_file)
                    conn.execute("PRAGMA integrity_check")
                    conn.close()
                    
                    # Copy to backup directory
                    backup_path = os.path.join(backup_dir, os.path.basename(db_file))
                    shutil.copy2(db_file, backup_path)
                    logger.info(f"Backed up: {db_file}")
                    backed_up += 1
                    
                except Exception as e:
                    logger.warning(f"Failed to backup {db_file}: {e}")
        
        # Create compressed archive
        archive_name = f"{backup_dir}.tar.gz"
        with tarfile.open(archive_name, "w:gz") as tar:
            tar.add(backup_dir, arcname=os.path.basename(backup_dir))
        
        # Remove uncompressed backup directory
        shutil.rmtree(backup_dir)
        
        logger.info(f"Created backup archive: {archive_name}")
        logger.info(f"Backed up {backed_up} SQLite databases")
        
        return archive_name
        
    except Exception as e:
        logger.error(f"Backup failed: {e}")
        return None

if __name__ == "__main__":
    backup_sqlite_databases()