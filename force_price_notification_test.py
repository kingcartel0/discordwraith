#!/usr/bin/env python3
"""
Force test price notification to lifecycle channel
"""

import asyncio
import discord
import os
import psycopg2
import logging
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_price_notification():
    """Send test price notification to lifecycle channel"""
    
    try:
        # Create Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"Connected as {client.user}")
            
            try:
                # Get guild and lifecycle channel
                guild = client.get_guild(872042429472178208)
                if not guild:
                    logger.error("Guild not found")
                    return
                
                # Get lifecycle channel from database
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                cur = conn.cursor()
                cur.execute("""
                    SELECT lifecycle_channel_id FROM guild_config 
                    WHERE guild_id = %s
                """, (872042429472178208,))
                result = cur.fetchone()
                conn.close()
                
                if not result or not result[0]:
                    logger.error("No lifecycle channel ID found in guild config")
                    return
                
                channel_id = result[0]
                channel = client.get_channel(channel_id)
                if not channel:
                    logger.error(f"Channel {channel_id} not found")
                    return
                
                logger.info(f"Found lifecycle channel: {channel.name} ({channel.id})")
                
                # Create test price notification embed
                embed = discord.Embed(
                    title="💰 Server Name Price Update (TEST)",
                    description="Cryptocurrency prices have been updated in the server name",
                    color=0x00d4ff,
                    timestamp=datetime.now(timezone.utc)
                )
                
                embed.add_field(
                    name="🏷️ Name Change",
                    value=f"**Previous:** `🇫🇷 CARTEL • ltc $114.50`\n**Current:** `🇫🇷 CARTEL • ltc $115.33`",
                    inline=False
                )
                
                embed.add_field(
                    name="📊 Current Prices",
                    value="**LTC:** $115.33",
                    inline=True
                )
                
                embed.add_field(
                    name="⏰ Update Time",
                    value=f"<t:{int(datetime.now().timestamp())}:R>",
                    inline=True
                )
                
                embed.set_footer(
                    text="💰 Price Refresh System",
                    icon_url=guild.icon.url if guild.icon else None
                )
                
                # Send notification
                await channel.send(embed=embed)
                logger.info(f"✅ Sent test price notification to {channel.name}")
                
            except Exception as e:
                logger.error(f"❌ Error sending notification: {e}")
            finally:
                await client.close()
        
        await client.start(os.getenv('DISCORD_TOKEN'))
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_price_notification())