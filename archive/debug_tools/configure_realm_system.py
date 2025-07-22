#!/usr/bin/env python3
"""
Configure realm system with the three available options
"""

import sqlite3

def configure_realm_system():
    """Configure the realm system with practical options"""
    
    # Update the database to add the invitation_method column if it doesn't exist
    conn = sqlite3.connect("minecraft_realm.db")
    cursor = conn.cursor()
    
    # Add invitation_method column if it doesn't exist
    try:
        cursor.execute('ALTER TABLE realm_configs ADD COLUMN invitation_method TEXT DEFAULT "manual_instructions"')
    except sqlite3.OperationalError:
        pass  # Column already exists
    
    # Configure all three options
    guild_id = 872042429472178208  # CARTEL guild ID
    
    # Set default to manual instructions (most reliable)
    cursor.execute('''
        INSERT OR REPLACE INTO realm_configs 
        (guild_id, realm_name, realm_code, auto_invite, invitation_method, updated_at)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    ''', (guild_id, 'CASA CARTEL', 'CARTEL', 1, 'manual_instructions'))
    
    conn.commit()
    conn.close()
    
    print("✅ Realm system configured with manual instructions method")

if __name__ == "__main__":
    configure_realm_system()