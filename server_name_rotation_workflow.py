#!/usr/bin/env python3
"""
Server Name Rotation Workflow - Rotate server names every hour with current crypto prices
"""

import asyncio
import discord
from discord.ext import commands
import os
import psycopg2
import aiohttp
import logging
import json
import random
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ServerNameRotationWorkflow:
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        self.discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        self.running = True
        self.rotation_interval = 3600  # 1 hour in seconds
        self.session = None
        
        # Cryptocurrency mapping for CoinGecko API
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
        """Create HTTP session for API calls"""
        if self.session and not self.session.closed:
            return
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
    
    async def start_rotation_monitoring(self):
        """Start Discord client and server name rotation monitoring"""
        if not self.discord_token:
            logger.error("❌ DISCORD_TOKEN or DISCORD_BOT_TOKEN not found")
            return
        
        logger.info("🔄 Starting Server Name Rotation Workflow")
        
        # Create Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"🤖 Connected as {client.user}")
            logger.info("🔄 Starting server name rotation monitoring loop")
            
            # Start rotation loop
            await self.rotation_loop(client)
        
        try:
            await client.start(self.discord_token)
        except discord.errors.LoginFailure:
            logger.error("❌ Invalid Discord token provided")
        except Exception as e:
            logger.error(f"❌ Discord connection failed: {e}")
    
    async def rotation_loop(self, client):
        """Continuous server name rotation monitoring loop"""
        while self.running:
            try:
                logger.info("🔄 Executing server name rotation cycle...")
                
                # Get guilds with rotation enabled
                conn = psycopg2.connect(self.database_url)
                cur = conn.cursor()
                
                cur.execute("""
                    SELECT guild_id, rotation_interval_hours, current_name_index, last_rotation
                    FROM server_name_config
                    WHERE rotation_enabled = true
                """)
                
                guilds = cur.fetchall()
                logger.info(f"🔄 Found {len(guilds)} guilds with rotation enabled")
                
                for guild_id, interval_hours, current_index, last_rotation in guilds:
                    # Check if rotation is due
                    time_since = 0
                    if last_rotation:
                        # Ensure both datetimes are timezone-aware
                        if last_rotation.tzinfo is None:
                            last_rotation = last_rotation.replace(tzinfo=timezone.utc)
                        time_since = (datetime.now(timezone.utc) - last_rotation).total_seconds()
                        logger.info(f"🔄 Guild {guild_id}: {time_since:.1f}s since last rotation")
                    
                    interval_seconds = interval_hours * 3600
                    if not last_rotation or time_since >= interval_seconds:
                        logger.info(f"🔄 Rotating server name for guild {guild_id}")
                        await self.rotate_guild_name(client, guild_id, current_index)
                    else:
                        logger.info(f"🔄 Guild {guild_id} not due for rotation yet ({time_since:.1f}s < {interval_seconds}s)")
                
                conn.close()
                
                logger.info("🔄 Server name rotation cycle completed")
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                logger.error(f"❌ Error in rotation loop: {e}")
                await asyncio.sleep(300)  # Wait before retrying
    
    async def rotate_guild_name(self, client, guild_id, current_index):
        """Rotate server name for a specific guild"""
        try:
            logger.info(f"🔄 Rotating server name for guild {guild_id}")
            
            # Get available server names for this guild
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT name_text, name_order
                FROM server_names
                WHERE guild_id = %s AND is_active = true
                ORDER BY name_order
            """, (guild_id,))
            
            names = cur.fetchall()
            
            if not names:
                logger.warning(f"No server names found for guild {guild_id}")
                conn.close()
                return
            
            # Select random index (strictly avoiding current one when possible)
            if len(names) > 1:
                # Always exclude current index to ensure different name
                available_indices = [i for i in range(len(names)) if i != current_index]
                next_index = random.choice(available_indices)
                logger.info(f"🎲 Randomly selected different name template (index {next_index} from {len(available_indices)} options)")
            else:
                # Only one name available, must use it
                next_index = 0
                logger.info(f"🎲 Only one name available, using index {next_index}")
            
            next_name_template = names[next_index][0]
            logger.info(f"📝 Selected template: {next_name_template}")
            
            # Extract crypto symbols and fetch prices
            crypto_symbols = self.extract_crypto_symbols(next_name_template)
            prices = {}
            
            if crypto_symbols:
                prices = await self.fetch_crypto_prices(crypto_symbols)
                logger.info(f"💰 Fetched prices: {prices}")
            
            # Apply prices to template
            new_name = next_name_template
            for symbol, price in prices.items():
                placeholder = f"{{{symbol}_price}}"
                # Format price with commas and no decimal for whole numbers
                if price >= 1000:
                    price_str = f"${price:,.0f}"
                else:
                    price_str = f"${price:.2f}"
                new_name = new_name.replace(placeholder, price_str)
            
            # Update Discord server name
            guild = client.get_guild(guild_id)
            if not guild:
                logger.warning(f"Guild {guild_id} not found")
                conn.close()
                return
            
            old_name = guild.name
            
            try:
                await guild.edit(name=new_name)
                logger.info(f"✅ Rotated server name: '{old_name}' → '{new_name}'")
                
                # Update database with new index and timestamp
                cur.execute("""
                    UPDATE server_name_config
                    SET current_name_index = %s,
                        last_rotation = NOW(),
                        updated_at = NOW()
                    WHERE guild_id = %s
                """, (next_index, guild_id))
                
                # Update price refresh template
                cur.execute("""
                    UPDATE price_refresh_status
                    SET template = %s,
                        current_prices = %s::jsonb,
                        last_refresh = NOW()
                    WHERE guild_id = %s
                """, (next_name_template, json.dumps(prices), guild_id))
                
                conn.commit()
                
                # Send rotation notification
                await self.send_rotation_notification(client, guild_id, old_name, new_name, next_index + 1, len(names))
                
                logger.info(f"✅ Server name rotation completed for guild {guild_id}")
                
            except discord.Forbidden:
                logger.warning(f"❌ No permission to edit guild {guild_id} name")
            except Exception as e:
                logger.error(f"❌ Server name update error: {e}")
            
            conn.close()
            
        except Exception as e:
            logger.error(f"❌ Error rotating guild {guild_id}: {e}")
    
    def extract_crypto_symbols(self, template):
        """Extract cryptocurrency symbols from template"""
        symbols = []
        for symbol in self.crypto_ids.keys():
            if f"{{{symbol}_price}}" in template:
                symbols.append(symbol)
        return symbols
    
    async def fetch_crypto_prices(self, symbols):
        """Fetch cryptocurrency prices from CoinGecko API"""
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
            
            logger.info(f"💰 Fetching prices for: {', '.join(ids)}")
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Convert back to symbol format
                    prices = {}
                    for symbol, coin_id in self.crypto_ids.items():
                        if coin_id in data and 'usd' in data[coin_id]:
                            prices[symbol] = data[coin_id]['usd']
                    
                    return prices
                else:
                    logger.error(f"❌ API request failed with status {response.status}")
                    
        except Exception as e:
            logger.error(f"❌ Price fetch error: {e}")
        
        return {}
    
    async def send_rotation_notification(self, client, guild_id, old_name, new_name, current_position, total_names):
        """Send rotation notification to lifecycle channel"""
        try:
            # Get lifecycle channel for the guild
            lifecycle_channel_id = await self.get_lifecycle_channel_id(guild_id)
            if not lifecycle_channel_id:
                logger.warning(f"❌ No lifecycle channel configured for guild {guild_id}")
                return
            
            channel = client.get_channel(lifecycle_channel_id)
            if not channel:
                logger.warning(f"❌ Lifecycle channel {lifecycle_channel_id} not accessible")
                return
            
            logger.info(f"📤 Sending rotation notification to {channel.name} ({channel.id})")
            
            # Create embed for rotation notification
            embed = discord.Embed(
                title="🎲 Server Name Rotation",
                description="Server name has been randomly rotated to a new entry",
                color=0xff6b00,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🏷️ Name Change",
                value=f"**Previous:** `{old_name}`\n**Current:** `{new_name}`",
                inline=False
            )
            
            embed.add_field(
                name="🎲 Random Selection",
                value=f"**Selected:** {current_position}/{total_names} available names\n**Next rotation:** <t:{int(datetime.now().timestamp() + 3600)}:R>",
                inline=True
            )
            
            embed.add_field(
                name="⏰ Updated",
                value=f"<t:{int(datetime.now().timestamp())}:R>",
                inline=True
            )
            
            embed.set_footer(
                text="🎲 Random Server Name Rotation • Auto-rotate every hour"
            )
            
            await channel.send(embed=embed)
            logger.info(f"✅ Sent rotation notification to {channel.name}")
            
        except discord.Forbidden:
            logger.error(f"❌ No permission to send to lifecycle channel")
        except discord.HTTPException as e:
            logger.error(f"❌ Discord HTTP error: {e}")
        except Exception as e:
            logger.error(f"❌ Failed to send rotation notification: {e}")
    
    async def get_lifecycle_channel_id(self, guild_id):
        """Get lifecycle channel ID for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT lifecycle_channel_id 
                FROM guild_config 
                WHERE guild_id = %s
            """, (guild_id,))
            
            result = cur.fetchone()
            conn.close()
            
            if result and result[0]:
                return result[0]
            
        except Exception as e:
            logger.error(f"❌ Error getting lifecycle channel: {e}")
        
        return None
    
    async def cleanup(self):
        """Cleanup resources"""
        self.running = False
        if self.session and not self.session.closed:
            await self.session.close()
        logger.info("🛑 Server name rotation workflow stopped")

async def main():
    """Main entry point"""
    workflow = ServerNameRotationWorkflow()
    
    try:
        await workflow.start_rotation_monitoring()
    except KeyboardInterrupt:
        logger.info("👋 Shutdown requested")
    except Exception as e:
        logger.error(f"❌ Workflow error: {e}")
    finally:
        await workflow.cleanup()

if __name__ == "__main__":
    asyncio.run(main())