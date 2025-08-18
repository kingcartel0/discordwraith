#!/usr/bin/env python3
"""
Force sync Discord commands to fix unknown integration issue
"""
import asyncio
import discord
from discord.ext import commands
import os

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

async def force_sync():
    """Force sync all commands"""
    intents = discord.Intents.all()
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        print(f'Bot logged in as {bot.user}')
        
        try:
            # Get main guild
            guild_id = 872042429472178208
            guild = bot.get_guild(guild_id)
            
            # Clear all commands first (both guild and global)
            bot.tree.clear_commands(guild=None)  # Clear global commands
            if guild:
                bot.tree.clear_commands(guild=guild)  # Clear guild commands
            print("Cleared all commands")
            
            # Sync globally
            synced_global = await bot.tree.sync()
            print(f'✅ Synced {len(synced_global)} commands globally')
            
            # Sync to main guild
            if guild:
                synced_guild = await bot.tree.sync(guild=guild)
                print(f'✅ Synced {len(synced_guild)} commands to guild')
            
            print("Command sync completed successfully")
            
        except Exception as e:
            print(f'❌ Failed to sync commands: {e}')
            import traceback
            traceback.print_exc()
        
        await bot.close()
    
    # Run bot
    token = os.environ.get('DISCORD_BOT_TOKEN')
    if token:
        await bot.start(token)
    else:
        print("No Discord token found")

if __name__ == "__main__":
    asyncio.run(force_sync())