#!/usr/bin/env python3
"""
Force immediate price refresh with notifications
"""

import asyncio
import discord
import os
import psycopg2
import aiohttp
import logging
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_price_refresh():
    """Force immediate price refresh and send notification"""
    
    try:
        # Create Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"Connected as {client.user}")
            
            try:
                # Get current guild
                guild = client.get_guild(872042429472178208)
                if not guild:
                    logger.error("Guild not found")
                    return
                
                # Get price refresh config
                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                cur = conn.cursor()
                cur.execute("""
                    SELECT template, current_prices FROM price_refresh_status 
                    WHERE guild_id = %s AND enabled = true
                """, (872042429472178208,))
                result = cur.fetchone()
                
                if not result:
                    logger.error("No price refresh config found")
                    return
                
                template, current_prices = result
                logger.info(f"Current template: {template}")
                logger.info(f"Current prices: {current_prices}")
                
                # Fetch fresh LTC price
                async with aiohttp.ClientSession() as session:
                    url = "https://api.coingecko.com/api/v3/simple/price"
                    params = {'ids': 'litecoin', 'vs_currencies': 'usd'}
                    
                    async with session.get(url, params=params) as response:
                        if response.status == 200:
                            data = await response.json()
                            new_ltc_price = data['litecoin']['usd']
                            logger.info(f"Fetched fresh LTC price: ${new_ltc_price}")
                            
                            # Update server name
                            old_name = guild.name
                            new_name = template.replace("{ltc_price}", f"${new_ltc_price:.2f}")
                            
                            if new_name != old_name:
                                await guild.edit(name=new_name)
                                logger.info(f"Updated server name: {old_name} → {new_name}")
                            else:
                                logger.info(f"Server name unchanged: {guild.name}")
                            
                            # Get lifecycle channel
                            cur.execute("""
                                SELECT lifecycle_channel_id FROM guild_config 
                                WHERE guild_id = %s
                            """, (872042429472178208,))
                            lifecycle_result = cur.fetchone()
                            
                            if lifecycle_result and lifecycle_result[0]:
                                channel = client.get_channel(lifecycle_result[0])
                                if channel:
                                    # Send price notification
                                    embed = discord.Embed(
                                        title="💰 Price Refresh Update",
                                        description="Server name updated with latest cryptocurrency prices",
                                        color=0x00d4ff,
                                        timestamp=datetime.now(timezone.utc)
                                    )
                                    
                                    embed.add_field(
                                        name="🏷️ Server Name",
                                        value=f"**Previous:** `{old_name}`\n**Current:** `{new_name}`",
                                        inline=False
                                    )
                                    
                                    embed.add_field(
                                        name="📊 Price Update",
                                        value=f"**LTC:** ${new_ltc_price:.2f}",
                                        inline=True
                                    )
                                    
                                    embed.add_field(
                                        name="⏰ Update Time",
                                        value=f"<t:{int(datetime.now().timestamp())}:R>",
                                        inline=True
                                    )
                                    
                                    embed.set_footer(
                                        text="💰 Price Refresh System • Auto-update every 3 minutes",
                                        icon_url=guild.icon.url if guild.icon else None
                                    )
                                    
                                    await channel.send(embed=embed)
                                    logger.info(f"✅ Sent price notification to {channel.name}")
                            
                            # Update database
                            cur.execute("""
                                UPDATE price_refresh_status
                                SET last_refresh = NOW(),
                                    current_prices = %s::jsonb
                                WHERE guild_id = %s
                            """, (f'{{"ltc": {new_ltc_price}}}', 872042429472178208))
                            
                            conn.commit()
                            logger.info("✅ Updated database with new price and timestamp")
                
                conn.close()
                
            except Exception as e:
                logger.error(f"❌ Error during price refresh: {e}")
            finally:
                await client.close()
        
        await client.start(os.getenv('DISCORD_TOKEN'))
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(force_price_refresh())