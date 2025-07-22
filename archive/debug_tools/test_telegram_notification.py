#!/usr/bin/env python3

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.telegram_username_monitor import TelegramUsernameMonitor
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_notification_system():
    """Test the notification system with a simulated username change"""
    
    # Initialize the monitoring system
    monitor = TelegramUsernameMonitor()
    
    # Test guild ID (CARTEL server)
    guild_id = 872042429472178208
    test_username = "somberwraith"
    
    # Check if guild is configured
    logger.info("Checking guild configuration...")
    config = monitor.get_guild_monitoring_config(guild_id)
    if config:
        logger.info(f"Guild {guild_id} configuration: {config}")
    else:
        logger.warning(f"Guild {guild_id} not configured for monitoring")
        
        # Try to configure it with a test channel
        logger.info("Attempting to configure guild with test channel...")
        # Look for telegram-monitor channel or similar
        test_channel_id = 1372689943775936714  # This should be the actual channel ID
        success = monitor.configure_guild_monitoring(
            guild_id, 
            test_channel_id, 
            ['available', 'taken'], 
            0
        )
        
        if success:
            logger.info(f"Successfully configured guild {guild_id} with channel {test_channel_id}")
            config = monitor.get_guild_monitoring_config(guild_id)
            logger.info(f"New configuration: {config}")
        else:
            logger.error("Failed to configure guild")
            return
    
    # Check current status of the username
    logger.info(f"Checking current status of {test_username}...")
    current_status = await monitor.check_username_availability(test_username)
    logger.info(f"Current status: {current_status}")
    
    # Get tracked usernames
    tracked = monitor.get_guild_tracked_usernames(guild_id)
    logger.info(f"Tracked usernames for guild {guild_id}: {tracked}")
    
    # If the username is not tracked, add it
    if not any(u['username'] == test_username for u in tracked):
        logger.info(f"Adding {test_username} to tracking...")
        success = monitor.add_username_to_track(test_username, guild_id, 0)
        if success:
            logger.info(f"Successfully added {test_username} to tracking")
        else:
            logger.error(f"Failed to add {test_username} to tracking")
    
    # Test notification by simulating a status change
    logger.info("Testing notification system...")
    
    # Check if we have a bot instance
    if hasattr(monitor, 'bot') and monitor.bot:
        logger.info("Bot instance available for notifications")
        
        # Test sending a notification
        await monitor.send_username_change_notification(
            guild_id, 
            test_username, 
            'taken', 
            'available', 
            current_status
        )
        
        logger.info("Notification test completed")
    else:
        logger.warning("No bot instance available - notifications won't work")
    
    # Clean up
    await monitor.stop_monitoring()

if __name__ == "__main__":
    asyncio.run(test_notification_system())