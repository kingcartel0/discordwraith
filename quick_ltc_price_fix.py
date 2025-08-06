#!/usr/bin/env python3
"""
Quick LTC Price Fix - Updates server name with current LTC price
Works independently without database dependencies
"""

import asyncio
import discord
import aiohttp
import os
import logging
import re
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class QuickLTCPriceFix:
    def __init__(self):
        self.discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        self.guild_id = 872042429472178208  # CARTEL guild ID
        self.session = None
    
    async def fetch_ltc_price(self):
        """Fetch current LTC price from CoinGecko"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
            
            url = "https://api.coingecko.com/api/v3/simple/price?ids=litecoin&vs_currencies=usd"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    ltc_price = data['litecoin']['usd']
                    logger.info(f"💰 LTC Price: ${ltc_price:.2f}")
                    return ltc_price
                elif response.status == 429:
                    # Try Binance as fallback
                    return await self.fetch_ltc_price_binance()
        except Exception as e:
            logger.error(f"❌ Error fetching LTC price from CoinGecko: {e}")
            return await self.fetch_ltc_price_binance()
        
        return None
    
    async def fetch_ltc_price_binance(self):
        """Fetch LTC price from Binance as fallback"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
            
            url = "https://api.binance.com/api/v3/ticker/24hr?symbol=LTCUSDT"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    ltc_price = float(data['lastPrice'])
                    logger.info(f"💰 LTC Price (Binance): ${ltc_price:.2f}")
                    return ltc_price
        except Exception as e:
            logger.error(f"❌ Error fetching LTC price from Binance: {e}")
        
        return None
    
    async def fix_server_name(self):
        """Fix server name by replacing {ltc_price} with actual price"""
        if not self.discord_token:
            logger.error("❌ No Discord token found")
            return False
        
        # Create Discord client
        intents = discord.Intents.default()
        intents.guilds = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Connected as {client.user}")
            
            try:
                # Get the guild
                guild = client.get_guild(self.guild_id)
                if not guild:
                    logger.error(f"❌ Guild {self.guild_id} not found")
                    await client.close()
                    return
                
                logger.info(f"🏢 Current server name: '{guild.name}'")
                
                # Check if server name contains {ltc_price}
                if '{ltc_price}' not in guild.name:
                    logger.info("✅ Server name doesn't contain {ltc_price} placeholder")
                    await client.close()
                    return
                
                # Fetch LTC price
                ltc_price = await self.fetch_ltc_price()
                if ltc_price is None:
                    logger.error("❌ Failed to fetch LTC price")
                    await client.close()
                    return
                
                # Format price (no decimal places for prices over $1000, 2 decimals for smaller)
                if ltc_price >= 1000:
                    price_str = f"${ltc_price:,.0f}"
                else:
                    price_str = f"${ltc_price:.2f}"
                
                # Replace {ltc_price} with actual price
                new_name = guild.name.replace('{ltc_price}', price_str)
                logger.info(f"🔄 Updating server name to: '{new_name}'")
                
                # Update server name
                await guild.edit(name=new_name)
                logger.info(f"✅ Successfully updated server name to: '{new_name}'")
                
            except Exception as e:
                logger.error(f"❌ Error fixing server name: {e}")
            finally:
                await client.close()
                if self.session:
                    await self.session.close()
        
        try:
            await client.start(self.discord_token)
        except Exception as e:
            logger.error(f"❌ Discord connection failed: {e}")
            return False
        
        return True

async def main():
    """Main entry point"""
    logger.info("🚀 Starting Quick LTC Price Fix")
    
    fixer = QuickLTCPriceFix()
    success = await fixer.fix_server_name()
    
    if success:
        logger.info("✅ LTC price fix completed successfully")
    else:
        logger.error("❌ LTC price fix failed")

if __name__ == "__main__":
    asyncio.run(main())