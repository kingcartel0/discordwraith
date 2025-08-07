
#!/usr/bin/env python3
"""
Remove specific verification announcement message
"""

import asyncio
import discord
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Message details from URL
GUILD_ID = 872042429472178208
CHANNEL_ID = 1373451738379583529
MESSAGE_ID = 1402837499235139615  # Updated to the new message ID

async def remove_verification_message():
    """Remove the specified verification announcement message"""
    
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
                logger.error(f"❌ Guild {GUILD_ID} not found")
                await bot.close()
                return
            
            channel = guild.get_channel(CHANNEL_ID)
            if not channel:
                logger.error(f"❌ Channel {CHANNEL_ID} not found")
                await bot.close()
                return
            
            logger.info(f"🗑️ Attempting to delete verification message {MESSAGE_ID}")
            
            # Get and delete the message
            try:
                message = await channel.fetch_message(MESSAGE_ID)
                logger.info(f"📄 Found message from {message.author.name}: {message.content[:100] if message.content else 'No content'}...")
                
                # Check if it has embeds
                if message.embeds:
                    for embed in message.embeds:
                        if embed.title:
                            logger.info(f"📝 Embed title: {embed.title}")
                
                await message.delete()
                logger.info("✅ Verification announcement message deleted successfully")
                
            except discord.NotFound:
                logger.info("ℹ️ Message not found (may already be deleted)")
            except discord.Forbidden:
                logger.error("❌ No permission to delete this message")
            except Exception as e:
                logger.error(f"❌ Error deleting message: {e}")
                
        except Exception as e:
            logger.error(f"❌ Connection error: {e}")
        finally:
            await bot.close()
    
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"❌ Bot start error: {e}")

if __name__ == "__main__":
    asyncio.run(remove_verification_message())
