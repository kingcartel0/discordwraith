#!/usr/bin/env python3
"""
Delete the duplicate @everyone announcement message
"""

import asyncio
import discord
import os

# Configure intents
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

# Bot configuration
GUILD_ID = 872042429472178208
CHANNEL_ID = 1373451738379583529  # visitor-notice channel
MESSAGE_ID = 1399930857132654739  # The separate announcement message to delete

async def delete_announcement():
    """Delete the duplicate announcement message"""
    
    # Get Discord token
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return
    
    # Initialize bot
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"🤖 Connected as {bot.user}")
        
        try:
            # Get guild and channel
            guild = bot.get_guild(GUILD_ID)
            if not guild:
                print(f"❌ Guild {GUILD_ID} not found")
                await bot.close()
                return
            
            channel = guild.get_channel(CHANNEL_ID)
            if not channel:
                print(f"❌ Channel {CHANNEL_ID} not found")
                await bot.close()
                return
            
            print(f"🗑️ Deleting duplicate announcement message {MESSAGE_ID}")
            
            # Get and delete the message
            message = await channel.fetch_message(MESSAGE_ID)
            await message.delete()
            
            print(f"✅ Duplicate announcement deleted successfully")
            
        except discord.NotFound:
            print(f"❌ Message {MESSAGE_ID} not found (may already be deleted)")
        except discord.Forbidden:
            print("❌ No permission to delete message")
        except Exception as e:
            print(f"❌ Error deleting message: {e}")
        finally:
            await bot.close()
    
    # Start bot
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Bot connection error: {e}")

if __name__ == "__main__":
    asyncio.run(delete_announcement())