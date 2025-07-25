#!/usr/bin/env python3
"""
Force Price Update Now - Immediate server name update
"""

import asyncio
import logging
import psycopg2
import aiohttp
import os
import discord
from discord.ext import commands

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_price_update():
    """Force immediate price update and server name change"""
    logger.info("🚀 FORCING IMMEDIATE PRICE UPDATE...")
    
    try:
        # Get current price
        async with aiohttp.ClientSession() as session:
            url = "https://api.coingecko.com/api/v3/simple/price?ids=litecoin&vs_currencies=usd"
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    ltc_price = data['litecoin']['usd']
                    logger.info(f"✅ Fetched LTC price: ${ltc_price}")
                else:
                    logger.error(f"❌ Price fetch failed: {response.status}")
                    return
        
        # Connect to Discord
        token = os.getenv('DISCORD_TOKEN')
        if not token:
            logger.error("❌ DISCORD_TOKEN not found")
            return
        
        intents = discord.Intents.default()
        intents.guilds = True
        bot = commands.Bot(command_prefix='!', intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"✅ Connected as {bot.user}")
            
            # Get CARTEL guild
            guild = bot.get_guild(872042429472178208)
            if not guild:
                logger.error("❌ CARTEL guild not found")
                await bot.close()
                return
            
            # Update server name immediately
            new_name = f"🇫🇷 CARTEL • ltc ${ltc_price:.2f}"
            old_name = guild.name
            
            try:
                await guild.edit(name=new_name)
                logger.info(f"✅ FORCE UPDATED SERVER NAME: {old_name} → {new_name}")
                
                # Update database
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                cur = conn.cursor()
                
                cur.execute("""
                    UPDATE price_refresh_status 
                    SET last_refresh = NOW(), current_prices = %s
                    WHERE guild_id = %s
                """, (f'{{"ltc": {ltc_price}}}', 872042429472178208))
                
                conn.commit()
                conn.close()
                
                logger.info("✅ Database updated with new price")
                logger.info("🎯 PRICE UPDATE COMPLETE - Server name should be visible now!")
                
            except discord.Forbidden:
                logger.error("❌ No permission to change server name")
            except Exception as e:
                logger.error(f"❌ Error updating server name: {e}")
            
            await bot.close()
        
        await bot.start(token)
        
    except Exception as e:
        logger.error(f"❌ Force update failed: {e}")

if __name__ == "__main__":
    asyncio.run(force_price_update())