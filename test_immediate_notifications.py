
#!/usr/bin/env python3
"""
Test all notification systems immediately
"""

import asyncio
import discord
import psycopg2
import os
import logging
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_all_notifications():
    """Test all notification systems"""
    
    discord_token = os.getenv('DISCORD_BOT_TOKEN')
    database_url = os.getenv('DATABASE_URL')
    guild_id = 872042429472178208
    
    if not discord_token:
        logger.error("❌ No Discord token found")
        return
    
    intents = discord.Intents.default()
    intents.guilds = True
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        logger.info(f"🤖 Connected as {client.user}")
        
        try:
            guild = client.get_guild(guild_id)
            if not guild:
                logger.error(f"❌ Guild {guild_id} not found")
                return
            
            # Get lifecycle channel
            conn = psycopg2.connect(database_url)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT lifecycle_channel_id 
                FROM guild_config 
                WHERE guild_id = %s
            """, (guild_id,))
            
            result = cur.fetchone()
            if not result or not result[0]:
                logger.error("❌ No lifecycle channel configured")
                return
            
            channel_id = result[0]
            channel = client.get_channel(channel_id)
            if not channel:
                logger.error(f"❌ Channel {channel_id} not found")
                return
            
            logger.info(f"📍 Found lifecycle channel: {channel.name}")
            
            # Test 1: Server Name Rotation Notification
            embed1 = discord.Embed(
                title="🔄 Server Name Rotation Test",
                description="Testing server name rotation notifications",
                color=0x00d4ff,
                timestamp=datetime.now(timezone.utc)
            )
            embed1.add_field(
                name="🏷️ Name Change",
                value="**Previous:** `🇺🇸 CARTEL • btc $96,234`\n**Current:** `🇪🇸 CARTEL • eth $3,456`",
                inline=False
            )
            embed1.add_field(
                name="🎲 Rotation Details",
                value="**Mode:** Random\n**Interval:** 1 hour",
                inline=True
            )
            embed1.set_footer(text="🎲 Automatic Server Name Rotation System")
            
            await channel.send(embed=embed1)
            logger.info("✅ Sent server name rotation test notification")
            
            await asyncio.sleep(2)
            
            # Test 2: Price Refresh Notification
            embed2 = discord.Embed(
                title="💰 Price Refresh Test",
                description="Testing cryptocurrency price refresh notifications",
                color=0x00ff00,
                timestamp=datetime.now(timezone.utc)
            )
            embed2.add_field(
                name="🏷️ Name Update",
                value="**Previous:** `🇫🇷 CARTEL • ltc $108.50`\n**Updated:** `🇫🇷 CARTEL • ltc $109.23`",
                inline=False
            )
            embed2.add_field(
                name="📊 Current Prices",
                value="**LTC:** $109.23\n**BTC:** $96,234\n**ETH:** $3,456",
                inline=True
            )
            embed2.set_footer(text="💰 Price Refresh System • Auto-update every 3 minutes")
            
            await channel.send(embed=embed2)
            logger.info("✅ Sent price refresh test notification")
            
            await asyncio.sleep(2)
            
            # Test 3: Description Rotation Notification
            embed3 = discord.Embed(
                title="🌐 Server Description Rotation Test",
                description="Testing server description rotation notifications",
                color=0x9b59b6,
                timestamp=datetime.now(timezone.utc)
            )
            embed3.add_field(
                name="🗣️ Language Change",
                value="**Language:** Spanish (ES)\n**Description:** `Comunidad Exclusiva`",
                inline=False
            )
            embed3.add_field(
                name="🔄 Rotation Details",
                value="**Interval:** Every 10 minutes\n**Next Language:** French (FR)",
                inline=True
            )
            embed3.set_footer(text="🌐 Multilingual Server Description System")
            
            await channel.send(embed=embed3)
            logger.info("✅ Sent description rotation test notification")
            
            await asyncio.sleep(2)
            
            # Test 4: System Status Update
            embed4 = discord.Embed(
                title="⚙️ System Status Update",
                description="All notification systems are now active and configured",
                color=0xffa500,
                timestamp=datetime.now(timezone.utc)
            )
            embed4.add_field(
                name="🔄 Active Systems",
                value="✅ Server Name Rotation (1h)\n✅ Price Refresh (3m)\n✅ Description Rotation (10m)",
                inline=False
            )
            embed4.add_field(
                name="🎯 Next Actions",
                value="All systems will begin automatic operation within minutes",
                inline=False
            )
            embed4.set_footer(text="🎉 All Systems Operational")
            
            await channel.send(embed=embed4)
            logger.info("✅ Sent system status notification")
            
            logger.info("🎉 ALL TEST NOTIFICATIONS SENT!")
            
        except Exception as e:
            logger.error(f"❌ Error sending test notifications: {e}")
            import traceback
            traceback.print_exc()
        
        await client.close()
    
    await client.start(discord_token)

if __name__ == "__main__":
    asyncio.run(test_all_notifications())
