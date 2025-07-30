
#!/usr/bin/env python3
"""
Test server name rotation notification system
"""

import asyncio
import discord
import os
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_rotation_notification():
    """Test the server name rotation notification system"""
    
    # Discord setup
    DISCORD_TOKEN = os.getenv('DISCORD_BOT_TOKEN')
    if not DISCORD_TOKEN:
        logger.error("DISCORD_BOT_TOKEN not found")
        return
    
    intents = discord.Intents.default()
    intents.message_content = True
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        logger.info(f"🤖 Connected as {client.user}")
        
        try:
            # Test guild ID (CARTEL)
            guild_id = 872042429472178208
            guild = client.get_guild(guild_id)
            
            if not guild:
                logger.error(f"Guild {guild_id} not found")
                await client.close()
                return
            
            logger.info(f"📍 Testing rotation notification for: {guild.name}")
            
            # Initialize server name manager
            from utils.server_name_manager import ServerNameManager
            from utils.guild_config import GuildConfigDatabase
            
            guild_config_db = GuildConfigDatabase()
            server_name_manager = ServerNameManager(client, guild_config_db=guild_config_db)
            
            # Get current server name
            current_name = guild.name
            logger.info(f"🏷️ Current server name: {current_name}")
            
            # Test notification with fake rotation
            await server_name_manager.send_rotation_notification(
                guild_id=guild_id,
                old_name=current_name,
                new_name="🧪 TEST ROTATION • $BTC 98,234",
                success=True,
                error_msg=""
            )
            
            logger.info("✅ Test notification sent!")
            
            # Wait a moment then test failed notification
            await asyncio.sleep(2)
            
            await server_name_manager.send_rotation_notification(
                guild_id=guild_id,
                old_name=current_name,
                new_name="🧪 FAILED TEST",
                success=False,
                error_msg="This is a test error message for notification testing"
            )
            
            logger.info("✅ Test error notification sent!")
            
        except Exception as e:
            logger.error(f"❌ Test failed: {e}")
            import traceback
            traceback.print_exc()
        
        await client.close()
    
    await client.start(DISCORD_TOKEN)

if __name__ == "__main__":
    asyncio.run(test_rotation_notification())
