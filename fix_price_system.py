#!/usr/bin/env python3
"""
Fix Server Name Price System - Fix the Bitcoin price error
"""

import asyncio
import aiohttp
import discord
import logging
import os
import psycopg2
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def fix_server_price():
    """Fix the server name price system"""
    logger.info("🔧 Fixing server name price system...")
    
    try:
        # Create Discord client
        intents = discord.Intents.default()
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            # Get CARTEL guild
            guild_id = 872042429472178208
            guild = client.get_guild(guild_id)
            if not guild:
                logger.error("❌ Guild not found")
                await client.close()
                return
            
            logger.info(f"Current server name: {guild.name}")
            
            # Fetch Bitcoin price
            async with aiohttp.ClientSession() as session:
                try:
                    url = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd"
                    async with session.get(url) as response:
                        if response.status == 200:
                            data = await response.json()
                            btc_price = data['bitcoin']['usd']
                            
                            # Update server name with correct price
                            new_name = f"🇷🇺 CARTEL • 𝗯𝘁𝗰 ${btc_price:,.0f}"
                            
                            await guild.edit(name=new_name)
                            logger.info(f"✅ Fixed server name: {new_name}")
                            
                            # Update database
                            try:
                                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                                cur = conn.cursor()
                                
                                cur.execute("""
                                    UPDATE guild_configs 
                                    SET server_name_template = %s,
                                        price_refresh_interval = 3,
                                        last_price_update = NOW()
                                    WHERE guild_id = %s
                                """, (f"🇷🇺 CARTEL • 𝗯𝘁𝗰 ${{btc_price}}", guild_id))
                                
                                conn.commit()
                                cur.close()
                                conn.close()
                                
                                logger.info("✅ Database updated with correct template")
                                
                            except Exception as e:
                                logger.error(f"Database update error: {e}")
                                
                        else:
                            logger.error(f"Price API error: {response.status}")
                            
                except Exception as e:
                    logger.error(f"Price fetch error: {e}")
                    
                    # Set a fallback name without price
                    fallback_name = "🇷🇺 CARTEL • 𝗯𝘁𝗰 Updating..."
                    await guild.edit(name=fallback_name)
                    logger.info(f"✅ Set fallback name: {fallback_name}")
            
            await client.close()
        
        await client.start(os.getenv('DISCORD_BOT_TOKEN'))
        
    except Exception as e:
        logger.error(f"Fix error: {e}")

if __name__ == "__main__":
    asyncio.run(fix_server_price())