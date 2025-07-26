#!/usr/bin/env python3
"""
Test image attachment functionality with enhanced logging
"""

import discord
import asyncio
import logging
import os
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_image_attachments():
    """Test Discord image attachments"""
    
    # Set up Discord
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"Test bot connected as {bot.user}")
        
        guild = bot.get_guild(872042429472178208)
        if guild:
            channel = guild.get_channel(1398434597968019547)  # vessel-tracking
            if channel:
                
                # Test with existing generated images
                test_images = [
                    "generated_artwork/demo_Boeing_C-17A_Globemaster_III.png",
                    "generated_artwork/generated_logo_Boeing.png"
                ]
                
                for image_path in test_images:
                    if os.path.exists(image_path):
                        logger.info(f"Testing image: {image_path} (size: {os.path.getsize(image_path)} bytes)")
                        
                        embed = discord.Embed(
                            title="🧪 Image Attachment Test",
                            description=f"Testing attachment: {os.path.basename(image_path)}",
                            color=0x00ff00,
                            timestamp=datetime.now(timezone.utc)
                        )
                        
                        embed.set_image(url=f"attachment://{os.path.basename(image_path)}")
                        
                        try:
                            file = discord.File(image_path, filename=os.path.basename(image_path))
                            await channel.send(embed=embed, files=[file])
                            logger.info(f"✅ Successfully sent {image_path}")
                        except Exception as e:
                            logger.error(f"❌ Failed to send {image_path}: {e}")
                    else:
                        logger.warning(f"Image not found: {image_path}")
                
                logger.info("Image attachment test complete")
        
        await bot.close()
    
    # Run bot
    bot_token = os.getenv('DISCORD_BOT_TOKEN')
    if bot_token:
        await bot.start(bot_token)
    else:
        logger.error("DISCORD_BOT_TOKEN not found")

if __name__ == "__main__":
    print("🖼️ Testing Discord Image Attachments...")
    asyncio.run(test_image_attachments())