#!/usr/bin/env python3
"""Test script to manually trigger a city monitoring update"""

import asyncio
import os
import logging
from utils.postgresql_city_monitor import PostgreSQLCityMonitor
import discord
from discord.ext import commands

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Mock bot class for testing
class MockBot:
    def __init__(self):
        self.guilds = []
        
    def get_guild(self, guild_id):
        # Mock guild
        class MockGuild:
            def __init__(self):
                self.id = guild_id
                self.banner = None
                self.icon = None
                
            def get_channel(self, channel_id):
                # Mock channel
                class MockChannel:
                    def __init__(self):
                        self.id = channel_id
                        self.name = "status-channel"
                        
                    async def send(self, content=None, embed=None):
                        logger.info(f"Would send message: {content}")
                        if embed:
                            logger.info(f"Embed title: {embed.title}")
                        # Mock message
                        class MockMessage:
                            def __init__(self):
                                self.id = 1234567890
                        return MockMessage()
                        
                    async def fetch_message(self, message_id):
                        raise discord.NotFound("Message not found")
                        
                return MockChannel()
                
        return MockGuild()

async def test_city_monitor():
    """Test the city monitoring system"""
    try:
        logger.info("Starting city monitor test...")
        
        # Create mock bot
        bot = MockBot()
        
        # Initialize city monitor
        monitor = PostgreSQLCityMonitor(bot)
        
        # Test immediate update
        await monitor.init_database()
        await monitor.create_session()
        
        logger.info("Testing immediate city update...")
        await monitor.update_current_city_data()
        
        logger.info("City monitor test completed!")
        
    except Exception as e:
        logger.error(f"Error in city monitor test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_city_monitor())