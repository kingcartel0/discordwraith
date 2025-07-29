
#!/usr/bin/env python3
"""
Test Server Name Rotation System
Comprehensive test to ensure rotation is working properly
"""

import asyncio
import discord
import os
import sys
import logging
from datetime import datetime, timezone

# Add utils to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.server_name_manager import ServerNameManager
from utils.guild_config import GuildConfigDatabase

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestBot:
    """Mock bot for testing"""
    def __init__(self, token):
        self.token = token
        self.guilds = []
        self.client = None
        
    async def connect(self):
        """Connect to Discord"""
        intents = discord.Intents.default()
        intents.guilds = True
        self.client = discord.Client(intents=intents)
        
        @self.client.event
        async def on_ready():
            logger.info(f"✅ Test bot connected as {self.client.user}")
            self.guilds = self.client.guilds
        
        await self.client.start(self.token)
        
    def get_guild(self, guild_id):
        """Get guild by ID"""
        if self.client:
            return self.client.get_guild(guild_id)
        return None

async def test_rotation_system():
    """Test the complete rotation system"""
    print("🔄 TESTING SERVER NAME ROTATION SYSTEM")
    print("=" * 60)
    
    try:
        # Get Discord token
        token = os.getenv('DISCORD_BOT_TOKEN')
        if not token:
            print("❌ DISCORD_BOT_TOKEN not found")
            return
            
        # Initialize components
        guild_config_db = GuildConfigDatabase()
        bot = TestBot(token)
        
        # Connect bot (in background)
        async def connect_bot():
            try:
                await bot.connect()
            except Exception as e:
                logger.error(f"Bot connection error: {e}")
        
        # Start bot connection
        bot_task = asyncio.create_task(connect_bot())
        
        # Wait a moment for connection
        await asyncio.sleep(5)
        
        # Initialize server name manager
        server_name_manager = ServerNameManager(bot, guild_config_db)
        
        # Test guild ID (CARTEL)
        test_guild_id = 872042429472178208
        
        print(f"\n1️⃣ Testing guild configuration for {test_guild_id}")
        config = server_name_manager.get_guild_config(test_guild_id)
        if config:
            print(f"✅ Configuration found:")
            print(f"   - Rotation enabled: {config.get('rotation_enabled', False)}")
            print(f"   - Interval: {config.get('rotation_interval_hours', 1)} hours")
            print(f"   - Current index: {config.get('current_name_index', 0)}")
            print(f"   - Mode: {config.get('rotation_mode', 'sequential')}")
        else:
            print("❌ No configuration found")
            
        print(f"\n2️⃣ Testing server names")
        names = server_name_manager.get_guild_names(test_guild_id)
        if names:
            print(f"✅ Found {len(names)} server names:")
            for i, name in enumerate(names):
                current = " (CURRENT)" if config and i == config.get('current_name_index', 0) else ""
                print(f"   {i}: {name}{current}")
        else:
            print("❌ No server names configured")
            
        print(f"\n3️⃣ Testing rotation system startup")
        result = await server_name_manager.start_rotation_system()
        if result:
            print("✅ Rotation system started successfully")
        else:
            print("❌ Failed to start rotation system")
            
        print(f"\n4️⃣ Testing manual rotation")
        if config and names:
            try:
                current_index = config.get('current_name_index', 0)
                mode = config.get('rotation_mode', 'sequential')
                
                print(f"Current index: {current_index}, Mode: {mode}")
                await server_name_manager.rotate_guild_name(
                    test_guild_id, 
                    current_index, 
                    mode, 
                    'test'
                )
                print("✅ Manual rotation test completed")
                
                # Check new configuration
                updated_config = server_name_manager.get_guild_config(test_guild_id)
                new_index = updated_config.get('current_name_index', 0)
                print(f"New index: {new_index}")
                
            except Exception as e:
                print(f"❌ Manual rotation failed: {e}")
                
        print(f"\n5️⃣ Testing price processing")
        try:
            test_name = "CARTEL • btc ${btc} | eth ${eth}"
            processed = await server_name_manager.process_dynamic_name(test_name)
            print(f"✅ Price processing test:")
            print(f"   Original: {test_name}")
            print(f"   Processed: {processed}")
        except Exception as e:
            print(f"❌ Price processing failed: {e}")
            
        print(f"\n6️⃣ Checking background tasks")
        rotation_running = hasattr(server_name_manager, 'rotation_task') and \
                          server_name_manager.rotation_task and \
                          not server_name_manager.rotation_task.done()
        price_running = hasattr(server_name_manager, 'price_refresh_task') and \
                       server_name_manager.price_refresh_task and \
                       not server_name_manager.price_refresh_task.done()
                       
        print(f"Rotation task running: {rotation_running}")
        print(f"Price refresh task running: {price_running}")
        
        print("\n" + "=" * 60)
        print("✅ ROTATION SYSTEM TEST COMPLETED")
        
        # Cancel bot task
        bot_task.cancel()
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_rotation_system())
#!/usr/bin/env python3
"""
Test Server Name Rotation System
Comprehensive test to ensure rotation is working properly
"""

