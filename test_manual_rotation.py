
#!/usr/bin/env python3
"""
Manual Server Name Rotation Test
Manually trigger server name rotation to test the system
"""

import os
import sys
import asyncio
import logging
from datetime import datetime, timezone

# Add the parent directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.server_name_manager import ServerNameManager
from utils.guild_config import GuildConfigDB
import discord

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class TestBot:
    """Test bot class for manual rotation"""
    def __init__(self, token):
        self.token = token
        self.client = None
        
    async def start_client(self):
        """Start Discord client"""
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        self.client = discord.Client(intents=intents)
        
        @self.client.event
        async def on_ready():
            logger.info(f"✅ Connected as {self.client.user}")
        
        await self.client.login(self.token)
        await self.client.connect()
        
    def get_guild(self, guild_id):
        """Get guild by ID"""
        return self.client.get_guild(guild_id)

async def manual_server_name_rotation():
    """Manually trigger server name rotation"""
    print("🔄 MANUAL SERVER NAME ROTATION TEST")
    print("=" * 50)
    
    try:
        # Get Discord token
        discord_token = os.getenv('DISCORD_TOKEN')
        if not discord_token:
            print("❌ No Discord token found in environment variables")
            return False
            
        # Initialize components
        guild_config_db = GuildConfigDB()
        bot = TestBot(discord_token)
        
        # Start Discord client
        print("🤖 Starting Discord client...")
        await bot.start_client()
        
        # Initialize server name manager
        server_name_manager = ServerNameManager(bot.client, guild_config_db=guild_config_db)
        
        # Test guild ID (your server)
        test_guild_id = 872042429472178208
        
        print(f"🎯 Testing manual rotation for guild: {test_guild_id}")
        
        # Get current configuration
        print("\n1️⃣ Checking current configuration...")
        config = server_name_manager.get_guild_config(test_guild_id)
        if not config:
            print("❌ No server name configuration found")
            print("💡 Please set up server names first using the Discord bot commands")
            return False
            
        print(f"✅ Configuration found:")
        print(f"   - Rotation enabled: {config.get('rotation_enabled', False)}")
        print(f"   - Current index: {config.get('current_name_index', 0)}")
        print(f"   - Rotation mode: {config.get('rotation_mode', 'sequential')}")
        
        # Get server names
        print("\n2️⃣ Checking available server names...")
        names = server_name_manager.get_guild_names(test_guild_id)
        if not names:
            print("❌ No server names configured")
            print("💡 Please add server names first using the Discord bot commands")
            return False
            
        print(f"✅ Found {len(names)} server names:")
        current_index = config.get('current_name_index', 0)
        for i, name in enumerate(names):
            current = " (CURRENT)" if i == current_index else ""
            print(f"   {i}: {name}{current}")
        
        # Get current guild info
        guild = bot.get_guild(test_guild_id)
        if not guild:
            print(f"❌ Guild {test_guild_id} not found")
            return False
            
        print(f"\n3️⃣ Current server name: '{guild.name}'")
        
        # Confirm manual rotation
        print(f"\n4️⃣ Manual rotation details:")
        print(f"   - Current index: {current_index}")
        print(f"   - Total names: {len(names)}")
        print(f"   - Rotation mode: {config.get('rotation_mode', 'sequential')}")
        
        next_index = (current_index + 1) % len(names) if config.get('rotation_mode', 'sequential') == 'sequential' else None
        if next_index is not None:
            print(f"   - Next name will be: '{names[next_index]}' (index {next_index})")
        
        # Perform manual rotation
        print(f"\n5️⃣ Performing manual rotation...")
        try:
            await server_name_manager.rotate_guild_name(
                test_guild_id,
                current_index,
                config.get('rotation_mode', 'sequential'),
                'manual'
            )
            
            print("✅ Manual rotation completed!")
            
            # Wait a moment for Discord to update
            await asyncio.sleep(2)
            
            # Check new name
            updated_guild = bot.get_guild(test_guild_id)
            if updated_guild:
                print(f"🎉 New server name: '{updated_guild.name}'")
                
                # Get updated config
                updated_config = server_name_manager.get_guild_config(test_guild_id)
                new_index = updated_config.get('current_name_index', 0)
                print(f"📊 Updated index: {new_index}")
                
                if new_index != current_index:
                    print("✅ Index successfully updated")
                else:
                    print("⚠️ Index did not change - this may be normal for single-name rotations")
                    
            else:
                print("⚠️ Could not fetch updated guild info")
                
        except Exception as e:
            print(f"❌ Manual rotation failed: {e}")
            return False
            
        print("\n" + "=" * 50)
        print("✅ MANUAL SERVER NAME ROTATION TEST COMPLETED")
        return True
        
    except Exception as e:
        logger.error(f"Error in manual rotation test: {e}")
        print(f"\n❌ Test failed with error: {e}")
        return False
    finally:
        # Clean up
        if 'bot' in locals() and bot.client:
            await bot.client.close()

if __name__ == "__main__":
    try:
        result = asyncio.run(manual_server_name_rotation())
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print("\n⏹️ Manual rotation test cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Fatal error: {e}")
        sys.exit(1)
