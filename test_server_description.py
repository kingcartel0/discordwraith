#!/usr/bin/env python3
"""
Quick test to verify server description changes are working
"""

import discord
import asyncio
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_description_change():
    """Test if we can change the server description"""
    bot_token = os.getenv('DISCORD_TOKEN')
    guild_id = 872042429472178208
    
    if not bot_token:
        logger.error("No DISCORD_TOKEN found")
        return
    
    # Create client with minimal intents
    intents = discord.Intents.default()
    intents.guilds = True
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        logger.info(f"Connected as {client.user}")
        
        # Get guild
        guild = client.get_guild(guild_id)
        if not guild:
            logger.error(f"Guild {guild_id} not found")
            await client.close()
            return
        
        logger.info(f"Found guild: {guild.name}")
        
        # Check permissions
        bot_perms = guild.me.guild_permissions
        logger.info(f"Bot permissions:")
        logger.info(f"  - manage_guild: {bot_perms.manage_guild}")
        logger.info(f"  - administrator: {bot_perms.administrator}")
        logger.info(f"  - manage_channels: {bot_perms.manage_channels}")
        logger.info(f"  - manage_roles: {bot_perms.manage_roles}")
        
        # Get current description
        current_desc = guild.description
        logger.info(f"Current description: {current_desc}")
        
        # Try to change description
        test_desc = "TEST DESCRIPTION CHANGE - WORKING"
        try:
            await guild.edit(description=test_desc)
            logger.info("✅ Description change successful!")
            
            # Wait 5 seconds then revert
            await asyncio.sleep(5)
            await guild.edit(description=current_desc or "Exclusive Community")
            logger.info("✅ Description reverted")
            
        except discord.Forbidden as e:
            logger.error(f"❌ Forbidden: {e}")
        except discord.HTTPException as e:
            logger.error(f"❌ HTTP Error: {e}")
        except Exception as e:
            logger.error(f"❌ Error: {e}")
        
        await client.close()
    
    try:
        await client.start(bot_token)
    except Exception as e:
        logger.error(f"Failed to start client: {e}")

if __name__ == "__main__":
    asyncio.run(test_description_change())