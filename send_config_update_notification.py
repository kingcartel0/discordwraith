#!/usr/bin/env python3
"""
Send quick configuration update notification
"""

import asyncio
import discord
import os
import psycopg2
import logging
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def send_quick_notification():
    """Send configuration update notification"""
    
    try:
        intents = discord.Intents.default()
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            try:
                guild = client.get_guild(872042429472178208)
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                cur = conn.cursor()
                
                # Get lifecycle channel
                cur.execute("SELECT lifecycle_channel_id FROM guild_config WHERE guild_id = %s", (872042429472178208,))
                result = cur.fetchone()
                
                if result and result[0]:
                    channel = client.get_channel(result[0])
                    if channel:
                        embed = discord.Embed(
                            title="⚙️ Configuration Updated",
                            description="Server name rotation interval changed to 1 hour",
                            color=0x00ff00,
                            timestamp=datetime.now(timezone.utc)
                        )
                        
                        embed.add_field(
                            name="🔄 Server Name Rotation",
                            value="**New Interval:** 1 hour\n**Status:** 🟢 Active",
                            inline=True
                        )
                        
                        embed.add_field(
                            name="💰 Price Refresh",
                            value="**Interval:** 3 minutes\n**Status:** 🟢 Active",
                            inline=True
                        )
                        
                        embed.set_footer(text="⚙️ System Configuration")
                        
                        await channel.send(embed=embed)
                        logger.info("✅ Configuration notification sent")
                
                conn.close()
                
            except Exception as e:
                logger.error(f"Error: {e}")
            finally:
                await client.close()
        
        await client.start(os.getenv('DISCORD_TOKEN'))
        
    except Exception as e:
        logger.error(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(send_quick_notification())