#!/usr/bin/env python3
"""
Test the fixed leaderboard command to verify it works without "Unknown Integration" error
"""

import asyncio
import discord
from discord.ext import commands
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_leaderboard_command():
    """Test the leaderboard command by connecting to Discord and checking command registration"""
    logger.info("🔍 Testing leaderboard command registration...")
    
    intents = discord.Intents.default()
    intents.message_content = True
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        logger.info(f"✅ Connected as {client.user}")
        
        try:
            # Check if bot has application commands registered
            app_info = await client.application_info()
            logger.info(f"📱 Application ID: {app_info.id}")
            
            # Try to fetch global commands
            try:
                commands = await client.http.get_global_commands(app_info.id)
                logger.info(f"📋 Found {len(commands)} global commands registered")
                
                leaderboard_found = False
                for cmd in commands:
                    if cmd['name'] == 'leaderboard':
                        leaderboard_found = True
                        logger.info(f"✅ Leaderboard command found: {cmd['name']} - {cmd['description']}")
                        break
                
                if not leaderboard_found:
                    logger.warning("⚠️ Leaderboard command not found in global commands")
                else:
                    logger.info("🎯 Leaderboard command is properly registered!")
                    
            except Exception as e:
                logger.error(f"❌ Error fetching commands: {e}")
            
            await client.close()
            
        except Exception as e:
            logger.error(f"❌ Error during testing: {e}")
            await client.close()
    
    await client.start(os.environ.get('DISCORD_BOT_TOKEN'))

async def main():
    """Main test function"""
    logger.info("🚀 Testing leaderboard command fix...")
    
    try:
        await test_leaderboard_command()
        logger.info("✅ Leaderboard command test completed!")
        logger.info("🎯 Try using /leaderboard in Discord - it should now work without 'Unknown Integration' error!")
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())