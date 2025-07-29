#!/usr/bin/env python3
"""
Check all currently registered Discord slash commands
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

if not DISCORD_BOT_TOKEN:
    print("❌ DISCORD_BOT_TOKEN not found")
    exit(1)

async def check_commands():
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
            print(f"\n📋 GLOBAL SLASH COMMANDS ({len(global_commands)}):")
            print("=" * 60)
            
            # Group commands by category
            categories = {
                'Sticky': [],
                'Ticket': [],
                'Star Citizen': [],
                'Economy': [],
                'Gaming': [],
                'Utility': [],
                'Other': []
            }
            
            for cmd in global_commands:
                if 'stick' in cmd.name:
                    categories['Sticky'].append(cmd)
                elif 'ticket' in cmd.name:
                    categories['Ticket'].append(cmd)
                elif cmd.name in ['verify', 'sc-ship', 'sc-status']:
                    categories['Star Citizen'].append(cmd)
                elif cmd.name in ['balance', 'coinflip', 'lootbox', 'inventory']:
                    categories['Economy'].append(cmd)
                elif cmd.name in ['leaderboard', 'profile']:
                    categories['Gaming'].append(cmd)
                elif cmd.name in ['ping', 'help', 'status', 'botinfo', 'setup', 'config']:
                    categories['Utility'].append(cmd)
                else:
                    categories['Other'].append(cmd)
            
            for category, cmds in categories.items():
                if cmds:
                    print(f"\n🏷️  {category} Commands ({len(cmds)}):")
                    for cmd in cmds:
                        options_text = ""
                        if hasattr(cmd, 'options') and cmd.options:
                            options_text = f" [{len(cmd.options)} options]"
                        print(f"   /{cmd.name} - {cmd.description}{options_text}")
            
            # Check specific guild commands for CARTEL
            guild_id = 872042429472178208
            try:
                guild_commands = await bot.tree.fetch_commands(guild=discord.Object(id=guild_id))
                if guild_commands:
                    print(f"\n🏰 GUILD-SPECIFIC COMMANDS for {guild_id} ({len(guild_commands)}):")
                    print("=" * 60)
                    for cmd in guild_commands:
                        print(f"   /{cmd.name} - {cmd.description}")
                else:
                    print(f"\n🏰 No guild-specific commands for {guild_id}")
            except Exception as e:
                print(f"❌ Error fetching guild commands: {e}")
                
            print(f"\n📊 SUMMARY:")
            print(f"   Total Global Commands: {len(global_commands)}")
            print(f"   Total Guild Commands: {len(guild_commands) if 'guild_commands' in locals() else 0}")
            
            # Check for missing essential commands
            essential_commands = ['sticky', 'unsticky', 'ticket-panel', 'verify', 'balance', 'lootbox', 'coinflip']
            existing_names = [cmd.name for cmd in global_commands]
            missing = [cmd for cmd in essential_commands if cmd not in existing_names]
            
            if missing:
                print(f"\n⚠️  MISSING ESSENTIAL COMMANDS:")
                for cmd in missing:
                    print(f"   ❌ /{cmd}")
            else:
                print(f"\n✅ All essential commands are registered")
            
        except Exception as e:
            print(f"❌ Error fetching commands: {e}")
        
        await bot.close()

if __name__ == "__main__":
    asyncio.run(check_commands())