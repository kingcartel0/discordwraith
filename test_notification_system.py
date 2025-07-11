#!/usr/bin/env python3
"""
Test script to demonstrate the Telegram username monitoring notification system
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.telegram_username_monitor import TelegramUsernameMonitor
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Mock Discord bot class to simulate notifications
class MockDiscordBot:
    def __init__(self):
        self.guilds = []
        self.notifications_sent = []
    
    def get_guild(self, guild_id):
        return MockGuild(guild_id)
    
    def add_notification(self, message):
        self.notifications_sent.append(message)
        print(f"📨 Discord Notification Sent: {message}")

class MockGuild:
    def __init__(self, guild_id):
        self.id = guild_id
        self.name = f"Test Guild {guild_id}"
    
    def get_channel(self, channel_id):
        return MockChannel(channel_id)

class MockChannel:
    def __init__(self, channel_id):
        self.id = channel_id
        self.name = f"test-channel-{channel_id}"
    
    async def send(self, embed=None, **kwargs):
        if embed:
            notification = f"#{self.name}: {embed.title} - {embed.description}"
        else:
            notification = f"#{self.name}: {kwargs}"
        
        # This would normally send to Discord
        print(f"✅ Would send to Discord channel #{self.name}:")
        print(f"   📢 {embed.title}")
        print(f"   📝 {embed.description}")
        print(f"   🎨 Color: {embed.color}")
        print(f"   📊 Fields: {len(embed.fields)}")
        for field in embed.fields:
            print(f"     • {field.name}: {field.value}")
        print()
        
        return notification

async def test_notification_system():
    """Test the complete notification system"""
    
    print("🔔 Testing Telegram Username Monitoring Notifications")
    print("=" * 60)
    
    # Initialize the monitor
    monitor = TelegramUsernameMonitor("test_notification_monitor.db")
    
    # Create a mock bot
    mock_bot = MockDiscordBot()
    monitor.bot = mock_bot
    
    # Set up test data
    guild_id = 872042429472178208  # Real guild ID from your Discord server
    channel_id = 1359716142188335104  # Real channel ID from your Discord server
    user_id = 123456789
    test_username = "example_test_user"
    
    print(f"📋 Setting up test environment...")
    print(f"   Guild ID: {guild_id}")
    print(f"   Channel ID: {channel_id}")
    print(f"   Test Username: @{test_username}")
    print()
    
    # Step 1: Configure monitoring
    print("1️⃣ Configuring monitoring for guild...")
    notification_types = ['available', 'taken', 'profile_changes']
    config_success = monitor.configure_guild_monitoring(guild_id, channel_id, notification_types, user_id)
    print(f"   Configuration successful: {config_success}")
    
    # Step 2: Add username to tracking
    print("\n2️⃣ Adding username to tracking...")
    track_success = monitor.add_username_to_track(test_username, guild_id, user_id)
    print(f"   Tracking added: {track_success}")
    
    # Step 3: Simulate username becoming available
    print("\n3️⃣ Simulating username status change (taken → available)...")
    
    # Create realistic status data
    status_data = {
        'username': test_username,
        'status': 'available',
        'confidence': 0.95,
        'method': 'profile_check',
        'checked_at': '2025-07-11T14:30:00Z'
    }
    
    # Send notification
    await monitor.send_username_change_notification(
        guild_id=guild_id,
        username=test_username,
        old_status='taken',
        new_status='available',
        status_data=status_data
    )
    
    # Step 4: Simulate username being taken again
    print("\n4️⃣ Simulating username status change (available → taken)...")
    
    taken_status_data = {
        'username': test_username,
        'status': 'taken',
        'confidence': 0.90,
        'method': 'profile_found',
        'checked_at': '2025-07-11T14:35:00Z',
        'profile_data': {
            'display_name': 'Test User',
            'bio': 'This is a test profile',
            'is_channel': False,
            'verified': False
        }
    }
    
    await monitor.send_username_change_notification(
        guild_id=guild_id,
        username=test_username,
        old_status='available',
        new_status='taken',
        status_data=taken_status_data
    )
    
    # Step 5: Test monitoring loop behavior
    print("\n5️⃣ Testing monitoring loop behavior...")
    
    # Check current tracked usernames
    tracked = monitor.get_tracked_usernames()
    print(f"   Currently tracking {len(tracked)} usernames")
    
    # Show monitoring stats
    stats = monitor.get_monitoring_stats(guild_id)
    print(f"   Guild stats: {stats}")
    
    # Step 6: Cleanup
    print("\n6️⃣ Cleaning up test data...")
    cleanup_success = monitor.remove_username_from_tracking(test_username, guild_id)
    print(f"   Cleanup successful: {cleanup_success}")
    
    print("\n🎉 Notification System Test Complete!")
    print("=" * 60)
    
    print("\n📋 Real-World Operation:")
    print("1. Users configure monitoring with /telegram-monitor configure")
    print("2. Users add usernames with /telegram-monitor add")
    print("3. Background monitoring checks every 5 minutes")
    print("4. When status changes, notifications are sent to Discord channels")
    print("5. Users get real-time alerts when desired usernames become available")
    
    print("\n🔍 What the monitoring system detects:")
    print("• Username becomes available (taken → available)")
    print("• Username becomes taken (available → taken)")
    print("• Profile changes (display name, bio, photo)")
    print("• Account type changes (user → channel/group)")
    print("• Verification status changes")
    
    print("\n📊 Confidence levels:")
    print("• 95%+ = Profile definitely found/not found")
    print("• 80%+ = Strong indication based on web scraping")
    print("• 60%+ = Moderate confidence from indirect methods")
    print("• 40%+ = Low confidence, possible false positive")
    
    return True

if __name__ == "__main__":
    asyncio.run(test_notification_system())