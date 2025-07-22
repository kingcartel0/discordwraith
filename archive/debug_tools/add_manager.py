#!/usr/bin/env python3
import os
import sys
import sqlite3
import logging
from datetime import datetime

# Add current directory to path
sys.path.insert(0, os.getcwd())

def add_bot_manager():
    """Add user 1361945247331913850 as bot manager"""
    db_file = "verified_users.db"
    
    try:
        with sqlite3.connect(db_file) as conn:
            # Check if bot_managers table exists
            cursor = conn.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='bot_managers'
            """)
            
            if not cursor.fetchone():
                print("Creating bot_managers table...")
                conn.execute('''
                    CREATE TABLE bot_managers (
                        user_id INTEGER PRIMARY KEY,
                        added_by INTEGER NOT NULL,
                        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
            
            # Add the bot manager
            conn.execute('''
                INSERT OR REPLACE INTO bot_managers (user_id, added_by)
                VALUES (?, ?)
            ''', (1361945247331913850, 272659147974148096))
            
            conn.commit()
            print("✓ Successfully added user 1361945247331913850 as bot manager")
            
            # Verify the addition
            cursor = conn.execute('SELECT * FROM bot_managers')
            managers = cursor.fetchall()
            print(f"Total bot managers: {len(managers)}")
            for manager in managers:
                print(f"  - User ID: {manager[0]}, Added by: {manager[1]}, Added at: {manager[2]}")
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    add_bot_manager()