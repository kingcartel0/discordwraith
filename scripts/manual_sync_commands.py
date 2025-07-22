#!/usr/bin/env python3
"""
Manual Command Sync Script
This script manually syncs all slash commands to Discord when the bot is running.
"""

import asyncio
import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def manual_sync_commands():
    """Manually sync all commands to Discord"""
    
    # Get the bot token
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ DISCORD_BOT_TOKEN environment variable not found")
        return
    
    # Create a minimal bot instance just for syncing
    intents = discord.Intents.default()
    intents.message_content = True
    intents.members = True
    
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"✅ Connected as {bot.user}")
        print("🔄 Starting command sync...")
        
        try:
            # Check current commands on Discord
            existing = await bot.tree.fetch_commands()
            print(f"📊 Discord currently has {len(existing)} commands")
            
            # Force sync all commands
            synced = await bot.tree.sync()
            print(f"✅ Successfully synced {len(synced)} commands to Discord")
            
            if len(synced) > 0:
                print("🎯 Commands should now appear when typing '/' in Discord")
                print("✨ Available commands include: /setlogchannel, /server_names, /help, and more")
            else:
                print("⚠️ No commands were synced - bot may need to be restarted")
                
        except discord.HTTPException as e:
            if e.status == 429:
                retry_after = getattr(e, 'retry_after', 'unknown')
                print(f"⏰ Rate limited - retry in {retry_after} seconds")
            else:
                print(f"❌ HTTP error during sync: {e}")
        except Exception as e:
            print(f"❌ Error syncing commands: {e}")
        finally:
            print("🔚 Sync attempt complete - closing connection")
            await bot.close()
    
    # Start the bot briefly just to sync commands
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Error starting bot: {e}")

if __name__ == "__main__":
    print("🚀 Manual Command Sync Tool")
    print("=" * 50)
    asyncio.run(manual_sync_commands())