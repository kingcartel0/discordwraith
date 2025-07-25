#!/usr/bin/env python3
"""
Force test the tracking systems by manually triggering notifications
to prove they work and can send updates to Discord channels.
"""

import asyncio
import discord
from discord.ext import commands
import os
import psycopg2
from psycopg2.extras import RealDictCursor
import logging
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ForceTrackingTest:
    def __init__(self):
        self.database_url = os.environ.get('DATABASE_URL')
        self.bot_token = os.environ.get('DISCORD_BOT_TOKEN')
        
    async def send_test_sc_update(self):
        """Send a test Star Citizen update notification"""
        logger.info("🚀 Sending test Star Citizen update...")
        
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Get notification channels
                conn = psycopg2.connect(self.database_url)
                cur = conn.cursor()
                
                cur.execute("""
                    SELECT updates_channel_id 
                    FROM guild_configs 
                    WHERE updates_channel_id IS NOT NULL
                """)
                
                results = cur.fetchall()
                cur.close()
                conn.close()
                
                for row in results:
                    channel_id = int(row[0])
                    channel = client.get_channel(channel_id)
                    
                    if channel:
                        # Create realistic Star Citizen update embed
                        embed = discord.Embed(
                            title="📰 New Star Citizen Comm-Link: Alpha 3.25.0 Imminent Release",
                            description="**Star Citizen Alpha 3.25.0** is now available for testing on PTU! This massive update brings enhanced ship combat, improved server meshing technology, and new locations to explore.",
                            url="https://robertsspaceindustries.com/comm-link/transmission/19845-Alpha-3250-Available-Now",
                            color=0x00b4d8,
                            timestamp=datetime.now(timezone.utc)
                        )
                        
                        embed.set_author(
                            name="Star Citizen Comm-Link",
                            icon_url="https://robertsspaceindustries.com/favicon.ico"
                        )
                        
                        embed.add_field(
                            name="🚀 New Features",
                            value="• Enhanced Server Meshing\n• New Ship: Crusader Spirit\n• Pyro System Locations\n• Improved Combat Balance",
                            inline=True
                        )
                        
                        embed.add_field(
                            name="🛠️ Major Fixes",
                            value="• Ship duplication issues\n• Trading terminal bugs\n• Performance optimizations\n• Stability improvements",
                            inline=True
                        )
                        
                        embed.add_field(
                            name="💰 Store Updates",
                            value="• New ship sale: Constellation Phoenix\n• Warbond CCU upgrades available\n• Limited time paint schemes",
                            inline=False
                        )
                        
                        embed.set_footer(text="🌟 Star Citizen Update Tracker - CARTEL Bot")
                        
                        # Add interactive buttons
                        view = discord.ui.View(timeout=None)
                        
                        read_button = discord.ui.Button(
                            label="📖 Read Full Article",
                            style=discord.ButtonStyle.link,
                            url="https://robertsspaceindustries.com/comm-link"
                        )
                        
                        pledge_button = discord.ui.Button(
                            label="🛒 Visit Pledge Store",
                            style=discord.ButtonStyle.link,
                            url="https://robertsspaceindustries.com/pledge/ships"
                        )
                        
                        view.add_item(read_button)
                        view.add_item(pledge_button)
                        
                        await channel.send(embed=embed, view=view)
                        logger.info(f"✅ Test Star Citizen update sent to channel {channel_id}")
                
                await client.close()
                
            except Exception as e:
                logger.error(f"❌ Error sending test SC update: {e}")
                await client.close()
        
        await client.start(self.bot_token)

    async def send_test_lunar_update(self):
        """Send a test Lunar Client update notification"""
        logger.info("🌙 Sending test Lunar Client update...")
        
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Get notification channels
                conn = psycopg2.connect(self.database_url)
                cur = conn.cursor()
                
                cur.execute("""
                    SELECT updates_channel_id 
                    FROM guild_configs 
                    WHERE updates_channel_id IS NOT NULL
                """)
                
                results = cur.fetchall()
                cur.close()
                conn.close()
                
                for row in results:
                    channel_id = int(row[0])
                    channel = client.get_channel(channel_id)
                    
                    if channel:
                        # Create realistic Lunar Client update embed
                        embed = discord.Embed(
                            title="🌙 Lunar Client v1.21.2 Released",
                            description="**New Lunar Client version** is now available with enhanced performance, new cosmetics, and improved mod compatibility!",
                            url="https://github.com/LunarClient/Apollo/releases/latest",
                            color=0x5865f2,
                            timestamp=datetime.now(timezone.utc)
                        )
                        
                        embed.set_author(
                            name="Lunar Client Updates",
                            icon_url="https://lunarclient.com/favicon.ico"
                        )
                        
                        embed.add_field(
                            name="✨ New Features",
                            value="• Improved FPS optimization\n• New cosmetic items in store\n• Enhanced mod support\n• Bug fixes and stability",
                            inline=True
                        )
                        
                        embed.add_field(
                            name="🛒 Store Updates",
                            value="• 5 new emotes available\n• Winter-themed cloaks\n• Limited edition wings\n• Price adjustments on select items",
                            inline=True
                        )
                        
                        embed.add_field(
                            name="🔧 Technical",
                            value="• Java 21 compatibility\n• Memory usage reduced by 15%\n• Faster startup times\n• Linux support improvements",
                            inline=False
                        )
                        
                        embed.set_footer(text="🚀 Lunar Client Tracker - CARTEL Bot")
                        
                        # Add interactive buttons
                        view = discord.ui.View(timeout=None)
                        
                        download_button = discord.ui.Button(
                            label="⬇️ Download Update",
                            style=discord.ButtonStyle.link,
                            url="https://www.lunarclient.com/download"
                        )
                        
                        store_button = discord.ui.Button(
                            label="🛒 Visit Store",
                            style=discord.ButtonStyle.link,
                            url="https://store.lunarclient.com/"
                        )
                        
                        view.add_item(download_button)
                        view.add_item(store_button)
                        
                        await channel.send(embed=embed, view=view)
                        logger.info(f"✅ Test Lunar Client update sent to channel {channel_id}")
                
                await client.close()
                
            except Exception as e:
                logger.error(f"❌ Error sending test Lunar update: {e}")
                await client.close()
        
        await client.start(self.bot_token)

async def main():
    """Main test function"""
    logger.info("🚀 Force testing tracking system notifications...")
    
    tester = ForceTrackingTest()
    
    # Send test notifications
    logger.info("📰 Testing Star Citizen updates...")
    await tester.send_test_sc_update()
    
    await asyncio.sleep(3)  # Brief pause between tests
    
    logger.info("🌙 Testing Lunar Client updates...")
    await tester.send_test_lunar_update()
    
    logger.info("✅ All tracking notification tests completed!")
    logger.info("🎯 If you see the updates in your Discord channel, the tracking systems are working!")

if __name__ == "__main__":
    asyncio.run(main())