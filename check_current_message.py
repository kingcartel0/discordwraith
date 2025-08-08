
#!/usr/bin/env python3
"""
Check the current content of the verification announcement message
"""

import asyncio
import discord
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
GUILD_ID = 872042429472178208
CHANNEL_ID = 1373451738379583529
MESSAGE_ID = 1403172575810555995

async def check_current_message():
    """Check the current content of the verification announcement message"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        logger.error("❌ No Discord token found")
        return

    # Configure intents
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True

    # Initialize bot
    bot = discord.Client(intents=intents)

    @bot.event
    async def on_ready():
        logger.info(f"🤖 Connected as {bot.user}")
        
        try:
            # Get guild and channel
            guild = bot.get_guild(GUILD_ID)
            if not guild:
                logger.error("❌ Guild not found")
                await bot.close()
                return
                
            channel = guild.get_channel(CHANNEL_ID)
            if not channel:
                logger.error("❌ Channel not found")
                await bot.close()
                return
            
            # Get the message
            try:
                message = await channel.fetch_message(MESSAGE_ID)
                logger.info(f"✅ Found message: {MESSAGE_ID}")
                
                if message.embeds:
                    embed = message.embeds[0]
                    logger.info(f"📋 Current embed title: {embed.title}")
                    logger.info(f"📋 Current embed description length: {len(embed.description) if embed.description else 0}")
                    
                    # Check if the new rewards are present
                    if embed.description:
                        has_nitro = "1× Discord Nitro" in embed.description
                        has_auec = "50M AUEC" in embed.description
                        has_terms = "Abide by [Terms]" in embed.description
                        
                        logger.info(f"🔍 Contains Discord Nitro: {has_nitro}")
                        logger.info(f"🔍 Contains AUEC: {has_auec}")
                        logger.info(f"🔍 Contains Terms: {has_terms}")
                        
                        if has_nitro and has_auec and has_terms:
                            logger.info("✅ Message has been successfully updated with new rewards!")
                        else:
                            logger.warning("⚠️ Message is missing some new content")
                            
                    # Print full description for debugging
                    logger.info(f"📝 Full description:\n{embed.description}")
                else:
                    logger.warning("⚠️ No embeds found in message")
                    
            except discord.NotFound:
                logger.error(f"❌ Message {MESSAGE_ID} not found")
            
        except Exception as e:
            logger.error(f"❌ Error checking message: {e}")
        
        await bot.close()

    # Start bot
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"❌ Bot connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(check_current_message())
