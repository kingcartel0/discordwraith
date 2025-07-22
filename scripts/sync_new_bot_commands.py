
#!/usr/bin/env python3
"""
Sync commands to the new Wraith bot
"""
import asyncio
import os
import sys
import discord
from discord.ext import commands
import logging

# Add parent directory to path
sys.path.append('..')
sys.path.append('.')

from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def sync_wraith_bot():
    """Sync all commands to the new Wraith bot"""
    token = os.environ.get('DISCORD_BOT_TOKEN')
    client_id = os.environ.get('DISCORD_CLIENT_ID')
    
    if not token:
        logger.error("DISCORD_BOT_TOKEN not found in environment")
        return
    
    if not client_id:
        logger.error("DISCORD_CLIENT_ID not found in environment - please add it to your .env file")
        return
    
    # Create bot instance with all intents
    intents = discord.Intents.all()
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"Connected as {bot.user} (ID: {bot.user.id})")
        logger.info(f"Application ID: {bot.application_id}")
        
        # Verify we're using the new bot
        if str(bot.application_id) == "923243165090197582":
            logger.error("⚠️  WARNING: Still using old bot application ID!")
            logger.error("Please verify you've updated DISCORD_BOT_TOKEN with the new Wraith bot token")
        else:
            logger.info("✅ Using new bot application - proceeding with sync")
        
        try:
            # Import and register essential commands first
            logger.info("Registering core commands...")
            
            @bot.tree.command(name="ping", description="Test if bot is responding")
            async def ping(interaction: discord.Interaction):
                await interaction.response.send_message("🏓 Pong! New Wraith bot is working!", ephemeral=True)
            
            @bot.tree.command(name="test", description="Test command sync")
            async def test(interaction: discord.Interaction):
                await interaction.response.send_message("✅ Command sync successful with new bot!", ephemeral=True)
            
            # Get current commands
            local_commands = bot.tree.get_commands()
            logger.info(f"Commands ready for sync: {len(local_commands)}")
            
            # Check existing Discord commands
            try:
                existing = await bot.tree.fetch_commands()
                logger.info(f"Currently on Discord: {len(existing)} commands")
            except Exception as e:
                logger.warning(f"Could not fetch existing commands: {e}")
                existing = []
            
            # Attempt global sync first
            logger.info("🚀 Attempting global command sync...")
            try:
                synced = await bot.tree.sync()
                logger.info(f"✅ Successfully synced {len(synced)} commands globally!")
                
                # Show synced commands
                for i, cmd in enumerate(synced[:10]):
                    logger.info(f"  {i+1}. /{cmd.name}")
                if len(synced) > 10:
                    logger.info(f"  ... and {len(synced) - 10} more commands")
                    
            except discord.HTTPException as e:
                if e.status == 429:
                    retry_after = int(e.response.headers.get('retry-after', '60'))
                    logger.warning(f"Rate limited - retry in {retry_after} seconds")
                    logger.info("The new bot should have fresh rate limits. Waiting...")
                    await asyncio.sleep(min(retry_after, 60))  # Cap wait time
                    
                    # Retry once
                    try:
                        synced = await bot.tree.sync()
                        logger.info(f"✅ Retry successful: {len(synced)} commands synced!")
                    except Exception as retry_error:
                        logger.error(f"Retry failed: {retry_error}")
                else:
                    logger.error(f"HTTP error during sync: {e}")
            except Exception as e:
                logger.error(f"Sync error: {e}")
                
        except Exception as e:
            logger.error(f"Setup error: {e}")
        finally:
            await bot.close()
    
    try:
        await bot.start(token)
    except Exception as e:
        logger.error(f"Bot startup error: {e}")

if __name__ == '__main__':
    logger.info("🤖 SYNCING COMMANDS TO NEW WRAITH BOT")
    logger.info("=" * 50)
    asyncio.run(sync_wraith_bot())
