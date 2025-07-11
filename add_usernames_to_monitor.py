#!/usr/bin/env python3

import sqlite3
import sys
import os

# Add the project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def add_usernames_to_monitor():
    """Add a list of unique, single-word usernames to monitor"""
    
    # List of unique, single-word, original usernames
    usernames = [
        'quantum',
        'velocity',
        'phoenix',
        'nexus',
        'aurora',
        'cipher',
        'eclipse',
        'horizon',
        'infinity',
        'matrix',
        'nova',
        'orbit',
        'pulse',
        'spectrum',
        'storm',
        'thunder',
        'vertex',
        'vortex',
        'zenith',
        'blaze',
        'cosmic',
        'divine',
        'eternal',
        'fierce',
        'galaxy',
        'legend',
        'mystic',
        'primal',
        'radiant',
        'shadow',
        'stellar',
        'titan',
        'ultra',
        'void',
        'waves',
        'xeno',
        'zephyr',
        'apex',
        'bolt',
        'crystal',
        'delta',
        'ember',
        'flux',
        'ghost',
        'havoc',
        'impact',
        'jade',
        'karma',
        'lunar',
        'magma',
        'neon',
        'omega',
        'prism',
        'quartz',
        'rebel',
        'sonic',
        'torch',
        'urban',
        'viral',
        'wild',
        'xray',
        'zero'
    ]
    
    guild_id = 872042429472178208  # CARTEL guild ID
    added_by = 1361945247331913850  # Bot manager ID
    
    # Connect to database
    conn = sqlite3.connect('telegram_username_monitor.db', timeout=30)
    cursor = conn.cursor()
    
    added_count = 0
    skipped_count = 0
    
    for username in usernames:
        try:
            # Check if already tracking
            cursor.execute('''
                SELECT id FROM username_tracking 
                WHERE username = ? AND guild_id = ?
            ''', (username, guild_id))
            
            if cursor.fetchone():
                print(f"⚠️  {username} - already being tracked")
                skipped_count += 1
                continue
            
            # Add to tracking
            cursor.execute('''
                INSERT INTO username_tracking 
                (username, status, guild_id, added_by) 
                VALUES (?, 'unknown', ?, ?)
            ''', (username, guild_id, added_by))
            
            print(f"✅ {username} - added to monitoring")
            added_count += 1
            
        except Exception as e:
            print(f"❌ {username} - error: {e}")
            continue
    
    conn.commit()
    conn.close()
    
    print(f"\n📊 Summary:")
    print(f"   Added: {added_count} usernames")
    print(f"   Skipped: {skipped_count} usernames")
    print(f"   Total processed: {len(usernames)} usernames")
    
    if added_count > 0:
        print(f"\n🔄 The monitoring system will check these usernames every 5 minutes")
        print(f"📢 Notifications will be sent to #┇_logs when usernames become available")

if __name__ == "__main__":
    add_usernames_to_monitor()