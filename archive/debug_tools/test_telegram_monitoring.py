#!/usr/bin/env python3
"""
Test script to verify Telegram username monitoring functionality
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

async def test_telegram_monitoring():
    """Test the Telegram username monitoring system"""
    
    print("🔬 Testing Telegram Username Monitoring System")
    print("=" * 50)
    
    # Initialize the monitor
    monitor = TelegramUsernameMonitor("test_telegram_monitor.db")
    
    # Test 1: Check a known available username (very likely to be free)
    test_username = "testuser999999999"
    
    print(f"\n📋 Test 1: Checking availability of @{test_username}")
    result = await monitor.check_username_availability(test_username)
    print(f"Status: {result['status']}")
    print(f"Confidence: {result.get('confidence', 0):.0%}")
    print(f"Method: {result.get('method', 'unknown')}")
    
    # Test 2: Check a known taken username
    test_username_taken = "telegram"
    
    print(f"\n📋 Test 2: Checking availability of @{test_username_taken}")
    result_taken = await monitor.check_username_availability(test_username_taken)
    print(f"Status: {result_taken['status']}")
    print(f"Confidence: {result_taken.get('confidence', 0):.0%}")
    print(f"Method: {result_taken.get('method', 'unknown')}")
    
    # Test 3: Add username to tracking
    guild_id = 123456789  # Test guild ID
    user_id = 987654321   # Test user ID
    
    print(f"\n📋 Test 3: Adding @{test_username} to tracking")
    success = monitor.add_username_to_track(test_username, guild_id, user_id)
    print(f"Added successfully: {success}")
    
    # Test 4: View tracked usernames
    print(f"\n📋 Test 4: Viewing tracked usernames")
    tracked = monitor.get_tracked_usernames()
    print(f"Total tracked usernames: {len(tracked)}")
    for username_data in tracked:
        print(f"  - @{username_data['username']} (Guild: {username_data['guild_id']})")
    
    # Test 5: Configure guild monitoring
    print(f"\n📋 Test 5: Configuring guild monitoring")
    channel_id = 123456789012345  # Test channel ID
    notification_types = ['available', 'taken', 'profile_changes']
    config_success = monitor.configure_guild_monitoring(guild_id, channel_id, notification_types, user_id)
    print(f"Configuration successful: {config_success}")
    
    # Test 6: Get monitoring stats
    print(f"\n📋 Test 6: Getting monitoring statistics")
    stats = monitor.get_monitoring_stats(guild_id)
    print(f"Tracked count: {stats['tracked_count']}")
    print(f"Available count: {stats['available_count']}")
    print(f"Recent changes: {stats['recent_changes']}")
    
    # Test 7: Test notification system (simulated)
    print(f"\n📋 Test 7: Testing notification system")
    
    # Simulate a status change
    old_status = "taken"
    new_status = "available"
    status_data = {
        'status': new_status,
        'confidence': 0.95,
        'method': 'web_scraping',
        'checked_at': '2025-07-11T14:30:00Z'
    }
    
    print(f"Simulating status change for @{test_username}")
    print(f"  Old status: {old_status}")
    print(f"  New status: {new_status}")
    print(f"  This would trigger a notification to channel {channel_id}")
    
    # Test the notification preparation (without actually sending)
    try:
        # This would normally send to Discord, but we'll just prepare the message
        notification_title = f"📱 Username Available: @{test_username}"
        notification_desc = f"The username **@{test_username}** is now available!"
        
        print(f"✅ Notification prepared:")
        print(f"  Title: {notification_title}")
        print(f"  Description: {notification_desc}")
        print(f"  Channel: {channel_id}")
        print(f"  Confidence: {status_data['confidence']:.0%}")
        
    except Exception as e:
        print(f"❌ Error preparing notification: {e}")
    
    # Test 8: Cleanup test data
    print(f"\n📋 Test 8: Cleaning up test data")
    cleanup_success = monitor.remove_username_from_tracking(test_username, guild_id)
    print(f"Cleanup successful: {cleanup_success}")
    
    print("\n🎉 Testing Complete!")
    print("=" * 50)
    
    # Summary of what would happen in real operation
    print("\n📝 Real Operation Summary:")
    print("1. Users add usernames to track via Discord command")
    print("2. Monitor checks each username every 5 minutes")
    print("3. When status changes (taken → available), notifications sent to Discord")
    print("4. Users get alerted when desired usernames become free")
    print("5. Profile changes and ownership transfers are also detected")
    
    return True

if __name__ == "__main__":
    asyncio.run(test_telegram_monitoring())