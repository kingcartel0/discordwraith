#!/usr/bin/env python3
"""
Price Refresh Module - Cryptocurrency price updates for server names
"""

import asyncio
import aiohttp
import logging
import os
import psycopg2
from datetime import datetime, timezone, timedelta
from typing import Dict, Optional
import discord

logger = logging.getLogger(__name__)

class PriceRefreshModule:
    """Modular price refresh system with diagnostic capabilities"""
    
    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.running = False
        self.database_url = os.getenv('DATABASE_URL')
        self.refresh_interval = 180  # 3 minutes
        
        # Supported cryptocurrencies
        self.crypto_ids = {
            'btc': 'bitcoin',
            'eth': 'ethereum', 
            'ltc': 'litecoin',
            'sol': 'solana',
            'ada': 'cardano'
        }
        
    async def initialize(self):
        """Initialize the price refresh module"""
        try:
            await self.create_session()
            await self.setup_database()
            logger.info("✅ Price Refresh Module initialized")
            return True
        except Exception as e:
            logger.error(f"❌ Price Refresh initialization failed: {e}")
            return False
    
    async def create_session(self):
        """Create HTTP session"""
        if self.session and not self.session.closed:
            return
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
    
    async def setup_database(self):
        """Setup database tables"""
        conn = psycopg2.connect(self.database_url)
        cur = conn.cursor()
        
        cur.execute("""
            CREATE TABLE IF NOT EXISTS price_refresh_status (
                guild_id BIGINT PRIMARY KEY,
                enabled BOOLEAN DEFAULT true,
                template TEXT NOT NULL,
                last_refresh TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                refresh_interval INTEGER DEFAULT 180,
                current_prices JSONB DEFAULT '{}'::jsonb
            )
        """)
        
        conn.commit()
        conn.close()
    
    async def start(self):
        """Start price refresh system"""
        if self.running:
            logger.warning("Price refresh already running")
            return
        
        self.running = True
        logger.info("💰 Starting Price Refresh Module")
        
        # Start refresh loop
        refresh_task = asyncio.create_task(self.refresh_loop())
        
        logger.info("✅ Price refresh started")
        return refresh_task
    
    async def refresh_loop(self):
        """Price refresh loop"""
        logger.info("💰 Starting price refresh loop")
        
        # Do immediate initial refresh
        await asyncio.sleep(2)  # Brief wait for bot to stabilize
        
        while self.running:
            try:
                logger.info("💰 Executing price refresh cycle")
                await self.refresh_all_guilds()
                logger.info("💰 Price refresh cycle completed")
                await asyncio.sleep(self.refresh_interval)
            except Exception as e:
                logger.error(f"❌ Refresh loop error: {e}")
                await asyncio.sleep(30)  # Shorter retry interval
    
    async def refresh_all_guilds(self):
        """Refresh prices for all enabled guilds"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Get guilds with price refresh enabled
            cur.execute("""
                SELECT guild_id, template, last_refresh, refresh_interval
                FROM price_refresh_status
                WHERE enabled = true
            """)
            
            guilds = cur.fetchall()
            logger.info(f"💰 Found {len(guilds)} guilds with price refresh enabled")
            conn.close()
            
            for guild_id, template, last_refresh, interval in guilds:
                # Check if refresh is due
                time_since_refresh = 0
                if last_refresh:
                    time_since_refresh = (datetime.now(timezone.utc) - last_refresh).total_seconds()
                    logger.info(f"💰 Guild {guild_id}: {time_since_refresh:.1f}s since last refresh (interval: {interval}s)")
                    
                if not last_refresh or time_since_refresh >= interval:
                    logger.info(f"💰 Refreshing prices for guild {guild_id}")
                    await self.refresh_guild_prices(guild_id, template)
                else:
                    logger.info(f"💰 Guild {guild_id} not due for refresh yet")
                
        except Exception as e:
            logger.error(f"❌ Error refreshing guilds: {e}")
    
    async def refresh_guild_prices(self, guild_id: int, template: str):
        """Refresh prices for a specific guild"""
        try:
            # Extract crypto symbols from template
            crypto_symbols = self.extract_crypto_symbols(template)
            
            if not crypto_symbols:
                return
            
            # Fetch current prices
            prices = await self.fetch_crypto_prices(crypto_symbols)
            
            if not prices:
                logger.warning(f"No prices fetched for guild {guild_id}")
                return
            
            # Update server name
            await self.update_server_name(guild_id, template, prices)
            
            # Update database
            await self.update_price_status(guild_id, prices)
            
            logger.info(f"✅ Updated prices for guild {guild_id}")
            
        except Exception as e:
            logger.error(f"❌ Error refreshing guild {guild_id}: {e}")
    
    def extract_crypto_symbols(self, template: str) -> list:
        """Extract cryptocurrency symbols from template"""
        symbols = []
        for symbol in self.crypto_ids.keys():
            if f"{{{symbol}_price}}" in template:
                symbols.append(symbol)
        return symbols
    
    async def fetch_crypto_prices(self, symbols: list) -> Dict[str, float]:
        """Fetch cryptocurrency prices from CoinGecko"""
        try:
            if not symbols:
                return {}
            
            # Map symbols to CoinGecko IDs
            ids = [self.crypto_ids[symbol] for symbol in symbols if symbol in self.crypto_ids]
            
            if not ids:
                return {}
            
            await self.create_session()
            url = "https://api.coingecko.com/api/v3/simple/price"
            params = {
                'ids': ','.join(ids),
                'vs_currencies': 'usd'
            }
            
            await self.create_session()
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Convert back to symbol format
                    prices = {}
                    for symbol, coin_id in self.crypto_ids.items():
                        if coin_id in data and 'usd' in data[coin_id]:
                            prices[symbol] = data[coin_id]['usd']
                    
                    return prices
                    
        except Exception as e:
            logger.error(f"❌ Price fetch error: {e}")
        
        return {}
    
    async def update_server_name(self, guild_id: int, template: str, prices: Dict[str, float]):
        """Update Discord server name with current prices"""
        try:
            guild = self.bot.get_guild(guild_id)
            if not guild:
                logger.warning(f"Guild {guild_id} not found")
                return
            
            # Replace price placeholders in template
            new_name = template
            old_name = guild.name
            for symbol, price in prices.items():
                placeholder = f"{{{symbol}_price}}"
                # Format price with commas and no decimal for whole numbers
                if price >= 1000:
                    price_str = f"${price:,.0f}"
                else:
                    price_str = f"${price:.2f}"
                new_name = new_name.replace(placeholder, price_str)
            
            # Update server name if changed
            if new_name != guild.name:
                await guild.edit(name=new_name)
                logger.info(f"✅ Updated server name: {guild.name} → {new_name}")
                
                # Send price update notification to lifecycle channel
                await self.send_price_update_notification(guild_id, old_name, new_name, prices)
            else:
                # Send notification even if name didn't change (for testing)
                logger.info(f"📊 Server name unchanged: {guild.name} (prices: {prices})")
                await self.send_price_update_notification(guild_id, guild.name, new_name, prices)
            
        except discord.Forbidden:
            logger.warning(f"No permission to edit guild {guild_id} name")
        except Exception as e:
            logger.error(f"❌ Server name update error: {e}")
    
    async def send_price_update_notification(self, guild_id: int, old_name: str, new_name: str, prices: Dict[str, float]):
        """Send price update notification to lifecycle channel"""
        try:
            # Get lifecycle channel for the guild
            lifecycle_channel = await self.get_lifecycle_channel(guild_id)
            if not lifecycle_channel:
                logger.warning(f"❌ No lifecycle channel found for guild {guild_id}")
                return
            
            logger.info(f"📤 Sending price notification to channel {lifecycle_channel.name} ({lifecycle_channel.id})")
            
            # Create embed for price update
            embed = discord.Embed(
                title="💰 Server Name Price Update",
                description="Cryptocurrency prices have been updated in the server name",
                color=0x00d4ff,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🏷️ Name Change",
                value=f"**Previous:** `{old_name}`\n**Current:** `{new_name}`",
                inline=False
            )
            
            # Add price details
            price_details = []
            for symbol, price in prices.items():
                crypto_name = symbol.upper()
                price_details.append(f"**{crypto_name}:** ${price:.2f}")
            
            if price_details:
                embed.add_field(
                    name="📊 Current Prices",
                    value="\n".join(price_details),
                    inline=True
                )
            
            embed.set_footer(
                text="Price Refresh System • Auto-update every 3 minutes"
            )
            
            await lifecycle_channel.send(embed=embed)
            logger.info(f"✅ Sent price update notification to lifecycle channel {lifecycle_channel.name}")
            
        except discord.Forbidden:
            logger.error(f"❌ No permission to send to lifecycle channel {lifecycle_channel.id}")
        except discord.HTTPException as e:
            logger.error(f"❌ Discord HTTP error sending notification: {e}")
        except Exception as e:
            logger.error(f"❌ Failed to send price update notification: {e}")
    
    async def get_lifecycle_channel(self, guild_id: int):
        """Get lifecycle channel for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Get lifecycle channel ID from guild config
            cur.execute("""
                SELECT lifecycle_channel_id 
                FROM guild_config 
                WHERE guild_id = %s
            """, (guild_id,))
            
            result = cur.fetchone()
            conn.close()
            
            if result and result[0]:
                channel_id = result[0]
                logger.info(f"🔍 Found lifecycle channel ID {channel_id} for guild {guild_id}")
                channel = self.bot.get_channel(channel_id)
                if channel:
                    logger.info(f"✅ Got channel object: {channel.name} ({channel.id})")
                    return channel
                else:
                    logger.error(f"❌ Channel {channel_id} not accessible by bot")
            else:
                logger.error(f"❌ No lifecycle channel configured for guild {guild_id}")
            
        except Exception as e:
            logger.error(f"❌ Error getting lifecycle channel: {e}")
        
        return None
    
    async def update_price_status(self, guild_id: int, prices: Dict[str, float]):
        """Update price status in database"""
        try:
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
            
        except Exception as e:
            logger.error(f"❌ Database price update error: {e}")
    
    async def configure_guild(self, guild_id: int, template: str, enabled: bool = True, interval: int = 180):
        """Configure price refresh for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                INSERT INTO price_refresh_status (guild_id, template, enabled, refresh_interval)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (guild_id) DO UPDATE SET
                    template = EXCLUDED.template,
                    enabled = EXCLUDED.enabled,
                    refresh_interval = EXCLUDED.refresh_interval
            """, (guild_id, template, enabled, interval))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Configured price refresh for guild {guild_id}")
            
        except Exception as e:
            logger.error(f"❌ Guild configuration error: {e}")
    
    async def stop(self):
        """Stop price refresh system"""
        self.running = False
        if self.session and not self.session.closed:
            await self.session.close()
        logger.info("🛑 Price Refresh Module stopped")
    
    async def get_diagnostics(self) -> Dict:
        """Get diagnostic information"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT COUNT(*) as total_guilds,
                       COUNT(*) FILTER (WHERE enabled = true) as enabled_guilds,
                       MAX(last_refresh) as last_refresh
                FROM price_refresh_status
            """)
            
            result = cur.fetchone()
            
            cur.execute("""
                SELECT guild_id, template, last_refresh, enabled, current_prices
                FROM price_refresh_status
                ORDER BY last_refresh DESC
                LIMIT 5
            """)
            
            recent_guilds = cur.fetchall()
            conn.close()
            
            if result:
                total_guilds, enabled_guilds, last_refresh = result
                
                return {
                    'status': 'active' if self.running else 'inactive',
                    'total_guilds': total_guilds or 0,
                    'enabled_guilds': enabled_guilds or 0,
                    'last_refresh': last_refresh,
                    'recent_guilds': [
                        {
                            'guild_id': guild_id,
                            'template': template,
                            'last_refresh': last_refresh,
                            'enabled': enabled,
                            'current_prices': current_prices
                        }
                        for guild_id, template, last_refresh, enabled, current_prices in recent_guilds
                    ],
                    'running': self.running,
                    'refresh_interval': self.refresh_interval
                }
            else:
                return {'status': 'not_configured'}
                
        except Exception as e:
            return {'status': 'error', 'error': str(e)}

# Global instance
_price_refresh_instance = None

def get_price_refresh(bot):
    """Get or create price refresh instance"""
    global _price_refresh_instance
    if _price_refresh_instance is None:
        _price_refresh_instance = PriceRefreshModule(bot)
    return _price_refresh_instance