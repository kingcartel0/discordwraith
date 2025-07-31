#!/usr/bin/env python3
"""
Test script to verify lifecycle notifications are reaching Discord channels
"""
import asyncio
import discord
import os
import psycopg2
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class LifecycleNotificationTester:
    def __init__(self):
        self.bot_token = os.getenv('BOT_TOKEN')
        self.db_url = os.getenv('DATABASE_URL')
        self.guild_id = 872042429472178208
        self.lifecycle_channel_id = 1328948377810894858
        
    async def test_notification_sending(self):
        """Test sending a lifecycle notification directly"""
        # Set up Discord client
        intents = discord.Intents.default()
        intents.guilds = True
        intents.message_content = True
        
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            # Get the guild and channel
            guild = client.get_guild(self.guild_id)
            if not guild:
                logger.error(f"❌ Could not find guild {self.guild_id}")
                await client.close()
                return
                
            logger.info(f"🎯 Found guild: {guild.name}")
            
            # Get the lifecycle channel
            channel = guild.get_channel(self.lifecycle_channel_id)
            if not channel:
                logger.error(f"❌ Could not find lifecycle channel {self.lifecycle_channel_id}")
                await client.close()
                return
                
            logger.info(f"📢 Found lifecycle channel: {channel.name}")
            
            # Check bot permissions
            perms = channel.permissions_for(guild.me)
            logger.info(f"🔍 Bot permissions in {channel.name}:")
            logger.info(f"   - Send Messages: {perms.send_messages}")
            logger.info(f"   - Embed Links: {perms.embed_links}")
            logger.info(f"   - View Channel: {perms.view_channel}")
            
            if not perms.send_messages:
                logger.error("❌ Bot lacks permission to send messages to lifecycle channel")
                await client.close()
                return
            
            # Create test embed
            embed = discord.Embed(
                title="🔧 System Test - Lifecycle Notifications",
                description="This is a test to verify lifecycle channel notifications are working properly.",
                color=0x00ff00,
                timestamp=datetime.utcnow()
            )
            embed.add_field(
                name="Test Status", 
                value="✅ Bot can access and send to lifecycle channel",
                inline=False
            )
            embed.add_field(
                name="Channel Info",
                value=f"Channel: {channel.mention}\nID: {channel.id}",
                inline=False
            )
            embed.set_footer(text="Lifecycle Notification Test")
            
            try:
                # Send the test message
                message = await channel.send(embed=embed)
                logger.info(f"✅ Successfully sent test message to {channel.name}")
                logger.info(f"📝 Message ID: {message.id}")
                
                # Wait a moment then send a follow-up
                await asyncio.sleep(2)
                
                follow_up = discord.Embed(
                    title="🔄 System Status Update",
                    description="Testing automated system notifications...",
                    color=0xff9900
                )
                follow_up.add_field(
                    name="Server Name Rotation",
                    value="✅ Enabled - Every 60 minutes",
                    inline=True
                )
                follow_up.add_field(
                    name="Description Rotation", 
                    value="✅ Enabled - Every 10 minutes",
                    inline=True
                )
                follow_up.add_field(
                    name="Price Refresh",
                    value="✅ Enabled - Every 3 minutes",
                    inline=True
                )
                
                await channel.send(embed=follow_up)
                logger.info("✅ Follow-up message sent successfully")
                
            except discord.Forbidden as e:
                logger.error(f"❌ Forbidden error sending to lifecycle channel: {e}")
            except discord.HTTPException as e:
                logger.error(f"❌ HTTP error sending to lifecycle channel: {e}")
            except Exception as e:
                logger.error(f"❌ Unexpected error: {e}")
            
            # Close the client
            await client.close()
            
        # Start the client
        await client.start(self.bot_token)

async def main():
    tester = LifecycleNotificationTester()
    await tester.test_notification_sending()

if __name__ == "__main__":
    asyncio.run(main())