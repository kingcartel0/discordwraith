#!/usr/bin/env python3

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.telegram_username_monitor import TelegramUsernameMonitor
import logging
import discord
from discord.ext import commands

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Create a mock bot class to test notifications
class MockBot:
    def __init__(self):
        self.guilds = {}
        self.channels = {}
        
    def get_guild(self, guild_id):
        class MockGuild:
            def __init__(self, guild_id):
                self.id = guild_id
                self.name = "Test Guild"
                
            def get_channel(self, channel_id):
                class MockChannel:
                    def __init__(self, channel_id):
                        self.id = channel_id
                        self.name = "telegram-monitor"
                        
                    async def send(self, *args, **kwargs):
                        logger.info(f"NOTIFICATION SENT TO CHANNEL {self.id}!")
                        logger.info(f"Message: {args}")
                        logger.info(f"Embed: {kwargs.get('embed')}")
                        if 'embed' in kwargs:
                            embed = kwargs['embed']
                            logger.info(f"Embed title: {embed.title}")
                            logger.info(f"Embed description: {embed.description}")
                        return True
                        
                return MockChannel(channel_id)
                
        return MockGuild(guild_id)

async def test_force_notification():
    """Force a notification test"""
    
    # Initialize the monitoring system
    monitor = TelegramUsernameMonitor()
    
    # Create a mock bot
    monitor.bot = MockBot()
    
    # Test guild ID (CARTEL server)
    guild_id = 872042429472178208
    test_username = "somberwraith"
    
    logger.info("Testing forced notification...")
    
    # Test sending a notification directly
    test_status = {
        'username': test_username,
        'status': 'available',
        'method': 'test',
        'confidence': 1.0,
        'checked_at': '2025-07-11T15:40:00.000000'
    }
    
    await monitor.send_username_change_notification(
        guild_id, 
        test_username, 
        'taken', 
        'available', 
        test_status
    )
    
    logger.info("Notification test completed")
    
    # Clean up
    await monitor.stop_monitoring()

if __name__ == "__main__":
    asyncio.run(test_force_notification())