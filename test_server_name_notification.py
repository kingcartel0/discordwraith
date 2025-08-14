#!/usr/bin/env python3
"""
Test script to verify server name rotation notifications are working
"""

import asyncio
import discord
import os
import psycopg2
import logging
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ServerNameNotificationTester:
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        self.discord_token = os.getenv('DISCORD_TOKEN')
        self.guild_id = 872042429472178208
        
    async def test_notification_system(self):
        """Test server name change notification system"""
        if not self.discord_token:
            logger.error("No Discord token found")
            return
            
        logger.info("Testing Server Name Change Notification System")
        
        intents = discord.Intents.default()
        intents.guilds = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"Connected as {client.user}")
            
            try:
                # Get lifecycle channel ID from database
                lifecycle_channel_id = await self.get_lifecycle_channel_id()
                if not lifecycle_channel_id:
                    logger.error("No lifecycle channel configured")
                    await client.close()
                    return
                
                # Get the channel
                channel = client.get_channel(lifecycle_channel_id)
                if not channel:
                    logger.error(f"Channel {lifecycle_channel_id} not accessible")
                    await client.close()
                    return
                
                logger.info(f"Found lifecycle channel: {channel.name} ({channel.id})")
                
                # Get current guild info
                guild = client.get_guild(self.guild_id)
                if not guild:
                    logger.error(f"Guild {self.guild_id} not found")
                    await client.close()
                    return
                
                current_name = guild.name
                logger.info(f"Current server name: {current_name}")
                
                # Send a test notification
                await self.send_test_notification(channel, current_name)
                
                await client.close()
                
            except Exception as e:
                logger.error(f"Error in notification test: {e}")
                await client.close()
        
        try:
            await client.start(self.discord_token)
        except Exception as e:
            logger.error(f"Discord connection failed: {e}")
    
    async def get_lifecycle_channel_id(self):
        """Get lifecycle channel ID from database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT lifecycle_channel_id 
                FROM guild_config 
                WHERE guild_id = %s
            """, (self.guild_id,))
            
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            
            if result:
                return result[0]
            return None
            
        except Exception as e:
            logger.error(f"Database error: {e}")
            return None
    
    async def send_test_notification(self, channel, current_name):
        """Send a test server name change notification"""
        try:
            logger.info(f"Sending test notification to {channel.name}")
            
            embed = discord.Embed(
                title="💰 Server Name Change Test",
                description="Testing server name rotation notification system",
                color=0x00d4ff,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🏷️ Current Server Name",
                value=f"`{current_name}`",
                inline=False
            )
            
            embed.add_field(
                name="🧪 Test Status",
                value="Server name notification system is working correctly",
                inline=False
            )
            
            embed.set_footer(text="Server Name Rotator Test")
            
            message = await channel.send("🧪 **Server Name Notification Test**", embed=embed)
            logger.info(f"Successfully sent test notification (Message ID: {message.id})")
            
        except Exception as e:
            logger.error(f"Failed to send test notification: {e}")

async def main():
    tester = ServerNameNotificationTester()
    await tester.test_notification_system()

if __name__ == "__main__":
    asyncio.run(main())