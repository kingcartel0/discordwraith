#!/usr/bin/env python3
"""
Test script to verify Star Citizen and Lunar Client tracking systems are working
and sending notifications to the configured updates channel.
"""

import asyncio
import aiohttp
import discord
from discord.ext import commands
import os
import psycopg2
from psycopg2.extras import RealDictCursor
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TrackingTestBot:
    def __init__(self):
        self.database_url = os.environ.get('DATABASE_URL')
        self.bot_token = os.environ.get('DISCORD_BOT_TOKEN')
        
    async def test_sc_updates(self):
        """Test Star Citizen update APIs"""
        logger.info("🔍 Testing Star Citizen update APIs...")
        
        apis = {
            'wiki_commlinks': 'https://api.star-citizen.wiki/api/comm-links',
            'wiki_ships': 'https://api.star-citizen.wiki/api/ships',
            'events_api': 'https://starcitizen.events/api/v1/ingame/events',
            'status_api': 'https://api.starcitizen-api.com/live'
        }
        
        async with aiohttp.ClientSession() as session:
            for name, url in apis.items():
                try:
                    async with session.get(url, timeout=30) as response:
                        if response.status == 200:
                            data = await response.json()
                            logger.info(f"✅ {name}: {response.status} - {len(data.get('data', data))} items")
                        else:
                            logger.warning(f"⚠️ {name}: {response.status}")
                except Exception as e:
                    logger.error(f"❌ {name}: {e}")
    
    async def test_lunar_updates(self):
        """Test Lunar Client update APIs"""
        logger.info("🌙 Testing Lunar Client update APIs...")
        
        apis = {
            'store_api': 'https://api.lunarclient.com/cosmetics/v1/store',
            'shop_items': 'https://api.lunarclient.com/cosmetics/v1/items',
            'version_api': 'https://api.lunarclient.com/launcher/version',
            'github_releases': 'https://api.github.com/repos/LunarClient/Apollo/releases'
        }
        
        async with aiohttp.ClientSession(
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        ) as session:
            for name, url in apis.items():
                try:
                    async with session.get(url, timeout=30) as response:
                        if response.status == 200:
                            data = await response.json()
                            count = len(data) if isinstance(data, list) else len(data.get('items', data.get('data', [])))
                            logger.info(f"✅ {name}: {response.status} - {count} items")
                        else:
                            logger.warning(f"⚠️ {name}: {response.status}")
                except Exception as e:
                    logger.error(f"❌ {name}: {e}")
    
    async def check_notification_channels(self):
        """Check configured notification channels"""
        logger.info("📡 Checking notification channel configuration...")
        
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            cur.execute("""
                SELECT guild_id, updates_channel_id 
                FROM guild_configs 
                WHERE updates_channel_id IS NOT NULL
            """)
            
            results = cur.fetchall()
            cur.close()
            conn.close()
            
            logger.info(f"✅ Found {len(results)} guilds with notification channels configured:")
            for row in results:
                logger.info(f"   Guild {row['guild_id']} -> Channel {row['updates_channel_id']}")
                
            return len(results) > 0
            
        except Exception as e:
            logger.error(f"❌ Error checking notification channels: {e}")
            return False
    
    async def send_test_notification(self):
        """Send a test notification to verify the system is working"""
        logger.info("🚀 Sending test notifications...")
        
        # Create a simple Discord client to send test message
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            # Get notification channels
            try:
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
                        embed = discord.Embed(
                            title="🔧 Tracking System Test",
                            description="This is a test notification to verify that Star Citizen and Lunar Client tracking systems are properly configured and working.",
                            color=0x00ff00
                        )
                        
                        embed.add_field(
                            name="✅ Systems Active",
                            value="• Star Citizen Comm-Links\n• Star Citizen Ships\n• Star Citizen Events\n• Lunar Client Store\n• Lunar Client Releases",
                            inline=False
                        )
                        
                        embed.set_footer(text="🚀 CARTEL Discord Bot - Tracking System Verification")
                        
                        await channel.send(embed=embed)
                        logger.info(f"✅ Test notification sent to channel {channel_id}")
                
                await client.close()
                
            except Exception as e:
                logger.error(f"❌ Error sending test notification: {e}")
                await client.close()
        
        await client.start(self.bot_token)

async def main():
    """Main test function"""
    logger.info("🚀 Starting tracking system verification...")
    
    tester = TrackingTestBot()
    
    # Test API connectivity
    await tester.test_sc_updates()
    await tester.test_lunar_updates()
    
    # Check configuration
    channels_configured = await tester.check_notification_channels()
    
    if channels_configured:
        # Send test notification
        await tester.send_test_notification()
        logger.info("✅ Tracking system verification complete!")
    else:
        logger.error("❌ No notification channels configured - updates will not be sent!")

if __name__ == "__main__":
    asyncio.run(main())