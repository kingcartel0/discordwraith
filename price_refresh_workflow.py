#!/usr/bin/env python3
"""
Price Refresh Workflow - Standalone cryptocurrency price updates for Discord server names
"""

import asyncio
import discord
import os
import psycopg2
import aiohttp
import logging
from datetime import datetime, timezone
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Sentry monitoring
from utils.sentry_config import init_sentry, capture_workflow_exception, add_breadcrumb
init_sentry("Price Refresh Workflow")

# Initialize DataDog monitoring
from utils.datadog_config import init_datadog, track_crypto_price_update, monitor_api_call
datadog_monitor = init_datadog("Price Refresh Workflow")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PriceRefreshWorkflow:
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        self.discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        self.running = True
        self.refresh_interval = 180  # 3 minutes
        self.session = None
        
        # Cryptocurrency mapping for CoinGecko API (supports both symbols and full names)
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
    
    async def start_price_monitoring(self):
        """Start Discord client and price monitoring"""
        if not self.discord_token:
            logger.error("❌ DISCORD_TOKEN or DISCORD_BOT_TOKEN not found")
            return
        
        logger.info("💰 Starting Price Refresh Workflow")
        
        # Create Discord client
        intents = discord.Intents.default()
        intents.message_content = True
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            logger.info(f"🤖 Connected as {client.user}")
            logger.info("💰 Starting price refresh monitoring loop")
            
            # Start price refresh loop
            await self.price_refresh_loop(client)
        
        try:
            await client.start(self.discord_token)
        except discord.errors.LoginFailure:
            logger.error("❌ Invalid Discord token provided")
        except Exception as e:
            logger.error(f"❌ Discord connection failed: {e}")
    
    async def price_refresh_loop(self, client):
        """Continuous price refresh monitoring loop"""
        while self.running:
            try:
                logger.info("💰 Executing price refresh cycle...")
                
                # Get guilds with price refresh enabled
                conn = psycopg2.connect(self.database_url)
                cur = conn.cursor()
                
                cur.execute("""
                    SELECT guild_id, price_refresh_interval_minutes
                    FROM server_name_config
                    WHERE price_refresh_enabled = true
                """)
                
                guilds = cur.fetchall()
                logger.info(f"💰 Found {len(guilds)} guilds with price refresh enabled")
                
                for guild_id, interval_minutes in guilds:
                    # Check if refresh is due based on last_price_refresh timestamp
                    cur.execute("""
                        SELECT last_price_refresh FROM server_name_config WHERE guild_id = %s
                    """, (guild_id,))
                    
                    result = cur.fetchone()
                    last_refresh = result[0] if result else None
                    
                    time_since = 0
                    interval = interval_minutes * 60  # Convert to seconds
                    
                    if last_refresh:
                        # Ensure both datetimes are timezone-aware
                        if last_refresh.tzinfo is None:
                            last_refresh = last_refresh.replace(tzinfo=timezone.utc)
                        time_since = (datetime.now(timezone.utc) - last_refresh).total_seconds()
                        logger.info(f"💰 Guild {guild_id}: {time_since:.1f}s since last refresh")
                    
                    if not last_refresh or time_since >= interval:
                        await self.refresh_guild_prices(client, guild_id)
                    else:
                        logger.info(f"💰 Guild {guild_id} not due for refresh ({time_since:.1f}s < {interval}s)")
                
                conn.close()
                
                logger.info("💰 Price refresh cycle completed")
                await asyncio.sleep(self.refresh_interval)
                
            except Exception as e:
                logger.error(f"❌ Error in price refresh loop: {e}")
                capture_workflow_exception(e, "Price Refresh Workflow", {"operation": "price_refresh_loop"})
                await asyncio.sleep(60)  # Wait before retrying
    
    async def refresh_guild_prices(self, client, guild_id):
        """Refresh prices for the currently active template (manual or auto-rotated)"""
        try:
            logger.info(f"💰 Refreshing prices for guild {guild_id}")
            
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # FIRST: Check for active manual templates
            cur.execute("""
                SELECT template, id FROM manual_templates 
                WHERE guild_id = %s AND active = true AND expires_at > NOW()
                ORDER BY created_at DESC
                LIMIT 1
            """, (guild_id,))
            
            manual_result = cur.fetchone()
            
            if manual_result:
                template, manual_id = manual_result
                logger.info(f"💰 Using manual template: '{template}' (Manual ID: {manual_id})")
                template_id = None  # No server_names template ID for manual
                current_usage = 0
            else:
                # Clean up expired manual templates
                cur.execute("""
                    UPDATE manual_templates 
                    SET active = FALSE 
                    WHERE guild_id = %s AND expires_at <= NOW()
                """, (guild_id,))
                
                # FALLBACK: Get the currently active template from server_names table (set by Server Name Rotator)
                cur.execute("""
                    SELECT name_text, id, usage_count FROM server_names 
                    WHERE guild_id = %s AND is_active = true AND enabled = true
                    LIMIT 1
                """, (guild_id,))
                
                result = cur.fetchone()
                if not result:
                    logger.warning(f"No active server name template found for guild {guild_id} - Server Name Rotator needs to set one first")
                    conn.close()
                    return
                
                template, template_id, current_usage = result
                logger.info(f"💰 Using active template set by Server Name Rotator: '{template}' (ID: {template_id}, Usage: {current_usage})")
            
            conn.close()
            
            # Extract crypto symbols from template
            crypto_symbols = self.extract_crypto_symbols(template)
            
            if not crypto_symbols:
                logger.warning(f"No crypto symbols found in template: {template}")
                return
            
            # Fetch current prices
            prices = await self.fetch_crypto_prices(crypto_symbols)
            
            if not prices:
                logger.warning(f"No prices fetched for guild {guild_id}")
                return
            
            # Update server name
            await self.update_server_name(client, guild_id, template, prices)
            
            # Update database timestamp and usage tracking
            await self.update_refresh_timestamp(guild_id)
            await self.update_template_usage(guild_id, template)
            
            logger.info(f"✅ Updated prices for guild {guild_id}: {prices}")
            
        except Exception as e:
            logger.error(f"❌ Error refreshing guild {guild_id}: {e}")
    
    def extract_crypto_symbols(self, template):
        """Extract cryptocurrency symbols from template"""
        symbols = []
        logger.info(f"🔍 Template: {template}")
        
        # Check for placeholders like {eth_price}
        for symbol in self.crypto_ids.keys():
            if f"{{{symbol}_price}}" in template:
                if symbol not in symbols:
                    symbols.append(symbol)
                    logger.info(f"🔍 Found placeholder symbol: {symbol}")
        
        # Check for actual symbol patterns like "eth $" or "btc $" in template
        import re
        for symbol in self.crypto_ids.keys():
            # Look for pattern like "eth $123" or "btc $456", including Unicode variants
            # Create pattern that matches both regular and Unicode characters
            symbol_pattern = ""
            for char in symbol:
                # Create character class that includes Unicode variations
                if char == 'b':
                    symbol_pattern += r'[b𝗯𝘁𝗰𝔟𝖇𝕓𝑏ᵇ]?'
                elif char == 't':
                    symbol_pattern += r'[t𝘁𝗍𝘵𝔱𝖙𝔗𝖙𝕥ᵗ]?'
                elif char == 'c':
                    symbol_pattern += r'[c𝗰𝘤𝔠𝖈𝕔ᶜ]?'
                else:
                    symbol_pattern += f'[{char}{char.upper()}]?'
            
            pattern = rf'{symbol_pattern}\s*\$[\d,.]+'
            if re.search(pattern, template, re.IGNORECASE):
                symbols.append(symbol)
                logger.info(f"🔍 Found price pattern symbol: {symbol}")
        
        # Also check for full cryptocurrency names in template
        full_name_mapping = {
            'bitcoin': 'btc',
            'ethereum': 'eth', 
            'litecoin': 'ltc',
            'monero': 'xmr',
            'solana': 'sol',
            'cardano': 'ada',
            'polkadot': 'dot'
        }
        
        for full_name, symbol in full_name_mapping.items():
            if f"{{{full_name}_price}}" in template:
                if symbol in self.crypto_ids:  # Validate the mapped symbol exists
                    symbols.append(symbol)
                    logger.info(f"🔍 Found full name symbol: {full_name} -> {symbol}")
                else:
                    logger.warning(f"⚠️ Mapped symbol {symbol} not found in crypto_ids for {full_name}")
        
        # Additional pattern matching for common variations
        import re
        patterns = [
            (r'\{(\w+)_price\}', lambda m: m.group(1) if m.group(1) in self.crypto_ids else None),
            (r'\{(bitcoin|ethereum|litecoin|monero|solana|cardano|polkadot)\}', lambda m: full_name_mapping.get(m.group(1))),
            (r'\{\{(bitcoin|ethereum|litecoin|monero|solana|cardano|polkadot)\}\}', lambda m: full_name_mapping.get(m.group(1)))
        ]
        
        for pattern, extract_func in patterns:
            matches = re.finditer(pattern, template, re.IGNORECASE)
            for match in matches:
                symbol = extract_func(match)
                if symbol and symbol not in symbols:
                    symbols.append(symbol)
                    logger.info(f"🔍 Pattern matched: {match.group()} -> {symbol}")
        
        logger.info(f"🔍 Valid symbols: {symbols}")
        return symbols
    
    async def fetch_crypto_prices(self, symbols):
        """Fetch cryptocurrency prices from CoinGecko API with Binance fallback"""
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
            
            logger.info(f"🔍 Fetching prices for: {', '.join(ids)}")
            
            if not self.session:
                await self.create_session()
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Convert back to symbol format
                    prices = {}
                    for symbol, coin_id in self.crypto_ids.items():
                        if coin_id in data and 'usd' in data[coin_id]:
                            prices[symbol] = data[coin_id]['usd']
                    
                    logger.info(f"✅ Fetched prices: {prices}")
                    return prices
                else:
                    logger.error(f"❌ CoinGecko API failed with status {response.status}, trying Binance fallback")
                    return await self.fetch_crypto_prices_binance(symbols)
                    
        except Exception as e:
            logger.error(f"❌ CoinGecko error: {e}, trying Binance fallback")
            return await self.fetch_crypto_prices_binance(symbols)
        
        return {}
    
    async def fetch_crypto_prices_binance(self, symbols):
        """Fetch cryptocurrency prices from Binance API as fallback"""
        try:
            if not symbols:
                return {}
            
            # Binance symbol mapping
            binance_symbols = {
                'btc': 'BTCUSDT',
                'eth': 'ETHUSDT',
                'ltc': 'LTCUSDT',
                'xmr': 'XMRUSDT',
                'sol': 'SOLUSDT',
                'ada': 'ADAUSDT',
                'dot': 'DOTUSDT'
            }
            
            prices = {}
            await self.create_session()
            
            for symbol in symbols:
                binance_symbol = binance_symbols.get(symbol.lower())
                if not binance_symbol:
                    continue
                
                url = f"https://api.binance.com/api/v3/ticker/24hr?symbol={binance_symbol}"
                
                try:
                    if not self.session:
                        await self.create_session()
                    async with self.session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                        if response.status == 200:
                            data = await response.json()
                            price = float(data['lastPrice'])
                            prices[symbol] = price
                            logger.info(f"✅ Binance price for {symbol}: ${price}")
                        else:
                            logger.warning(f"Binance API failed for {symbol}: {response.status}")
                except Exception as e:
                    logger.warning(f"Binance request failed for {symbol}: {e}")
            
            if prices:
                logger.info(f"✅ Binance fallback successful: {prices}")
            else:
                logger.error(f"❌ Binance fallback failed for all symbols")
            
            return prices
            
        except Exception as e:
            logger.error(f"❌ Binance fallback error: {e}")
            return {}
    
    async def update_server_name(self, client, guild_id, template, prices):
        """Update Discord server name with current prices"""
        try:
            guild = client.get_guild(guild_id)
            if not guild:
                logger.warning(f"Guild {guild_id} not found or bot not in guild")
                return
            
            # Replace price placeholders in template
            new_name = template
            old_name = guild.name
            
            import re
            
            for symbol, price in prices.items():
                # Format price nicely
                formatted_price = f"${price:,.0f}" if price >= 1 else f"${price:.2f}"
                
                # Replace placeholder patterns
                new_name = new_name.replace(f"{{{symbol}_price}}", formatted_price)
                
                # Map symbol back to full name for full name placeholders
                symbol_to_full_name = {
                    'btc': 'bitcoin',
                    'eth': 'ethereum', 
                    'ltc': 'litecoin',
                    'xmr': 'monero',
                    'sol': 'solana',
                    'ada': 'cardano',
                    'dot': 'polkadot'
                }
                
                # Check multiple placeholder formats
                placeholders = [
                    f"{{{symbol}_price}}",
                    f"{{{symbol}}}",
                    f"{{{{{symbol}}}}}",
                    f"{{{symbol_to_full_name.get(symbol, symbol)}_price}}",
                    f"{{{symbol_to_full_name.get(symbol, symbol)}}}",
                    f"{{{{{symbol_to_full_name.get(symbol, symbol)}}}}}"
                ]
                
                # Replace all matching placeholders
                for placeholder in placeholders:
                    if placeholder in new_name:
                        new_name = new_name.replace(placeholder, formatted_price)
                        logger.info(f"💰 Replaced {placeholder} with {formatted_price}")
                
                # CRITICAL: Handle actual price patterns including Unicode styled symbols
                # Map regular symbols to Unicode styled versions
                unicode_symbols = {
                    'eth': '𝗲𝘁𝗵',
                    'btc': '𝗯𝘁𝗰', 
                    'ltc': '𝗹𝘁𝗰',
                    'xmr': '𝘅𝗺𝗿',
                    'sol': '𝘀𝗼𝗹',
                    'ada': '𝗮𝗱𝗮',
                    'doge': '𝗱𝗼𝗴𝗲'
                }
                
                # Replace patterns like "symbol $oldprice" or "𝘀𝘆𝗺𝗯𝗼𝗹 $oldprice" with updated prices
                patterns = [
                    rf'\b{re.escape(symbol)}\s*\$[\d,]+',  # "eth $4,671"
                    rf'\b{re.escape(symbol.upper())}\s*\$[\d,]+',  # "ETH $4,671"
                ]
                
                # Add Unicode symbol patterns
                if symbol in unicode_symbols:
                    unicode_symbol = unicode_symbols[symbol]
                    patterns.append(rf'{re.escape(unicode_symbol)}\s*\$[\d,]+')  # "𝗲𝘁𝗵 $4,671"
                
                for pattern in patterns:
                    if re.search(pattern, new_name, re.IGNORECASE):
                        old_match = re.search(pattern, new_name, re.IGNORECASE)
                        if old_match:
                            old_price_text = old_match.group()
                            # Preserve Unicode styling if it was in the original
                            if symbol in unicode_symbols and unicode_symbols[symbol] in old_price_text:
                                new_price_text = f"{unicode_symbols[symbol]} {formatted_price}"
                            else:
                                new_price_text = f"{symbol} {formatted_price}"
                            new_name = re.sub(pattern, new_price_text, new_name, flags=re.IGNORECASE)
                            logger.info(f"💰 Updated price pattern: '{old_price_text}' → '{new_price_text}'")
            
            # If no price changes were made, keep the name as is
            if new_name == template:
                logger.info(f"📊 Server name unchanged: '{old_name}' (no price patterns found)")
                return
            
            # Update server name if it changed
            if new_name != old_name:
                await guild.edit(name=new_name)
                logger.info(f"✅ Updated server name: '{old_name}' → '{new_name}'")
                
                # Track server name update in DataDog
                datadog_monitor.increment('server.name.updated', tags=[f'guild_id:{guild_id}'])
                
                # Send price update notification
                await self.send_price_notification(client, guild_id, old_name, new_name, prices)
            else:
                logger.info(f"📊 Server name unchanged: '{guild.name}' (prices: {prices})")
                # Still send notification for monitoring
                await self.send_price_notification(client, guild_id, old_name, new_name, prices)
                
            # Track crypto price updates in DataDog
            for symbol, price in prices.items():
                track_crypto_price_update(datadog_monitor, symbol, price)
            
        except discord.Forbidden:
            logger.warning(f"❌ No permission to edit guild {guild_id} name")
        except Exception as e:
            logger.error(f"❌ Server name update error: {e}")
    
    async def send_price_notification(self, client, guild_id, old_name, new_name, prices):
        """Send price update notification to lifecycle channel"""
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
            
            logger.info(f"📤 Sending price notification to {channel.name} ({channel.id})")
            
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
            
            embed.add_field(
                name="⏰ Updated",
                value=f"<t:{int(datetime.now().timestamp())}:R>",
                inline=True
            )
            
            embed.set_footer(
                text="💰 Price Refresh System • Auto-update every 3 minutes"
            )
            
            await channel.send(embed=embed)
            logger.info(f"✅ Sent price notification to {channel.name}")
            
        except discord.Forbidden:
            logger.error(f"❌ No permission to send to lifecycle channel")
        except discord.HTTPException as e:
            logger.error(f"❌ Discord HTTP error: {e}")
        except Exception as e:
            logger.error(f"❌ Failed to send price notification: {e}")
    
    async def update_refresh_timestamp(self, guild_id):
        """Update the refresh timestamp for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                UPDATE guild_config 
                SET updated_at = %s 
                WHERE guild_id = %s
            """, (datetime.now(timezone.utc), guild_id))
            
            conn.commit()
            conn.close()
            logger.info(f"✅ Updated database for guild {guild_id}")
            
        except Exception as e:
            logger.error(f"❌ Database update error for guild {guild_id}: {e}")
    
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
    
    async def update_price_status(self, guild_id, prices):
        """Update price status in database"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            # Convert prices dict to JSON string
            prices_json = json.dumps(prices)
            
            cur.execute("""
                UPDATE price_refresh_status
                SET last_refresh = NOW(),
                    current_prices = %s::jsonb
                WHERE guild_id = %s
            """, (prices_json, guild_id))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Updated database for guild {guild_id}")
            
        except Exception as e:
            logger.error(f"❌ Database update error: {e}")
    
    async def update_template_usage(self, guild_id, template):
        """Update template usage count and implement rotation logic"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            current_time = datetime.now(timezone.utc)
            
            # Update usage count and last_used for current template
            cur.execute("""
                UPDATE server_names 
                SET usage_count = usage_count + 1, last_used = %s
                WHERE guild_id = %s AND name_text = %s
            """, (current_time, guild_id, template))
            
            # Check if we should rotate to a different template (every 10 uses)
            cur.execute("""
                SELECT usage_count FROM server_names 
                WHERE guild_id = %s AND name_text = %s
            """, (guild_id, template))
            
            result = cur.fetchone()
            if result and result[0] % 10 == 0:  # Rotate every 10 price updates
                logger.info(f"🔄 Template usage reached {result[0]}, rotating to next template")
                
                # Deactivate current template
                cur.execute("""
                    UPDATE server_names SET is_active = false 
                    WHERE guild_id = %s AND name_text = %s
                """, (guild_id, template))
                
                # Find the least recently used template and activate it
                cur.execute("""
                    SELECT name_text, id FROM server_names 
                    WHERE guild_id = %s AND enabled = true AND name_text != %s
                    ORDER BY last_used ASC, usage_count ASC
                    LIMIT 1
                """, (guild_id, template))
                
                next_result = cur.fetchone()
                if next_result:
                    next_template, next_id = next_result
                    cur.execute("""
                        UPDATE server_names SET is_active = true 
                        WHERE id = %s
                    """, (next_id,))
                    logger.info(f"🔄 Rotated to next template: '{next_template}'")
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"❌ Error updating template usage: {e}")

    async def cleanup(self):
        """Cleanup resources"""
        self.running = False
        if self.session and not self.session.closed:
            await self.session.close()
        logger.info("🛑 Price refresh workflow stopped")

async def main():
    """Main entry point"""
    workflow = PriceRefreshWorkflow()
    
    try:
        await workflow.start_price_monitoring()
    except KeyboardInterrupt:
        logger.info("👋 Shutdown requested")
    except Exception as e:
        logger.error(f"❌ Workflow error: {e}")
    finally:
        await workflow.cleanup()

if __name__ == "__main__":
    asyncio.run(main())