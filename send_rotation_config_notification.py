#!/usr/bin/env python3
"""
Send notification about server name rotation interval change
"""

import asyncio
import discord
import os
import psycopg2
import logging
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def send_config_notification():
    """Send notification about rotation interval change"""
    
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
                
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                cur = conn.cursor()
                
                # Get lifecycle channel
                cur.execute("""
                    SELECT lifecycle_channel_id FROM guild_config 
                    WHERE guild_id = %s
                """, (872042429472178208,))
                result = cur.fetchone()
                
                if not result or not result[0]:
                    logger.error("Lifecycle channel not found")
                    return
                    
                channel = client.get_channel(result[0])
                if not channel:
                    logger.error("Channel not accessible")
                    return
                
                # Get current rotation config
                cur.execute("""
                    SELECT rotation_interval_hours, rotation_enabled, last_rotation 
                    FROM server_name_config 
                    WHERE guild_id = %s
                """, (872042429472178208,))
                config_result = cur.fetchone()
                
                if config_result:
                    interval, enabled, last_rotation = config_result
                    
                    # Send configuration update notification
                    embed = discord.Embed(
                        title="⚙️ Server Configuration Updated",
                        description="Server name rotation interval has been changed",
                        color=0xffa500,
                        timestamp=datetime.now(timezone.utc)
                    )
                    
                    embed.add_field(
                        name="🔄 Rotation Settings",
                        value=f"**Interval:** {interval} hour{'s' if interval != 1 else ''}\n**Status:** {'🟢 Enabled' if enabled else '🔴 Disabled'}",
                        inline=True
                    )
                    
                    if last_rotation:
                        time_since = datetime.now(timezone.utc) - last_rotation
                        hours_since = time_since.total_seconds() / 3600
                        hours_remaining = interval - hours_since
                        
                        embed.add_field(
                            name="⏰ Next Rotation",
                            value=f"**In:** {hours_remaining:.1f} hours\n**Last:** <t:{int(last_rotation.timestamp())}:R>",
                            inline=True
                        )
                    
                    embed.add_field(
                        name="💰 Price Refresh",
                        value="**Interval:** 3 minutes\n**Status:** 🟢 Active",
                        inline=True
                    )
                    
                    embed.set_footer(
                        text="⚙️ System Configuration",
                        icon_url=guild.icon.url if guild.icon else None
                    )
                    
                    await channel.send(embed=embed)
                    logger.info(f"✅ Sent configuration notification to {channel.name}")
                
                conn.close()
                
            except Exception as e:
                logger.error(f"❌ Error during notification: {e}")
            finally:
                await client.close()
        
        await client.start(os.getenv('DISCORD_TOKEN'))
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(send_config_notification())