#!/usr/bin/env python3
"""
Force update server name with current crypto prices
"""
import asyncio
import logging
import sys
import os
import discord

# Add current directory to path
sys.path.append('.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_server_name_update():
    """Force update server name with current prices"""
    
    logger.info("💰 FORCING SERVER NAME UPDATE...")
    
    try:
        # Get Discord token
        discord_token = os.getenv('DISCORD_TOKEN')
        if not discord_token:
            logger.error("❌ No Discord token found")
            return
            
        # Create Discord client
        intents = discord.Intents.default()
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Get CARTEL guild
                guild_id = 872042429472178208
                guild = client.get_guild(guild_id)
                if not guild:
                    logger.error(f"❌ Guild {guild_id} not found")
                    await client.close()
                    return
                    
                logger.info(f"✅ Found guild: {guild.name}")
                
                # Get current crypto prices
                from utils.server_name_manager import ServerNameManager
                from utils.guild_config import GuildConfigDatabase
                
                # Mock bot for price access
                class MockBot:
                    def __init__(self):
                        self.user = client.user
                        
                    async def get_guild(self, guild_id):
                        return guild
                        
                mock_bot = MockBot()
                guild_config_db = GuildConfigDatabase()
                server_manager = ServerNameManager(mock_bot, guild_config_db)
                
                # Get current prices
                prices = await server_manager.get_crypto_prices()
                if not prices:
                    logger.error("❌ Failed to get crypto prices")
                    await client.close()
                    return
                    
                logger.info(f"✅ Got crypto prices: {prices}")
                
                # Generate new server name
                new_name = await server_manager.generate_server_name(guild_id, prices)
                if not new_name:
                    logger.error("❌ Failed to generate server name")
                    await client.close()
                    return
                    
                logger.info(f"🏷️ New server name: {new_name}")
                
                # Update server name
                await guild.edit(name=new_name)
                logger.info("✅ Server name updated successfully!")
                
                # Update database
                await server_manager.update_last_price_refresh(guild_id)
                logger.info("✅ Database updated")
                
            except Exception as e:
                logger.error(f"❌ Error updating server name: {e}")
                import traceback
                traceback.print_exc()
            
            await client.close()
            
        # Start the client
        await client.start(discord_token)
        
    except Exception as e:
        logger.error(f"❌ Server name update failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(force_server_name_update())