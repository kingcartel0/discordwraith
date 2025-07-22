#!/usr/bin/env python3
"""
Emergency Command Sync Tool
Bypasses rate limits by using guild-specific sync instead of global sync
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import discord
from discord.ext import commands

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

DISCORD_BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN')

class EmergencyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix='!', intents=intents)
        
    async def setup_hook(self):
        """Called when the bot is starting up"""
        logger.info("Bot is starting up...")
        
        # Import and register all commands
        try:
            # Import the setup function from the main bot file
            import importlib.util
            spec = importlib.util.spec_from_file_location("bot", "bot.py")
            bot_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(bot_module)
            
            # Get the setup function
            setup_all_commands = bot_module.setup_all_commands
            await setup_all_commands(self)
            logger.info(f"Registered {len(self.tree.get_commands())} commands")
        except Exception as e:
            logger.error(f"Failed to register commands: {e}")
            logger.info("Continuing with manual command registration...")
            
            # Manual registration of a few key commands for testing
            @self.tree.command(name="ping", description="Test command to check if bot is responding")
            async def ping(interaction: discord.Interaction):
                await interaction.response.send_message("Pong! Commands are working!", ephemeral=True)
                
            @self.tree.command(name="status", description="Check bot status")
            async def status(interaction: discord.Interaction):
                await interaction.response.send_message("Bot is online and commands are synced!", ephemeral=True)
                
            logger.info(f"Manually registered {len(self.tree.get_commands())} test commands")
            
        # Try guild-specific sync for main guilds
        main_guilds = [
            872042429472178208,  # CARTEL guild
            1061302688580644975,  # Krteček Crew
            1343707177441038438,  # Homestead Serious RP
        ]
        
        successful_syncs = 0
        
        for guild_id in main_guilds:
            guild = self.get_guild(guild_id)
            if guild:
                try:
                    logger.info(f"Syncing commands to {guild.name}...")
                    synced = await self.tree.sync(guild=guild)
                    logger.info(f"✅ Synced {len(synced)} commands to {guild.name}")
                    successful_syncs += 1
                    
                    # Wait between syncs to avoid rate limits
                    await asyncio.sleep(2)
                    
                except discord.HTTPException as e:
                    if e.status == 429:
                        logger.warning(f"Rate limited for {guild.name}, skipping...")
                    else:
                        logger.error(f"Failed to sync to {guild.name}: {e}")
                except Exception as e:
                    logger.error(f"Error syncing to {guild.name}: {e}")
        
        if successful_syncs > 0:
            logger.info(f"✅ Successfully synced commands to {successful_syncs} guilds")
            logger.info("Commands should now be available in those servers")
        else:
            logger.warning("No guilds were successfully synced")
            
        # Try global sync as fallback (if not rate limited)
        try:
            logger.info("Attempting global sync as fallback...")
            await asyncio.sleep(5)  # Wait a bit
            global_synced = await self.tree.sync()
            logger.info(f"✅ Global sync successful: {len(global_synced)} commands")
        except discord.HTTPException as e:
            if e.status == 429:
                logger.info("Global sync rate limited - that's okay, guild syncs should work")
            else:
                logger.error(f"Global sync failed: {e}")
        except Exception as e:
            logger.error(f"Global sync error: {e}")
            
        await self.close()

async def main():
    """Main function"""
    if not DISCORD_BOT_TOKEN:
        logger.error("DISCORD_BOT_TOKEN environment variable not found")
        return
    
    logger.info("🚨 Emergency Command Sync Tool")
    logger.info("=" * 50)
    logger.info("This tool will sync commands to specific guilds to bypass global rate limits")
    
    bot = EmergencyBot()
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")

if __name__ == "__main__":
    asyncio.run(main())