
#!/usr/bin/env python3
"""
Update City Monitor with Animated World Banner
"""

import asyncio
import discord
import os
import logging
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from utils.world_banner_animator import get_animated_world_banner

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def update_city_monitor_with_animation():
    """Update city monitor embed with animated world banner"""
    logger.info("🎬 Updating city monitor with animated world banner...")
    
    try:
        # Create animated banner first
        logger.info("🎬 Creating animated world banner...")
        animated_url = await get_animated_world_banner()
        
        if not animated_url:
            logger.error("❌ Failed to create animated banner")
            return
        
        logger.info(f"✅ Animated banner created: {animated_url}")
        
        # Set up Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = discord.Client(intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"🤖 Connected as {bot.user}")
            
            try:
                # Get the city monitor message
                guild_id = 872042429472178208  # CARTEL guild
                channel_id = 1373451738379583529  # City monitor channel
                message_id = 1400627185202626642  # Existing city monitor message
                
                guild = bot.get_guild(guild_id)
                if not guild:
                    logger.error("Guild not found")
                    await bot.close()
                    return
                
                channel = guild.get_channel(channel_id)
                if not channel:
                    logger.error("Channel not found")
                    await bot.close()
                    return
                
                message = await channel.fetch_message(message_id)
                if not message:
                    logger.error("Message not found")
                    await bot.close()
                    return
                
                # Get current embed and update image URL
                embed = message.embeds[0] if message.embeds else None
                if not embed:
                    logger.error("No embed found in message")
                    await bot.close()
                    return
                
                # Create new embed with same content but animated image
                new_embed = discord.Embed(
                    title=embed.title,
                    color=embed.color
                )
                
                # Copy all fields
                for field in embed.fields:
                    new_embed.add_field(
                        name=field.name,
                        value=field.value,
                        inline=field.inline
                    )
                
                # Set thumbnail and animated image
                if embed.thumbnail:
                    new_embed.set_thumbnail(url=embed.thumbnail.url)
                
                # Set the animated world banner
                new_embed.set_image(url=animated_url)
                
                # Copy footer
                if embed.footer:
                    new_embed.set_footer(text=embed.footer.text)
                
                # Update message with animated banner
                from utils.city_monitoring_view import CityMonitoringView
                view = CityMonitoringView()
                
                await message.edit(embed=new_embed, view=view)
                logger.info(f"✅ Updated city monitor with animated world banner")
                
            except Exception as e:
                logger.error(f"❌ Error updating city monitor: {e}")
            finally:
                await bot.close()
        
        # Start bot
        await bot.start(os.getenv('DISCORD_TOKEN'))
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(update_city_monitor_with_animation())
