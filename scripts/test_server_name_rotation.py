
#!/usr/bin/env python3
"""
Server Name Rotation Test
Tests the server name rotation system to ensure it's working properly
"""

import os
import sys
import asyncio
import logging
from datetime import datetime, timezone

# Add the parent directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.server_name_manager import ServerNameManager
from utils.guild_config import GuildConfigDB
import discord

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MockBot:
    """Mock bot for testing"""
    def __init__(self):
        self.guilds = []
    
    def get_guild(self, guild_id):
        return MockGuild(guild_id)

class MockGuild:
    """Mock guild for testing"""
    def __init__(self, guild_id):
        self.id = guild_id
        self.name = "Test Server"
    
    async def edit(self, name):
        logger.info(f"Mock guild edit: changing name to '{name}'")
        self.name = name

async def test_server_name_rotation():
    """Test the server name rotation system"""
    print("🔄 TESTING SERVER NAME ROTATION SYSTEM")
    print("=" * 50)
    
    try:
        # Initialize components
        guild_config_db = GuildConfigDB()
        bot = MockBot()
        server_name_manager = ServerNameManager(bot, guild_config_db)
        
        # Test guild ID
        test_guild_id = 872042429472178208
        
        print(f"📊 Testing with guild ID: {test_guild_id}")
        
        # 1. Check current configuration
        print("\n1️⃣ Checking current configuration...")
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
            return
        
        # 2. Check server names
        print("\n2️⃣ Checking server names...")
        names = server_name_manager.get_guild_names(test_guild_id)
        if names:
            print(f"✅ Found {len(names)} server names:")
            for i, name in enumerate(names):
                current = " (CURRENT)" if i == config.get('current_name_index', 0) else ""
                print(f"   {i}: {name}{current}")
        else:
            print("❌ No server names configured")
            return
        
        # 3. Test rotation timing check
        print("\n3️⃣ Testing rotation timing...")
        should_rotate = server_name_manager.should_rotate_now(test_guild_id)
        print(f"Should rotate now: {should_rotate}")
        
        if config.get('last_rotation'):
            from datetime import datetime
            try:
                last_rotation = datetime.fromisoformat(config['last_rotation'])
                time_since = datetime.now() - last_rotation
                interval_hours = config.get('rotation_interval_hours', 1)
                hours_since = time_since.total_seconds() / 3600
                print(f"Hours since last rotation: {hours_since:.2f}")
                print(f"Rotation interval: {interval_hours} hours")
                print(f"Next rotation due in: {max(0, interval_hours - hours_since):.2f} hours")
            except Exception as e:
                print(f"Error parsing last rotation time: {e}")
        
        # 4. Test manual rotation
        print("\n4️⃣ Testing manual rotation...")
        try:
            current_index = config.get('current_name_index', 0)
            mode = config.get('rotation_mode', 'sequential')
            
            print(f"Current index: {current_index}")
            print(f"Mode: {mode}")
            
            # Perform test rotation
            await server_name_manager.rotate_guild_name(
                test_guild_id, 
                current_index, 
                mode,
                'test'
            )
            
            # Check new configuration
            updated_config = server_name_manager.get_guild_config(test_guild_id)
            new_index = updated_config.get('current_name_index', 0)
            
            print(f"✅ Rotation test completed!")
            print(f"   - New index: {new_index}")
            print(f"   - Index changed: {new_index != current_index}")
            
        except Exception as e:
            print(f"❌ Rotation test failed: {e}")
        
        # 5. Test price processing
        print("\n5️⃣ Testing price processing...")
        try:
            test_name = "CARTEL • 𝗯𝘁𝗰 ${btc} | 𝗲𝘁𝗵 ${eth}"
            processed_name = await server_name_manager.process_dynamic_name(test_name)
            print(f"✅ Price processing test:")
            print(f"   - Original: {test_name}")
            print(f"   - Processed: {processed_name}")
            
            # Check if prices were actually replaced
            has_btc = "${btc}" not in processed_name
            has_eth = "${eth}" not in processed_name
            print(f"   - BTC price replaced: {has_btc}")
            print(f"   - ETH price replaced: {has_eth}")
            
        except Exception as e:
            print(f"❌ Price processing test failed: {e}")
        
        # 6. Test background task status
        print("\n6️⃣ Checking background task status...")
        try:
            rotation_task_running = hasattr(server_name_manager, 'rotation_task') and \
                                  server_name_manager.rotation_task and \
                                  not server_name_manager.rotation_task.done()
            price_task_running = hasattr(server_name_manager, 'price_refresh_task') and \
                               server_name_manager.price_refresh_task and \
                               not server_name_manager.price_refresh_task.done()
            
            print(f"Rotation task running: {rotation_task_running}")
            print(f"Price refresh task running: {price_task_running}")
            
        except Exception as e:
            print(f"Error checking background tasks: {e}")
        
        print("\n" + "=" * 50)
        print("✅ SERVER NAME ROTATION TEST COMPLETED")
        
    except Exception as e:
        logger.error(f"Error in server name rotation test: {e}")
        print(f"\n❌ Test failed with error: {e}")

if __name__ == "__main__":
    asyncio.run(test_server_name_rotation())
