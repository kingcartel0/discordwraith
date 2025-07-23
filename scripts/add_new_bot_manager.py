
#!/usr/bin/env python3
"""
Add a new bot manager to the database
"""

import sqlite3
import sys
import os

def add_bot_manager(user_id: int, added_by: int = 1361945247331913850):
    """Add user as bot manager"""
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
            
            # Check if user is already a bot manager
            cursor = conn.execute('SELECT user_id FROM bot_managers WHERE user_id = ?', (user_id,))
            if cursor.fetchone():
                print(f"User {user_id} is already a bot manager")
                return False
            
            # Add the bot manager
            conn.execute('''
                INSERT INTO bot_managers (user_id, added_by)
                VALUES (?, ?)
            ''', (user_id, added_by))
            
            conn.commit()
            print(f"✓ Successfully added user {user_id} as bot manager")
            
            # Verify the addition
            cursor = conn.execute('SELECT * FROM bot_managers ORDER BY added_at DESC')
            managers = cursor.fetchall()
            print(f"Total bot managers: {len(managers)}")
            for manager in managers:
                print(f"  - User ID: {manager[0]}, Added by: {manager[1]}, Added at: {manager[2]}")
            
            return True
            
    except Exception as e:
        print(f"Error adding bot manager: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python add_new_bot_manager.py <user_id>")
        print("Example: python add_new_bot_manager.py 123456789012345678")
        sys.exit(1)
    
    try:
        user_id = int(sys.argv[1])
        add_bot_manager(user_id)
    except ValueError:
        print("Error: User ID must be a valid integer")
        sys.exit(1)
