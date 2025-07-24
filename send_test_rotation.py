#!/usr/bin/env python3
"""
Send a test message to verify bot can send messages and force rotation
"""

import asyncio
import discord
import os
from dotenv import load_dotenv

load_dotenv()

async def test_discord_connection():
    """Test basic Discord connection and force background system start"""
    
    TOKEN = os.getenv('DISCORD_TOKEN')
    if not TOKEN:
        print("❌ No DISCORD_TOKEN found")
        return
    
    intents = discord.Intents.default()
    intents.message_content = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f'✅ Connected as {bot.user}')
        print(f'🌍 Bot is in {len(bot.guilds)} guilds')
        
        # Find CARTEL guild
        cartel_guild = None
        for guild in bot.guilds:
            print(f"  - {guild.name} ({guild.id})")
            if "CARTEL" in guild.name.upper():
                cartel_guild = guild
                break
        
        if cartel_guild:
            print(f"🎯 Found CARTEL guild: {cartel_guild.name}")
            
            # Find a channel to test
            for channel in cartel_guild.text_channels:
                if channel.name in ['general', 'bot-testing', 'test']:
                    try:
                        await channel.send("🚨 **BACKGROUND SYSTEM TEST**\n\nTesting if price refresh and city updates are working...")
                        print(f"✅ Sent test message to #{channel.name}")
                        break
                    except Exception as e:
                        print(f"❌ Failed to send message to #{channel.name}: {e}")
        
        # Force trigger background systems
        try:
            print("🔄 Attempting to force start background systems...")
            
            # Import and initialize systems
            from utils.server_name_manager import ServerNameManager
            from utils.postgresql_city_monitor import PostgreSQLCityMonitor
            from utils.guild_config import GuildConfigDatabase
            
            guild_config_db = GuildConfigDatabase()
            
            # Test server name manager
            server_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
            print("📊 Starting server name rotation system...")
            await server_manager.start_rotation_system()
            print("✅ Server name rotation started")
            
            # Test city monitoring
            city_monitor = PostgreSQLCityMonitor(bot)
            print("🌍 Starting city monitoring system...")
            await city_monitor.start_monitoring()
            print("✅ City monitoring started")
            
            # Wait a bit then test rotation
            await asyncio.sleep(5)
            
            print("🔄 Testing manual rotation...")
            await city_monitor.rotate_to_next_city()
            print("✅ City rotation test completed")
            
            print("🔄 Testing manual price refresh...")
            await server_manager.refresh_server_names()
            print("✅ Price refresh test completed")
            
        except Exception as e:
            print(f"❌ Background system test failed: {e}")
            import traceback
            traceback.print_exc()
        
        await bot.close()
    
    try:
        await bot.start(TOKEN)
    except Exception as e:
        print(f"❌ Bot failed to start: {e}")

if __name__ == "__main__":
    asyncio.run(test_discord_connection())