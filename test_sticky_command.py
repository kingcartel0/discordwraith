#!/usr/bin/env python3
"""
Test sticky command functionality
"""
import discord
import asyncio
import os
from dotenv import load_dotenv

load_dotenv()

async def test_commands():
    """Test if sticky commands are properly registered"""
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"✅ Connected as {bot.user}")
        
        # Check available commands
        for guild in bot.guilds:
            if guild.id == 872042429472178208:  # CARTEL guild
                print(f"Checking commands in {guild.name}")
                
                # Get all slash commands for this guild
                try:
                    commands = await guild.fetch_commands()
                    print(f"Found {len(commands)} commands:")
                    for cmd in commands:
                        print(f"  - /{cmd.name}: {cmd.description}")
                        if cmd.name == "sticky":
                            print(f"    Parameters: {[param.name for param in cmd.options]}")
                except Exception as e:
                    print(f"Error fetching commands: {e}")
                
                break
        
        await bot.close()
    
    token = os.getenv('DISCORD_BOT_TOKEN')
    if token:
        await bot.start(token)
    else:
        print("❌ No Discord bot token found")

if __name__ == "__main__":
    asyncio.run(test_commands())