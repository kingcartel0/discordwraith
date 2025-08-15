#!/usr/bin/env python3
"""
Force rotation to BTC template - One-time script
"""

import asyncio
import discord
import os
import psycopg2
import aiohttp
import logging
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_btc_rotation():
    """Force rotate to BTC template"""
    
    database_url = os.getenv('DATABASE_URL')
    discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    guild_id = 872042429472178208
    
    if not discord_token:
        logger.error("No Discord token found")
        return
    
    intents = discord.Intents.default()
    intents.message_content = True
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        logger.info(f"Connected as {client.user}")
        
        try:
            # Get the guild
            guild = client.get_guild(guild_id)
            if not guild:
                logger.error(f"Guild {guild_id} not found")
                await client.close()
                return
            
            logger.info(f"Current server name: '{guild.name}'")
            
            # Fetch BTC price
            async with aiohttp.ClientSession() as session:
                async with session.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd") as response:
                    if response.status == 200:
                        data = await response.json()
                        btc_price = data['bitcoin']['usd']
                        logger.info(f"BTC Price: ${btc_price:.2f}")
                        
                        # Format price
                        if btc_price >= 1000:
                            price_str = f"${btc_price:,.0f}"
                        else:
                            price_str = f"${btc_price:.2f}"
                        
                        # Create new name with BTC template
                        new_name = f"🇲🇨 CARTEL • 𝗯𝘁𝗰 {price_str}"
                        
                        logger.info(f"Changing to: '{new_name}'")
                        
                        # Update Discord server name
                        await guild.edit(name=new_name)
                        
                        # Update database
                        conn = psycopg2.connect(database_url)
                        cur = conn.cursor()
                        
                        # Set BTC template as active
                        cur.execute("UPDATE server_names SET is_active = false WHERE guild_id = %s", (guild_id,))
                        cur.execute("UPDATE server_names SET is_active = true WHERE guild_id = %s AND id = 12", (guild_id,))
                        
                        # Update config to BTC template (index 1)
                        cur.execute("""
                            UPDATE server_name_config
                            SET current_name_index = 1,
                                last_rotation = %s
                            WHERE guild_id = %s
                        """, (datetime.now(timezone.utc), guild_id))
                        
                        conn.commit()
                        conn.close()
                        
                        logger.info(f"✅ Successfully changed to BTC template: '{new_name}'")
                    else:
                        logger.error(f"Failed to fetch BTC price: {response.status}")
            
        except Exception as e:
            logger.error(f"Error: {e}")
        finally:
            await client.close()
    
    await client.start(discord_token)

if __name__ == "__main__":
    asyncio.run(force_btc_rotation())