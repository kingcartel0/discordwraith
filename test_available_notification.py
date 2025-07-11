#!/usr/bin/env python3

import asyncio
import sqlite3
import sys
import os

# Add the project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.telegram_username_monitor import TelegramUsernameMonitor

async def test_available_notification():
    """Test notification when username becomes available"""
    
    # Initialize monitor
    monitor = TelegramUsernameMonitor()
    
    # Create a mock bot class for testing
    class MockBot:
        def __init__(self):
            self.guilds = []
            
        def get_guild(self, guild_id):
            return MockGuild(guild_id)
    
    class MockGuild:
        def __init__(self, guild_id):
            self.id = guild_id
            self.name = "CARTEL"
            
        def get_channel(self, channel_id):
            return MockChannel(channel_id)
    
    class MockChannel:
        def __init__(self, channel_id):
            self.id = channel_id
            self.name = "┇_logs"
            
        async def send(self, **kwargs):
            print(f"✅ NOTIFICATION SENT TO CHANNEL!")
            if 'embed' in kwargs:
                embed = kwargs['embed']
                print(f"Title: {embed.title}")
                print(f"Description: {embed.description}")
                print(f"Color: {embed.color}")
                return True
            return True
    
    # Set up mock bot
    monitor.bot = MockBot()
    
    # Set up test data in database
    conn = sqlite3.connect('telegram_username_monitor.db')
    cursor = conn.cursor()
    
    # Insert test username that is currently 'taken'
    cursor.execute('''
        INSERT OR REPLACE INTO username_tracking 
        (username, status, guild_id, added_by, last_checked) 
        VALUES (?, ?, ?, ?, datetime('now'))
    ''', ('testuser_available', 'taken', 872042429472178208, 1361945247331913850))
    
    conn.commit()
    conn.close()
    
    print("🔄 Testing 'taken' -> 'available' notification...")
    
    # Simulate status change to available
    status_data = {
        'username': 'testuser_available',
        'status': 'available',
        'method': 'test',
        'confidence': 1.0
    }
    
    # Test the notification system
    try:
        await monitor.update_username_status('testuser_available', 872042429472178208, status_data, 'taken')
        print("✅ Notification test completed successfully!")
        
        # Check if change was recorded
        conn = sqlite3.connect('telegram_username_monitor.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM username_changes WHERE old_username = ? ORDER BY change_timestamp DESC LIMIT 1', ('testuser_available',))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            print(f"✅ Change recorded: {result[6]} at {result[5]}")
        else:
            print("❌ No change recorded")
            
    except Exception as e:
        print(f"❌ Error testing notification: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_available_notification())