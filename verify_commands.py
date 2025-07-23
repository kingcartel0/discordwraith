#!/usr/bin/env python3
"""
Verify all commands are properly registered and working
"""

import asyncio
import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

load_dotenv()

async def main():
    print("🔍 Verifying command registration...")
    
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)
    
    @bot.event
    async def on_ready():
        print(f'✅ Connected as {bot.user}')
        
        # Check global commands
        try:
            global_commands = await bot.tree.fetch_commands()
            print(f"\n📋 Global Commands ({len(global_commands)}):")
            
            sticky_found = False
            ticket_found = False
            
            for cmd in global_commands:
                print(f"  /{cmd.name} - {cmd.description}")
                if cmd.name == "sticky":
                    sticky_found = True
                if "ticket" in cmd.name:
                    ticket_found = True
            
            print(f"\n🔍 Command Status:")
            print(f"  Sticky commands: {'✅ Found' if sticky_found else '❌ Missing'}")
            print(f"  Ticket commands: {'✅ Found' if ticket_found else '❌ Missing'}")
            
            # Check guild-specific commands
            test_guild_id = 872042429472178208  # CARTEL guild
            try:
                guild_commands = await bot.tree.fetch_commands(guild=discord.Object(id=test_guild_id))
                print(f"\n🏰 Guild Commands for {test_guild_id} ({len(guild_commands)}):")
                for cmd in guild_commands:
                    print(f"  /{cmd.name} - {cmd.description}")
            except Exception as e:
                print(f"⚠️ Could not fetch guild commands: {e}")
                
        except Exception as e:
            print(f"❌ Error fetching commands: {e}")
        
        await bot.close()
    
    try:
        await bot.start(os.getenv('DISCORD_BOT_TOKEN'))
    except Exception as e:
        print(f"❌ Bot failed to start: {e}")

if __name__ == "__main__":
    asyncio.run(main())