#!/usr/bin/env python3
"""
Force restart of price refresh system with comprehensive monitoring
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

class PriceRefreshForcer:
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        self.running = True
        self.refresh_interval = 180  # 3 minutes
        self.session = None
        
        # Cryptocurrency mapping
        self.crypto_ids = {
            'btc': 'bitcoin',
            'eth': 'ethereum', 
            'ltc': 'litecoin',
            'xmr': 'monero',
            'sol': 'solana',
            'ada': 'cardano',
            'dot': 'polkadot'
        }
    
    async def create_session(self):
        """Create HTTP session"""
        if self.session and not self.session.closed:
            return
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
    
    async def start_price_monitoring(self):
        """Start continuous price monitoring"""
        logger.info("💰 FORCE STARTING PRICE REFRESH SYSTEM")
        
        # Create Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"🤖 Connected as {client.user}")
            
            # Start price refresh loop
            await self.price_refresh_loop(client)
        
        await client.start(os.getenv('DISCORD_TOKEN'))
    
    async def price_refresh_loop(self, client):
        """Continuous price refresh loop"""
        while self.running:
            try:
                logger.info("💰 Executing price refresh cycle...")
                
                # Get price refresh config
                conn = psycopg2.connect(self.database_url)
                cur = conn.cursor()
                
                cur.execute("""
                    SELECT guild_id, template, last_refresh, refresh_interval
                    FROM price_refresh_status
                    WHERE enabled = true
                """)
                
                guilds = cur.fetchall()
                logger.info(f"💰 Found {len(guilds)} enabled guilds")
                
                for guild_id, template, last_refresh, interval in guilds:
                    # Check if refresh is due
                    time_since = 0
                    if last_refresh:
                        time_since = (datetime.now(timezone.utc) - last_refresh).total_seconds()
                        logger.info(f"💰 Guild {guild_id}: {time_since:.1f}s since last refresh")
                    
                    if not last_refresh or time_since >= interval:
                        await self.refresh_guild_prices(client, guild_id, template)
                    else:
                        logger.info(f"💰 Guild {guild_id} not due for refresh ({time_since:.1f}s < {interval}s)")
                
                conn.close()
                
                logger.info("💰 Price refresh cycle completed")
                await asyncio.sleep(self.refresh_interval)
                
            except Exception as e:
                logger.error(f"❌ Price refresh loop error: {e}")
                await asyncio.sleep(60)
    
    async def refresh_guild_prices(self, client, guild_id, template):
        """Refresh prices for specific guild"""
        try:
            logger.info(f"💰 Refreshing prices for guild {guild_id}")
            
            # Extract crypto symbols from template
            symbols = []
            for symbol in self.crypto_ids.keys():
                if f"{{{symbol}_price}}" in template:
                    symbols.append(symbol)
            
            if not symbols:
                logger.warning(f"No crypto symbols found in template: {template}")
                return
            
            # Fetch prices
            prices = await self.fetch_crypto_prices(symbols)
            if not prices:
                logger.warning("No prices fetched")
                return
            
            # Update server name
            guild = client.get_guild(guild_id)
            if not guild:
                logger.warning(f"Guild {guild_id} not found")
                return
            
            # Replace price placeholders
            new_name = template
            old_name = guild.name
            for symbol, price in prices.items():
                placeholder = f"{{{symbol}_price}}"
                price_str = f"${price:.2f}"
                new_name = new_name.replace(placeholder, price_str)
            
            # Update server name
            if new_name != guild.name:
                await guild.edit(name=new_name)
                logger.info(f"✅ Updated server name: {old_name} → {new_name}")
                
                # Send notification
                await self.send_price_notification(client, guild_id, old_name, new_name, prices)
            
            # Update database
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            cur.execute("""
                UPDATE price_refresh_status
                SET last_refresh = NOW(),
                    current_prices = %s::jsonb
                WHERE guild_id = %s
            """, (str(prices).replace("'", '"'), guild_id))
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Price refresh completed for guild {guild_id}")
            
        except Exception as e:
            logger.error(f"❌ Error refreshing guild {guild_id}: {e}")
    
    async def fetch_crypto_prices(self, symbols):
        """Fetch cryptocurrency prices"""
        try:
            ids = [self.crypto_ids[symbol] for symbol in symbols if symbol in self.crypto_ids]
            if not ids:
                return {}
            
            await self.create_session()
            url = "https://api.coingecko.com/api/v3/simple/price"
            params = {
                'ids': ','.join(ids),
                'vs_currencies': 'usd'
            }
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    prices = {}
                    for symbol, coin_id in self.crypto_ids.items():
                        if coin_id in data and 'usd' in data[coin_id]:
                            prices[symbol] = data[coin_id]['usd']
                    
                    logger.info(f"💰 Fetched prices: {prices}")
                    return prices
                else:
                    logger.error(f"❌ CoinGecko API error: {response.status}")
                    
        except Exception as e:
            logger.error(f"❌ Price fetch error: {e}")
        
        return {}
    
    async def send_price_notification(self, client, guild_id, old_name, new_name, prices):
        """Send price update notification"""
        try:
            # Get lifecycle channel
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            cur.execute("""
                SELECT lifecycle_channel_id FROM guild_config 
                WHERE guild_id = %s
            """, (guild_id,))
            result = cur.fetchone()
            conn.close()
            
            if not result or not result[0]:
                return
                
            channel = client.get_channel(result[0])
            if not channel:
                return
            
            # Create embed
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
            
            price_text = "\n".join([f"**{symbol.upper()}:** ${price:.2f}" for symbol, price in prices.items()])
            embed.add_field(
                name="📊 Current Prices",
                value=price_text,
                inline=True
            )
            
            embed.add_field(
                name="⏰ Next Update",
                value=f"<t:{int(datetime.now().timestamp()) + self.refresh_interval}:R>",
                inline=True
            )
            
            embed.set_footer(text="💰 Price Refresh System • Auto-update every 3 minutes")
            
            await channel.send(embed=embed)
            logger.info(f"✅ Sent price notification to {channel.name}")
            
        except Exception as e:
            logger.error(f"❌ Failed to send price notification: {e}")

async def main():
    forcer = PriceRefreshForcer()
    await forcer.start_price_monitoring()

if __name__ == "__main__":
    asyncio.run(main())