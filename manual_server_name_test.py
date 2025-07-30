
#!/usr/bin/env python3
"""
Manual Server Name Rotation and Price Refresh Test
Manually triggers server name rotation and price refresh for testing
"""

import os
import sys
import asyncio
import logging
from datetime import datetime, timezone
import discord
from discord.ext import commands

# Add utils to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.server_name_manager import ServerNameManager
from utils.guild_config import GuildConfigDB

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def manual_server_name_test():
    """Manually test server name rotation and price refresh"""
    print("🔄 MANUAL SERVER NAME ROTATION AND PRICE REFRESH TEST")
    print("=" * 60)
    
    try:
        # Get Discord token
        discord_token = os.getenv('DISCORD_TOKEN')
        if not discord_token:
            logger.error("❌ No Discord token found")
            return
        
        # Create Discord bot
        intents = discord.Intents.default()
        intents.guilds = True
        bot = commands.Bot(command_prefix='!', intents=intents)
        
        # Initialize components
        guild_config_db = GuildConfigDB()
        server_name_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
        
        # Test guild ID (CARTEL)
        test_guild_id = 872042429472178208
        
        @bot.event
        async def on_ready():
            logger.info(f"✅ Connected as {bot.user}")
            
            try:
                # Get guild
                guild = bot.get_guild(test_guild_id)
                if not guild:
                    logger.error(f"❌ Guild {test_guild_id} not found")
                    await bot.close()
                    return
                
                logger.info(f"🏛️ Found guild: {guild.name}")
                logger.info(f"📝 Current server name: {guild.name}")
                
                # 1. Check current configuration
                print("\n1️⃣ CHECKING CURRENT CONFIGURATION...")
                config = server_name_manager.get_guild_config(test_guild_id)
                if config:
                    print(f"✅ Configuration found:")
                    print(f"   - Rotation enabled: {config.get('rotation_enabled', False)}")
                    print(f"   - Rotation interval: {config.get('rotation_interval_hours', 1)} hours")
                    print(f"   - Current index: {config.get('current_name_index', 0)}")
                    print(f"   - Rotation mode: {config.get('rotation_mode', 'sequential')}")
                    print(f"   - Last rotation: {config.get('last_rotation', 'Never')}")
                else:
                    print("❌ No configuration found")
                    await bot.close()
                    return
                
                # 2. Check server names
                print("\n2️⃣ CHECKING SERVER NAMES...")
                names = server_name_manager.get_guild_names(test_guild_id)
                if names:
                    print(f"✅ Found {len(names)} server names:")
                    for i, name in enumerate(names):
                        current = " (CURRENT)" if i == config.get('current_name_index', 0) else ""
                        print(f"   {i}: {name}{current}")
                else:
                    print("❌ No server names configured")
                    await bot.close()
                    return
                
                # 3. Manual server name rotation
                print("\n3️⃣ PERFORMING MANUAL SERVER NAME ROTATION...")
                old_name = guild.name
                
                try:
                    current_index = config.get('current_name_index', 0)
                    mode = config.get('rotation_mode', 'sequential')
                    
                    print(f"🔄 Starting manual rotation...")
                    print(f"   - Current index: {current_index}")
                    print(f"   - Mode: {mode}")
                    print(f"   - Current name: {old_name}")
                    
                    # Perform manual rotation
                    await server_name_manager.rotate_guild_name(
                        test_guild_id, 
                        current_index, 
                        mode,
                        'manual'
                    )
                    
                    # Wait a moment for the change to take effect
                    await asyncio.sleep(2)
                    
                    # Get updated guild and name
                    updated_guild = bot.get_guild(test_guild_id)
                    new_name = updated_guild.name if updated_guild else guild.name
                    
                    print(f"✅ Manual rotation completed!")
                    print(f"   - Previous name: {old_name}")
                    print(f"   - New name: {new_name}")
                    print(f"   - Name changed: {new_name != old_name}")
                    
                    # Check updated configuration
                    updated_config = server_name_manager.get_guild_config(test_guild_id)
                    new_index = updated_config.get('current_name_index', 0)
                    print(f"   - New index: {new_index}")
                    print(f"   - Index changed: {new_index != current_index}")
                    
                except Exception as e:
                    print(f"❌ Manual rotation failed: {e}")
                    logger.error(f"Manual rotation error: {e}")
                
                # 4. Manual price refresh
                print("\n4️⃣ PERFORMING MANUAL PRICE REFRESH...")
                
                try:
                    # Clear price cache to force fresh prices
                    server_name_manager.price_cache.clear()
                    server_name_manager.cache_expiry.clear()
                    print("🧹 Cleared price cache to force fresh prices")
                    
                    # Get current server name for price processing
                    current_guild = bot.get_guild(test_guild_id)
                    current_server_name = current_guild.name if current_guild else guild.name
                    
                    print(f"💰 Current server name before price refresh: {current_server_name}")
                    
                    # Force price refresh
                    await server_name_manager.refresh_guild_prices(test_guild_id)
                    
                    # Wait for the change
                    await asyncio.sleep(3)
                    
                    # Get updated name after price refresh
                    refreshed_guild = bot.get_guild(test_guild_id)
                    refreshed_name = refreshed_guild.name if refreshed_guild else current_server_name
                    
                    print(f"✅ Manual price refresh completed!")
                    print(f"   - Name before refresh: {current_server_name}")
                    print(f"   - Name after refresh: {refreshed_name}")
                    print(f"   - Prices updated: {'Yes' if refreshed_name != current_server_name else 'No change'}")
                    
                except Exception as e:
                    print(f"❌ Manual price refresh failed: {e}")
                    logger.error(f"Manual price refresh error: {e}")
                
                # 5. Test dynamic price processing
                print("\n5️⃣ TESTING DYNAMIC PRICE PROCESSING...")
                try:
                    test_templates = [
                        "🇷🇺 CARTEL • 𝗯𝘁𝗰 ${btc_price}",
                        "CARTEL • 𝗲𝘁𝗵 ${eth_price} • 𝘁𝗼𝗻 ${ton_price}",
                        "Trading Hub • BTC {btc_short} • ETH {eth_short}"
                    ]
                    
                    for template in test_templates:
                        processed = await server_name_manager.process_dynamic_name(template)
                        print(f"📝 Template: {template}")
                        print(f"💰 Processed: {processed}")
                        print()
                        
                except Exception as e:
                    print(f"❌ Price processing test failed: {e}")
                
                print("\n" + "=" * 60)
                print("✅ MANUAL SERVER NAME ROTATION AND PRICE REFRESH TEST COMPLETED")
                print("=" * 60)
                
                # Close the bot
                await bot.close()
                
            except Exception as e:
                logger.error(f"Error in manual test: {e}")
                await bot.close()
        
        # Start the bot
        await bot.start(discord_token)
        
    except Exception as e:
        logger.error(f"Error in manual server name test: {e}")
        print(f"\n❌ Test failed with error: {e}")

if __name__ == "__main__":
    asyncio.run(manual_server_name_test())
