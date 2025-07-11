#!/usr/bin/env python3
"""
Test script showing how the Telegram monitoring system works in practice with a real Discord bot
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

async def demonstrate_live_system():
    """Demonstrate how the live monitoring system works"""
    
    print("🎯 Live Telegram Username Monitoring System Demo")
    print("=" * 55)
    
    # Initialize the monitor (this connects to the same database as the bot)
    monitor = TelegramUsernameMonitor()
    
    # Check current system status
    print("\n📊 System Status:")
    print(f"   Database: {monitor.db_path}")
    print(f"   Monitoring Active: {monitor.monitoring_active}")
    
    # Show current tracked usernames across all guilds
    all_tracked = monitor.get_tracked_usernames()
    print(f"   Total Tracked Usernames: {len(all_tracked)}")
    
    # Show guild configurations
    print("\n⚙️  Guild Configurations:")
    
    # Check a specific guild (using your actual guild ID)
    guild_id = 872042429472178208
    guild_config = monitor.get_guild_monitoring_config(guild_id)
    
    if guild_config:
        print(f"   Guild {guild_id}:")
        print(f"   └ Channel ID: {guild_config.get('monitoring_channel_id', 'Not set')}")
        print(f"   └ Notification Types: {guild_config.get('notification_types', [])}")
        print(f"   └ Check Interval: {guild_config.get('check_interval', 300)} seconds")
        print(f"   └ Max Tracked: {guild_config.get('max_tracked_usernames', 50)}")
    else:
        print(f"   Guild {guild_id}: No configuration found")
    
    # Show current tracking for this guild
    guild_tracked = monitor.get_guild_tracked_usernames(guild_id)
    print(f"   └ Currently Tracking: {len(guild_tracked)} usernames")
    
    for username_data in guild_tracked[:5]:  # Show first 5
        print(f"     • @{username_data['username']} - Status: {username_data['status']}")
    
    # Show how the monitoring loop works
    print("\n🔄 Monitoring Loop Process:")
    print("   1. Every 5 minutes, check all tracked usernames")
    print("   2. For each username, check if it's available or taken")
    print("   3. If status changed, send Discord notification")
    print("   4. Store change in database for history")
    
    # Show what happens when a username becomes available
    print("\n📢 Notification Process:")
    print("   When @username becomes available:")
    print("   ├ 🟢 Green embed: 'Username Available!'")
    print("   ├ 📝 Description: 'The username @username is now available for registration!'")
    print("   ├ 📊 Shows confidence level (95%+)")
    print("   ├ 🔍 Shows detection method (profile_check, web_scraping, etc.)")
    print("   └ 📍 Sent to configured Discord channel")
    
    print("\n   When @username becomes taken:")
    print("   ├ 🔴 Red embed: 'Username Taken'")
    print("   ├ 📝 Description: 'The username @username has been taken by someone'")
    print("   ├ 👤 Shows profile info if available (name, type)")
    print("   └ 📍 Sent to configured Discord channel")
    
    # Show Discord commands available
    print("\n💬 Discord Commands Available:")
    print("   /telegram-monitor dashboard - View monitoring overview")
    print("   /telegram-monitor add <username> - Add username to track")
    print("   /telegram-monitor remove <username> - Stop tracking username")
    print("   /telegram-monitor configure - Set up monitoring channel")
    print("   /telegram-monitor check <username> - Check username status now")
    print("   /telegram-monitor history <username> - View change history")
    
    # Show confidence levels
    print("\n📈 Confidence Levels:")
    print("   95%+ = Profile definitely found/not found")
    print("   80%+ = Strong indication based on web scraping")
    print("   60%+ = Moderate confidence from indirect methods")
    print("   40%+ = Low confidence, possible false positive")
    
    # Check if monitoring is currently active
    print("\n🔍 Current Monitoring Status:")
    if monitor.monitoring_active:
        print("   ✅ Monitoring is ACTIVE")
        print("   ├ Background task checking usernames every 5 minutes")
        print("   ├ Discord notifications being sent when changes detected")
        print("   └ All tracked usernames being monitored continuously")
    else:
        print("   ❌ Monitoring is INACTIVE")
        print("   └ No background monitoring is occurring")
    
    print("\n🎉 Demo Complete!")
    print("=" * 55)
    
    return True

if __name__ == "__main__":
    asyncio.run(demonstrate_live_system())