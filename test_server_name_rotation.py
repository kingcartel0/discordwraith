#!/usr/bin/env python3
"""
Test script to verify server name rotation functionality
"""

import sqlite3
import asyncio
from datetime import datetime, timedelta

def test_rotation_logic():
    """Test the rotation logic with current database state"""
    print("=== Testing Server Name Rotation Logic ===")
    
    # Connect to database
    conn = sqlite3.connect('server_names.db')
    cursor = conn.cursor()
    
    # Get current guild config
    cursor.execute('''
        SELECT guild_id, rotation_enabled, rotation_interval_hours, current_name_index, 
               last_rotation, rotation_mode 
        FROM guild_name_config 
        WHERE guild_id = 872042429472178208
    ''')
    
    config = cursor.fetchone()
    if not config:
        print("No guild configuration found!")
        return
    
    guild_id, enabled, interval, current_index, last_rotation, mode = config
    print(f"Guild Config: Enabled={enabled}, Interval={interval}h, Current Index={current_index}, Mode={mode}")
    print(f"Last Rotation: {last_rotation}")
    
    # Get active names
    cursor.execute('''
        SELECT name_text, name_order 
        FROM server_names 
        WHERE guild_id = ? AND is_active = TRUE 
        ORDER BY name_order ASC
    ''', (guild_id,))
    
    names_data = cursor.fetchall()
    names = [row[0] for row in names_data]
    print(f"Active Names: {names}")
    print(f"Names with order: {names_data}")
    
    if not names:
        print("No active names found!")
        return
    
    # Test rotation logic
    print(f"\n=== Testing Rotation Logic ===")
    print(f"Current index: {current_index}")
    print(f"Number of names: {len(names)}")
    
    # Calculate next index
    if mode == 'sequential':
        next_index = (current_index + 1) % len(names)
    else:
        next_index = 0  # For random, we'll just use 0 for testing
    
    print(f"Next index would be: {next_index}")
    
    if next_index < len(names):
        next_name = names[next_index]
        print(f"Next name would be: '{next_name}'")
    else:
        print("ERROR: Next index is out of bounds!")
    
    # Test if rotation should happen now
    try:
        last_time = datetime.fromisoformat(last_rotation.replace('Z', '+00:00'))
        current_time = datetime.now()
        time_diff = current_time - last_time
        should_rotate = time_diff.total_seconds() >= (interval * 3600)
        
        print(f"\n=== Timing Check ===")
        print(f"Last rotation: {last_time}")
        print(f"Current time: {current_time}")
        print(f"Time since last rotation: {time_diff}")
        print(f"Should rotate now: {should_rotate}")
        
        # Show when next rotation would happen
        next_rotation_time = last_time + timedelta(hours=interval)
        print(f"Next rotation scheduled for: {next_rotation_time}")
        
    except Exception as e:
        print(f"Error checking rotation time: {e}")
    
    conn.close()

def test_add_name_logic():
    """Test the add name logic"""
    print("\n=== Testing Add Name Logic ===")
    
    conn = sqlite3.connect('server_names.db')
    cursor = conn.cursor()
    
    # Count active names
    cursor.execute('''
        SELECT COUNT(*) FROM server_names 
        WHERE guild_id = 872042429472178208 AND is_active = TRUE
    ''')
    active_count = cursor.fetchone()[0]
    print(f"Active names count: {active_count}")
    
    # Count all names
    cursor.execute('''
        SELECT COUNT(*) FROM server_names 
        WHERE guild_id = 872042429472178208
    ''')
    total_count = cursor.fetchone()[0]
    print(f"Total names count: {total_count}")
    
    # This simulates the logic in add_server_name
    is_first_name = active_count == 0
    print(f"Would trigger automatic name change: {is_first_name}")
    
    conn.close()

if __name__ == "__main__":
    test_rotation_logic()
    test_add_name_logic()