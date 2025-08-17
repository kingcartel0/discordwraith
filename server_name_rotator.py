#!/usr/bin/env python3
"""
Server Name Rotator - Fixed version that properly rotates server names
and maintains state without reverting back to previous names
"""

import asyncio
import discord
import os
import psycopg2
import aiohttp
import logging
import random
from datetime import datetime, timezone
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Sentry monitoring
from utils.sentry_config import init_sentry, capture_workflow_exception, add_breadcrumb
init_sentry("Server Name Rotator")

# Initialize DataDog monitoring
from utils.datadog_config import init_datadog, track_server_rotation, track_crypto_price_update
datadog_monitor = init_datadog("Server Name Rotator")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ServerNameRotator:
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        self.discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        self.running = True
        self.session = None
        
        # Crypto price mapping for CoinGecko API (supports both symbols and full names)
        self.crypto_ids = {
            'btc': 'bitcoin',
            'bitcoin': 'bitcoin',
            'eth': 'ethereum', 
            'ethereum': 'ethereum',
            'ltc': 'litecoin',
            'litecoin': 'litecoin',
            'xmr': 'monero',
            'monero': 'monero',
            'sol': 'solana',
            'solana': 'solana',
            'xrp': 'ripple',
            'ripple': 'ripple',
            'bnb': 'binancecoin',
            'binancecoin': 'binancecoin',
            'ada': 'cardano',
            'cardano': 'cardano',
            'dot': 'polkadot',
            'polkadot': 'polkadot'
        }
    
    async def create_session(self):
        """Create HTTP session for API calls"""
        if self.session and not self.session.closed:
            return
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
    
    async def fetch_crypto_prices(self, symbols):
        """Fetch current crypto prices from CoinGecko"""
        if not symbols:
            return {}
        
        await self.create_session()
        prices = {}
        
        try:
            # Build API request for multiple cryptocurrencies
            ids = []
            for symbol in symbols:
                if symbol.lower() in self.crypto_ids:
                    ids.append(self.crypto_ids[symbol.lower()])
            
            if not ids:
                return {}
            
            # Try CoinGecko first
            api_url = f"https://api.coingecko.com/api/v3/simple/price?ids={','.join(ids)}&vs_currencies=usd"
            
            if not self.session or self.session.closed:
                await self.create_session()
            async with self.session.get(api_url) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Map back to original symbols
                    for symbol in symbols:
                        crypto_id = self.crypto_ids.get(symbol.lower())
                        if crypto_id and crypto_id in data and data[crypto_id] and 'usd' in data[crypto_id]:
                            prices[symbol] = data[crypto_id]['usd']
                            logger.info(f"💰 {symbol.upper()}: ${prices[symbol]:.2f}")
                elif response.status == 429:
                    # Rate limited, return empty dict for now
                    logger.warning("CoinGecko rate limited, skipping this cycle")
                    return {}
                
        except Exception as e:
            logger.error(f"❌ Error fetching crypto prices: {e}")
        
        return prices
    
    def extract_crypto_symbols(self, name_template):
        """Extract crypto symbols from name template"""
        import re
        symbols = []
        
        # Find all {symbol_price} patterns
        matches = re.findall(r'\{(\w+)_price\}', name_template)
        for match in matches:
            if match.lower() in self.crypto_ids:
                symbols.append(match)
        
        # Also check for Unicode styled crypto symbols without placeholders
        unicode_to_symbol = {
            '𝗲𝘁𝗵': 'eth',
            '𝗯𝘁𝗰': 'btc',
            '𝗹𝘁𝗰': 'ltc', 
            '𝘅𝗺𝗿': 'xmr',
            '𝘀𝗼𝗹': 'sol',
            '𝘅𝗿𝗽': 'xrp',
            '𝗯𝗻𝗯': 'bnb',
            '𝗮𝗱𝗮': 'ada',
            '𝗱𝗼𝗴𝗲': 'doge'
        }
        
        for unicode_symbol, symbol in unicode_to_symbol.items():
            if unicode_symbol in name_template and symbol not in symbols:
                symbols.append(symbol)
                logger.info(f"🔍 Found Unicode symbol: {unicode_symbol} → {symbol}")
        
        logger.info(f"🔍 Template: {name_template}")
        logger.info(f"🔍 Found matches: {matches}")
        logger.info(f"🔍 Valid symbols: {symbols}")
        
        return symbols
    
    async def start_rotation(self):
        """Start Discord client and rotation loop"""
        if not self.discord_token:
            logger.error("❌ No Discord token found")
            return
        
        logger.info("🚀 Starting Server Name Rotator")
        
        # Create Discord client
        intents = discord.Intents.default()
        intents.guilds = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"✅ Server Name Rotator connected as {client.user}")
            # Start rotation loop
            await self.rotation_loop(client)
        
        try:
            await client.start(self.discord_token)
        except Exception as e:
            logger.error(f"❌ Discord connection failed: {e}")
    
    async def rotation_loop(self, client):
        """Main rotation loop that checks and rotates server names"""
        while self.running:
            try:
                logger.info("🔄 Checking for server name rotations...")
                
                # Get guilds with rotation enabled
                conn = psycopg2.connect(self.database_url)
                cur = conn.cursor()
                
                cur.execute("""
                    SELECT guild_id, rotation_interval_hours, current_name_index, last_rotation
                    FROM server_name_config
                    WHERE rotation_enabled = true
                """)
                
                guilds = cur.fetchall()
                logger.info(f"📊 Found {len(guilds)} guilds with rotation enabled")
                
                for guild_id, interval_hours, current_index, last_rotation in guilds:
                    # Check if rotation is due
                    time_since = 0
                    if last_rotation:
                        if last_rotation.tzinfo is None:
                            last_rotation = last_rotation.replace(tzinfo=timezone.utc)
                        time_since = (datetime.now(timezone.utc) - last_rotation).total_seconds()
                    
                    interval_seconds = interval_hours * 3600
                    
                    if not last_rotation or time_since >= interval_seconds:
                        logger.info(f"🎯 Rotating server name for guild {guild_id} (due: {time_since:.0f}s >= {interval_seconds}s)")
                        success = await self.rotate_guild_name(client, guild_id, current_index)
                        
                        if success:
                            logger.info(f"✅ Successfully rotated server name for guild {guild_id}")
                        else:
                            logger.error(f"❌ Failed to rotate server name for guild {guild_id}")
                    else:
                        logger.info(f"⏳ Guild {guild_id} not due for rotation yet ({time_since:.0f}s < {interval_seconds}s)")
                
                conn.close()
                
                # Wait 5 minutes before checking again
                await asyncio.sleep(300)
                
            except Exception as e:
                logger.error(f"❌ Error in rotation loop: {e}")
                capture_workflow_exception(e, "Server Name Rotator", {"operation": "rotation_loop"})
                await asyncio.sleep(300)
    
    async def rotate_guild_name(self, client, guild_id, current_index):
        """Rotate server name for a specific guild"""
        try:
            # Get Discord guild
            guild = client.get_guild(guild_id)
            if not guild:
                logger.error(f"❌ Guild {guild_id} not found")
                return False
            
            logger.info(f"🔄 Current server name: '{guild.name}'")
            
            # Get available server names for this guild
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT name_text, id
                FROM server_names
                WHERE guild_id = %s AND enabled = true
                ORDER BY id
            """, (guild_id,))
            
            names = cur.fetchall()
            
            if not names:
                logger.warning(f"❌ No server names found for guild {guild_id}")
                conn.close()
                return False
            
            logger.info(f"📋 Found {len(names)} available server names")
            
            # CRITICAL FIX: Ensure we always select a DIFFERENT name
            if len(names) > 1:
                # Get all indices except current one
                available_indices = [i for i in range(len(names)) if i != current_index]
                next_index = random.choice(available_indices)
                logger.info(f"🎲 Randomly selected DIFFERENT name (index {next_index}, avoiding current {current_index})")
            else:
                next_index = 0
                logger.info(f"⚠️ Only one name available, using index {next_index}")
            
            next_name_template = names[next_index][0]
            logger.info(f"📝 Selected template: '{next_name_template}'")
            
            # Extract crypto symbols and fetch prices
            crypto_symbols = self.extract_crypto_symbols(next_name_template)
            prices = {}
            
            if crypto_symbols:
                logger.info(f"💰 Fetching prices for: {crypto_symbols}")
                prices = await self.fetch_crypto_prices(crypto_symbols)
                logger.info(f"💰 Successfully fetched prices: {prices}")
            else:
                logger.info(f"💰 No crypto symbols found in template: {next_name_template}")
            
            # Apply prices to template
            new_name = next_name_template
            for symbol, price in prices.items():
                placeholder = f"{{{symbol}_price}}"
                if price >= 1000:
                    price_str = f"${price:,.0f}"
                else:
                    price_str = f"${price:.2f}"
                new_name = new_name.replace(placeholder, price_str)
                logger.info(f"💱 Applied price: {symbol} = {price_str}")
            
            # Update Discord server name
            old_name = guild.name
            logger.info(f"🔄 Changing server name from '{old_name}' to '{new_name}'")
            
            await guild.edit(name=new_name)
            
            # Track server name rotation in DataDog
            track_server_rotation(datadog_monitor, "name")
            for symbol, price in prices.items():
                track_crypto_price_update(datadog_monitor, symbol, price)
            
            # CRITICAL: Update database with new index IMMEDIATELY after successful Discord update
            cur.execute("""
                UPDATE server_name_config
                SET current_name_index = %s,
                    last_rotation = %s,
                    updated_at = %s
                WHERE guild_id = %s
            """, (next_index, datetime.now(timezone.utc), datetime.now(timezone.utc), guild_id))
            
            # CRITICAL: Set the new template as active and deactivate all others for Price Refresh coordination
            cur.execute("UPDATE server_names SET is_active = false WHERE guild_id = %s", (guild_id,))
            cur.execute("UPDATE server_names SET is_active = true WHERE guild_id = %s AND id = %s", (guild_id, names[next_index][1]))
            
            # Update usage tracking
            cur.execute("""
                UPDATE server_names
                SET usage_count = COALESCE(usage_count, 0) + 1,
                    last_used = %s
                WHERE guild_id = %s AND id = %s
            """, (datetime.now(timezone.utc), guild_id, names[next_index][1]))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Successfully changed server name to: '{new_name}'")
            logger.info(f"📊 Updated database: current_index={next_index}")
            
            # Send lifecycle notification
            await self.send_lifecycle_notification(client, guild_id, old_name, new_name)
            
            return True
            
        except discord.Forbidden:
            logger.error("❌ Bot lacks permission to change server name")
            return False
        except discord.HTTPException as e:
            logger.error(f"❌ Discord API error: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Error rotating server name: {e}")
            return False
    
    async def send_lifecycle_notification(self, client, guild_id, old_name, new_name):
        """Send lifecycle notification to the guild's lifecycle channel"""
        try:
            # Get lifecycle channel from database
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT lifecycle_channel_id
                FROM guild_config
                WHERE guild_id = %s
            """, (guild_id,))
            
            result = cur.fetchone()
            conn.close()
            
            if not result or not result[0]:
                logger.warning(f"⚠️ No lifecycle channel configured for guild {guild_id}")
                return
            
            lifecycle_channel_id = result[0]
            
            # Get Discord channel
            channel = client.get_channel(lifecycle_channel_id)
            if not channel:
                logger.error(f"❌ Lifecycle channel {lifecycle_channel_id} not found")
                return
            
            # Create embed notification
            embed = discord.Embed(
                title="🔄 Server Name Rotation",
                description=f"Automatically rotated server name",
                color=0x00ff00,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="Previous Name",
                value=f"`{old_name}`",
                inline=False
            )
            
            embed.add_field(
                name="New Name", 
                value=f"`{new_name}`",
                inline=False
            )
            
            embed.add_field(
                name="Rotation Info",
                value="🎲 Randomly selected • ⏰ Hourly rotation",
                inline=False
            )
            
            embed.set_footer(text="Server Name Rotator • Automated System")
            
            await channel.send(embed=embed)
            logger.info(f"📢 Sent lifecycle notification to channel {lifecycle_channel_id}")
            
        except Exception as e:
            logger.error(f"❌ Error sending lifecycle notification: {e}")

async def main():
    """Main entry point"""
    rotator = ServerNameRotator()
    
    try:
        await rotator.start_rotation()
    except KeyboardInterrupt:
        logger.info("🛑 Server name rotator stopped by user")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")

if __name__ == "__main__":
    asyncio.run(main())