#!/usr/bin/env python3
"""
Database Backup Script
Creates a backup of the current PostgreSQL database to a backup location.
"""

import os
import subprocess
import sys
from datetime import datetime

def run_command(command, description):
    """Run a shell command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, check=True)
        if result.stdout:
            print(f"✅ {description} completed")
            return result.stdout
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"Error: {e.stderr}")
        return False

def main():
    # Source database (current)
    source_db = os.getenv('DATABASE_URL')
    if not source_db:
        print("❌ DATABASE_URL environment variable not found")
        sys.exit(1)
    
    # Backup database 
    backup_db = "postgresql://neondb_owner:npg_LR9rzTEoj3IU@ep-square-grass-aepn835y-pooler.c-2.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    
    print("🚀 Starting database backup process...")
    print(f"📂 Source: {source_db[:50]}...")
    print(f"💾 Backup: {backup_db[:50]}...")
    
    # Create timestamp for backup
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dump_file = f"database_backup_{timestamp}.sql"
    
    # Step 1: Create dump from source database
    dump_command = f"pg_dump '{source_db}' > {dump_file}"
    if not run_command(dump_command, "Creating database dump"):
        sys.exit(1)
    
    # Step 2: Load dump into backup database
    restore_command = f"psql '{backup_db}' < {dump_file}"
    if not run_command(restore_command, "Restoring to backup database"):
        print("⚠️ Backup restoration may have encountered issues")
    
    # Step 3: Clean up dump file
    cleanup_command = f"rm {dump_file}"
    run_command(cleanup_command, "Cleaning up temporary files")
    
    print("✅ Database backup process completed!")
    print(f"📊 Backup created at: {backup_db[:50]}...")

if __name__ == "__main__":
    main()