import asyncio
import discord
import os
import sys
import logging
from datetime import datetime, timezone

# Add utils to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.server_name_manager import ServerNameManager
from utils.guild_config import GuildConfigDatabase

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestBot:
    """Mock bot for testing"""
    def __init__(self, token):
        self.token = token
        self.guilds = []
        self.client = None
        
    async def connect(self):
        """Connect to Discord"""
        intents = discord.Intents.default()
        intents.guilds = True
        self.client = discord.Client(intents=intents)
        
        @self.client.event
        async def on_ready():
            logger.info(f"✅ Test bot connected as {self.client.user}")
            self.guilds = self.client.guilds
        
        await self.client.start(self.token)
        
    def get_guild(self, guild_id):
        """Get guild by ID"""
        if self.client:
            return self.client.get_guild(guild_id)
        return None

async def test_rotation_system():
    """Test the complete rotation system"""
    print("🔄 TESTING SERVER NAME ROTATION SYSTEM")
    print("=" * 60)
    
    try:
        # Get Discord token
        token = os.getenv('DISCORD_BOT_TOKEN')
        if not token:
            print("❌ DISCORD_BOT_TOKEN not found")
            return
            
        # Initialize components
        guild_config_db = GuildConfigDatabase()
        bot = TestBot(token)
        
        # Connect bot (in background)
        async def connect_bot():
            try:
                await bot.connect()
            except Exception as e:
                logger.error(f"Bot connection error: {e}")
        
        # Start bot connection
        bot_task = asyncio.create_task(connect_bot())
        
        # Wait a moment for connection
        await asyncio.sleep(5)
        
        # Initialize server name manager
        server_name_manager = ServerNameManager(bot, guild_config_db)
        
        # Test guild ID (CARTEL)
        test_guild_id = 872042429472178208
        
        print(f"\n1️⃣ Testing guild configuration for {test_guild_id}")
        config = server_name_manager.get_guild_config(test_guild_id)
        if config:
            print(f"✅ Configuration found:")
            print(f"   - Rotation enabled: {config.get('rotation_enabled', False)}")
            print(f"   - Interval: {config.get('rotation_interval_hours', 1)} hours")
            print(f"   - Current index: {config.get('current_name_index', 0)}")
            print(f"   - Mode: {config.get('rotation_mode', 'sequential')}")
        else:
            print("❌ No configuration found")
            
        print(f"\n2️⃣ Testing server names")
        names = server_name_manager.get_guild_names(test_guild_id)
        if names:
            print(f"✅ Found {len(names)} server names:")
            for i, name in enumerate(names):
                current = " (CURRENT)" if config and i == config.get('current_name_index', 0) else ""
                print(f"   {i}: {name}{current}")
        else:
            print("❌ No server names configured")
            
        print(f"\n3️⃣ Testing rotation system startup")
        result = await server_name_manager.start_rotation_system()
        if result:
            print("✅ Rotation system started successfully")
        else:
            print("❌ Failed to start rotation system")
            
        print(f"\n4️⃣ Testing manual rotation")
        if config and names:
            try:
                current_index = config.get('current_name_index', 0)
                mode = config.get('rotation_mode', 'sequential')
                
                print(f"Current index: {current_index}, Mode: {mode}")
                await server_name_manager.rotate_guild_name(
                    test_guild_id, 
                    current_index, 
                    mode, 
                    'test'
                )
                print("✅ Manual rotation test completed")
                
                # Check new configuration
                updated_config = server_name_manager.get_guild_config(test_guild_id)
                new_index = updated_config.get('current_name_index', 0)
                print(f"New index: {new_index}")
                
            except Exception as e:
                print(f"❌ Manual rotation failed: {e}")
                
        print(f"\n5️⃣ Testing price processing")
        try:
            test_name = "CARTEL • btc ${btc} | eth ${eth}"
            processed = await server_name_manager.process_dynamic_name(test_name)
            print(f"✅ Price processing test:")
            print(f"   Original: {test_name}")
            print(f"   Processed: {processed}")
        except Exception as e:
            print(f"❌ Price processing failed: {e}")
            
        print(f"\n6️⃣ Checking background tasks")
        rotation_running = hasattr(server_name_manager, 'rotation_task') and \
                          server_name_manager.rotation_task and \
                          not server_name_manager.rotation_task.done()
        price_running = hasattr(server_name_manager, 'price_refresh_task') and \
                       server_name_manager.price_refresh_task and \
                       not server_name_manager.price_refresh_task.done()
                       
        print(f"Rotation task running: {rotation_running}")
        print(f"Price refresh task running: {price_running}")
        
        print("\n" + "=" * 60)
        print("✅ ROTATION SYSTEM TEST COMPLETED")
        
        # Cancel bot task
        bot_task.cancel()
        
    except Exception as e:
        logger.error(f"Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_rotation_system())
