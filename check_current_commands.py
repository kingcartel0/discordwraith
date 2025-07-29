#!/usr/bin/env python3
"""
Check what commands are currently synced to Discord
"""

import discord
from discord.ext import commands
import os
import asyncio
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")

async def check_current_commands():
    """Check what commands are currently synced"""
    if not DISCORD_BOT_TOKEN:
        print("❌ DISCORD_BOT_TOKEN not found")
        return
    
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)
    
    @bot.event
    async def on_ready():
        print(f'✅ Connected as {bot.user}')
        
        try:
            # Check global commands
            global_commands = await bot.tree.fetch_commands()
            print(f"\n📋 GLOBAL SLASH COMMANDS ({len(global_commands)}):")
            print("=" * 60)
            
            if global_commands:
                for i, cmd in enumerate(global_commands, 1):
                    print(f"{i:2d}. /{cmd.name} - {cmd.description[:50]}...")
            else:
                print("❌ No global commands found!")
            
            # Check guild-specific commands for CARTEL guild
            cartel_guild_id = 872042429472178208
            cartel_guild = bot.get_guild(cartel_guild_id)
            
            if cartel_guild:
                guild_commands = await bot.tree.fetch_commands(guild=cartel_guild)
                print(f"\n📋 CARTEL GUILD COMMANDS ({len(guild_commands)}):")
                print("=" * 60)
                
                if guild_commands:
                    for i, cmd in enumerate(guild_commands, 1):
                        print(f"{i:2d}. /{cmd.name} - {cmd.description[:50]}...")
                else:
                    print("❌ No guild-specific commands found!")
            
            print(f"\n📊 TOTAL COMMANDS: {len(global_commands) + (len(guild_commands) if 'guild_commands' in locals() else 0)}")
            
        except Exception as e:
            print(f"❌ Error checking commands: {e}")
        finally:
            await bot.close()
    
    try:
        await bot.start(DISCORD_BOT_TOKEN)
    except Exception as e:
        print(f"❌ Failed to start bot: {e}")

if __name__ == "__main__":
    asyncio.run(check_current_commands())