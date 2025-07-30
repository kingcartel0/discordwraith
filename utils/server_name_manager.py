# Applying the provided changes to the original code to improve server name rotation and task management.
"""
Dynamic Server Name Management System
Allows bot managers to set rotating server names that change every 3 hours
"""

import sqlite3
import discord
from discord.ext import commands
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import json
import random
import aiohttp
import re
import time
import os

logger = logging.getLogger(__name__)

class ServerNameManager:
    def __init__(self, bot, db_path: str = "server_names.db", guild_config_db=None):
        self.bot = bot
        self.db_path = db_path
        self.guild_config_db = guild_config_db
        self.rotation_task = None
        self.rotation_active = False
        self.crypto_session = None
        self.price_cache = {}
        self.cache_expiry = {}
        self.cache_clear_task = None
        self.price_refresh_task = None
        self.price_refresh_active = False
        # Use PostgreSQL through guild_config_db instead of SQLite
        # self.init_database()  # Skip SQLite initialization

        # Initialize random seed for better randomness
        random.seed(time.time())

        # Supported cryptocurrency price tokens
        self.crypto_tokens = {
            'bitcoin': 'bitcoin',
            'btc': 'bitcoin',
            'ethereum': 'ethereum',
            'eth': 'ethereum',
            'monero': 'monero',
            'xmr': 'monero',
            'ton': 'the-open-network',
            'toncoin': 'the-open-network',
            'usdt': 'tether',
            'tether': 'tether',
            'bnb': 'binancecoin',
            'binance': 'binancecoin',
            'cardano': 'cardano',
            'ada': 'cardano',
            'solana': 'solana',
            'sol': 'solana',
            'dogecoin': 'dogecoin',
            'doge': 'dogecoin',
            'shiba': 'shiba-inu',
            'shib': 'shiba-inu',
            'polygon': 'matic-network',
            'matic': 'matic-network',
            'avalanche': 'avalanche-2',
            'avax': 'avalanche-2',
            'chainlink': 'chainlink',
            'link': 'chainlink',
            'litecoin': 'litecoin',
            'ltc': 'litecoin',
            'polkadot': 'polkadot',
            'dot': 'polkadot',
            'uniswap': 'uniswap',
            'uni': 'uniswap',
            'cosmos': 'cosmos',
            'atom': 'cosmos',
            'algorand': 'algorand',
            'algo': 'algorand',
            'filecoin': 'filecoin',
            'fil': 'filecoin',
            'tron': 'tron',
            'trx': 'tron',
            'stellar': 'stellar',
            'xlm': 'stellar',
            'vechain': 'vechain',
            'vet': 'vechain',
            'theta': 'theta-token',
            'icp': 'internet-computer',
            'internet-computer': 'internet-computer',
            'elrond': 'elrond-erd-2',
            'egld': 'elrond-erd-2',
            'hedera': 'hedera-hashgraph',
            'hbar': 'hedera-hashgraph',
            'near': 'near',
            'flow': 'flow',
            'sandbox': 'the-sandbox',
            'sand': 'the-sandbox',
            'mana': 'decentraland',
            'decentraland': 'decentraland',
            'axie': 'axie-infinity',
            'axs': 'axie-infinity'
        }

    def init_database(self):
        """Initialize server name management database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Guild server name configurations
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS guild_name_config (
                    guild_id INTEGER PRIMARY KEY,
                    rotation_enabled BOOLEAN DEFAULT FALSE,
                    rotation_interval_hours INTEGER DEFAULT 3,
                    current_name_index INTEGER DEFAULT 0,
                    last_rotation TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    rotation_mode TEXT DEFAULT 'sequential',  -- sequential, random, scheduled
                    backup_original_name TEXT,
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Server name lists
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS server_names (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER,
                    name_text TEXT NOT NULL,
                    name_order INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT TRUE,
                    usage_count INTEGER DEFAULT 0,
                    last_used TIMESTAMP,
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (guild_id) REFERENCES guild_name_config(guild_id)
                )
            ''')

            # Name rotation history
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS name_rotation_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER,
                    old_name TEXT,
                    new_name TEXT,
                    rotation_type TEXT,  -- automatic, manual, scheduled
                    rotation_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    success BOOLEAN DEFAULT TRUE,
                    error_message TEXT,
                    triggered_by INTEGER,
                    FOREIGN KEY (guild_id) REFERENCES guild_name_config(guild_id)
                )
            ''')

            # Scheduled name changes
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS scheduled_names (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER,
                    name_text TEXT NOT NULL,
                    scheduled_time TIMESTAMP NOT NULL,
                    is_executed BOOLEAN DEFAULT FALSE,
                    created_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (guild_id) REFERENCES guild_name_config(guild_id)
                )
            ''')

            conn.commit()
            conn.close()
            logger.info("Server name management database initialized successfully")

        except Exception as e:
            logger.error(f"Error initializing server name database: {e}")
            raise

    async def get_crypto_session(self):
        """Get or create aiohttp session for crypto price fetching"""
        if self.crypto_session is None or self.crypto_session.closed:
            self.crypto_session = aiohttp.ClientSession()
        return self.crypto_session

    async def close_crypto_session(self):
        """Close the aiohttp session"""
        if self.crypto_session and not self.crypto_session.closed:
            await self.crypto_session.close()

    async def fetch_crypto_price_from_coingecko(self, crypto_name: str, format_type: str = "price") -> str | None:
        """
        Fetch cryptocurrency price from CoinGecko API

        Args:
            crypto_name: Name of the cryptocurrency (e.g., 'bitcoin', 'ethereum')
            format_type: How to format the price ('price', 'short', 'full')

        Returns:
            Formatted price string or original name if fetch fails
        """
        try:
            # Ensure crypto_name is a string
            if not isinstance(crypto_name, str):
                crypto_name = str(crypto_name)

            crypto_id = self.crypto_tokens.get(crypto_name.lower())
            if not crypto_id:
                return f"${crypto_name}"

            # Check cache first (cache for 6 minutes to reduce API calls)
            cache_key = f"{crypto_id}_{format_type}"
            now = datetime.now()

            if cache_key in self.price_cache and cache_key in self.cache_expiry:
                if now < self.cache_expiry[cache_key]:
                    return self.price_cache[cache_key]

            # Fetch from API with authentication if available
            session = await self.get_crypto_session()
            url = f"https://api.coingecko.com/api/v3/simple/price?ids={crypto_id}&vs_currencies=usd&include_24hr_change=true"

            # Prepare headers with API key if available
            headers = {}
            api_key = os.getenv('COINGECKO_API_KEY')
            if api_key:
                headers['X-CG-Demo-API-Key'] = api_key
                logger.info(f"Using CoinGecko API key for {crypto_name}")
            else:
                logger.debug(f"No CoinGecko API key found, using unauthenticated request for {crypto_name}")

            # Add delay between requests (shorter with API key)
            delay = 0.1 if api_key else 0.2
            await asyncio.sleep(delay)

            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status == 200:
                    data = await response.json()

                    if crypto_id in data:
                        crypto_data = data[crypto_id]

                        # Handle different API response structures
                        if isinstance(crypto_data, dict):
                            # Standard response format
                            price = float(crypto_data.get('usd', 0))
                            change_24h = float(crypto_data.get('usd_24h_change', 0))
                        elif isinstance(crypto_data, (int, float)):
                            # Simplified response format (just price)
                            price = float(crypto_data)
                            change_24h = 0.0
                        else:
                            logger.warning(f"Unexpected data format for {crypto_name}: {type(crypto_data)}")
                            return None

                        # Format price based on format_type
                        if format_type == "short":
                            if price >= 1000:
                                formatted_price = f"${price:,.0f}"
                            elif price >= 1:
                                formatted_price = f"${price:,.2f}"
                            else:
                                formatted_price = f"${price:.6f}"
                        elif format_type == "full":
                            change_symbol = "↗" if change_24h >= 0 else "↘"
                            if price >= 1000:
                                formatted_price = f"${price:,.0f} {change_symbol}{change_24h:.1f}%"
                            elif price >= 1:
                                formatted_price = f"${price:,.2f} {change_symbol}{change_24h:.1f}%"
                            else:
                                formatted_price = f"${price:.6f} {change_symbol}{change_24h:.1f}%"
                        else:  # default "price"
                            if price >= 1000:
                                formatted_price = f"${price:,.0f}"
                            elif price >= 1:
                                formatted_price = f"${price:,.2f}"
                            else:
                                formatted_price = f"${price:.6f}"

                        # Cache the result for 6 minutes to reduce API calls
                        self.price_cache[cache_key] = formatted_price
                        self.cache_expiry[cache_key] = now + timedelta(minutes=6)

                        return formatted_price
                elif response.status == 429:
                    logger.warning(f"Rate limited for {crypto_name}. Using cached value if available.")
                    # Try to return old cached value if available
                    if cache_key in self.price_cache:
                        logger.info(f"Using stale cached value for {crypto_name}")
                        # Extend cache expiry when using stale data due to rate limiting
                        self.cache_expiry[cache_key] = now + timedelta(minutes=10)
                        return self.price_cache[cache_key]

        except Exception as e:
            logger.warning(f"Failed to fetch crypto price for {crypto_name}: {e}")

        # Return None if API fails so we can try other providers
        logger.warning(f"CoinGecko API failed for {crypto_name}")
        return None

    async def fetch_crypto_price_from_binance(self, crypto_name: str, format_type: str = "price") -> str | None:
        """Fetch cryptocurrency price from Binance API as fallback"""
        try:
            # Ensure crypto_name is a string
            if not isinstance(crypto_name, str):
                crypto_name = str(crypto_name)

            # Binance symbol mapping
            binance_symbols = {
                'bitcoin': 'BTCUSDT',
                'btc': 'BTCUSDT',
                'ethereum': 'ETHUSDT',
                'eth': 'ETHUSDT',
                'monero': 'XMRUSDT',
                'xmr': 'XMRUSDT',
                'solana': 'SOLUSDT',
                'sol': 'SOLUSDT',
                'litecoin': 'LTCUSDT',
                'ltc': 'LTCUSDT',
                'ton': 'TONUSDT',
                'toncoin': 'TONUSDT'
            }

            symbol = binance_symbols.get(crypto_name.lower())
            if not symbol:
                return None

            session = await self.get_crypto_session()
            url = f"https://api.binance.com/api/v3/ticker/24hr?symbol={symbol}"

            async with session.get(url, timeout=aiohttp.ClientTimeout(total=3)) as response:
                if response.status == 200:
                    data = await response.json()
                    price = float(data['lastPrice'])
                    change_24h = float(data['priceChangePercent'])

                    # Format price based on format_type
                    if format_type == "short":
                        if price >= 1000:
                            return f"${price:,.0f}"
                        elif price >= 1:
                            return f"${price:,.2f}"
                        else:
                            return f"${price:.6f}"
                    elif format_type == "full":
                        change_symbol = "📈" if change_24h >= 0 else "📉"
                        if price >= 1000:
                            return f"${price:,.0f} {change_symbol}{change_24h:.1f}%"
                        elif price >= 1:
                            return f"${price:,.2f} {change_symbol}{change_24h:.1f}%"
                        else:
                            return f"${price:.6f} {change_symbol}{change_24h:.1f}%"
                    else:  # default "price"
                        if price >= 1000:
                            return f"${price:,.0f}"
                        elif price >= 1:
                            return f"${price:,.2f}"
                        else:
                            return f"${price:.6f}"

        except Exception as e:
            logger.warning(f"Binance API failed for {crypto_name}: {e}")

        return None

    async def fetch_crypto_price_from_coinmarketcap(self, crypto_name: str, format_type: str = "price") -> str | None:
        """Fetch cryptocurrency price from CoinMarketCap API as fallback"""
        try:
            # Ensure crypto_name is a string
            if not isinstance(crypto_name, str):
                crypto_name = str(crypto_name)

            # CoinMarketCap symbol mapping
            cmc_symbols = {
                'bitcoin': 'BTC',
                'btc': 'BTC',
                'ethereum': 'ETH',
                'eth': 'ETH',
                'monero': 'XMR',
                'xmr': 'XMR',
                'solana': 'SOL',
                'sol': 'SOL',
                'litecoin': 'LTC',
                'ltc': 'LTC',
                'ton': 'TON',
                'toncoin': 'TON'
            }

            symbol = cmc_symbols.get(crypto_name.lower())
            if not symbol:
                return None

            session = await self.get_crypto_session()
            url = f"https://pro-api.coinmarketcap.com/v1/cryptocurrency/quotes/latest?symbol={symbol}"

            # Check for CoinMarketCap API key
            headers = {}
            cmc_api_key = os.getenv('COINMARKETCAP_API_KEY')
            if cmc_api_key:
                headers['X-CMC_PRO_API_KEY'] = cmc_api_key

            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=3)) as response:
                if response.status == 200:
                    data = await response.json()
                    crypto_data = data['data'][symbol]
                    price = float(crypto_data['quote']['USD']['price'])
                    change_24h = float(crypto_data['quote']['USD']['percent_change_24h'])

                    # Format price based on format_type
                    if format_type == "short":
                        if price >= 1000:
                            return f"${price:,.0f}"
                        elif price >= 1:
                            return f"${price:,.2f}"
                        else:
                            return f"${price:.6f}"
                    elif format_type == "full":
                        change_symbol = "📈" if change_24h >= 0 else "📉"
                        if price >= 1000:
                            return f"${price:,.0f} {change_symbol}{change_24h:.1f}%"
                        elif price >= 1:
                            return f"${price:,.2f} {change_symbol}{change_24h:.1f}%"
                        else:
                            return f"${price:.6f} {change_symbol}{change_24h:.1f}%"
                    else:  # default "price"
                        if price >= 1000:
                            return f"${price:,.0f}"
                        elif price >= 1:
                            return f"${price:,.2f}"
                        else:
                            return f"${price:.6f}"

        except Exception as e:
            logger.warning(f"CoinMarketCap API failed for {crypto_name}: {e}")

        return None

    async def fetch_crypto_price(self, crypto_name: str, format_type: str = "price") -> str:
        """
        Fetch cryptocurrency price with multi-provider fallback system

        Args:
            crypto_name: Name of the cryptocurrency (e.g., 'bitcoin', 'ethereum')
            format_type: How to format the price ('price', 'short', 'full')

        Returns:
            Formatted price string or fallback if all providers fail
        """
        # Check cache first
        cache_key = f"{crypto_name}_{format_type}"
        now = datetime.now()

        if cache_key in self.price_cache and cache_key in self.cache_expiry:
            if now < self.cache_expiry[cache_key]:
                logger.debug(f"Using cached price for {crypto_name}")
                return self.price_cache[cache_key]

        # Try providers in order: CoinGecko -> Binance -> CoinMarketCap
        providers = [
            ("CoinGecko", self.fetch_crypto_price_from_coingecko),
            ("Binance", self.fetch_crypto_price_from_binance),
            ("CoinMarketCap", self.fetch_crypto_price_from_coinmarketcap)
        ]

        for provider_name, provider_func in providers:
            try:
                logger.debug(f"Trying {provider_name} for {crypto_name}")
                result = await provider_func(crypto_name, format_type)

                if result:
                    logger.info(f"Successfully fetched {crypto_name} price from {provider_name}: {result}")
                    # Ensure result is a string before caching
                    result_str = str(result) if result is not None else f"${crypto_name}"
                    # Cache the result for 6 minutes
                    self.price_cache[cache_key] = result_str
                    self.cache_expiry[cache_key] = now + timedelta(minutes=6)
                    return result_str

            except Exception as e:
                logger.warning(f"{provider_name} failed for {crypto_name}: {e}")
                continue

        # If all providers fail, try to use stale cached data
        if cache_key in self.price_cache:
            logger.warning(f"All providers failed for {crypto_name}, using stale cached data")
            return self.price_cache[cache_key]

        # Final fallback - return a formatted fallback message
        logger.error(f"All providers failed for {crypto_name}, using fallback")
        # Ensure crypto_name is a string before formatting
        crypto_name_str = str(crypto_name) if crypto_name else "unknown"
        return f"${crypto_name_str}:ERR"

    async def process_dynamic_name(self, name_template: str) -> str:
        """
        Process a name template with dynamic tokens

        Supported tokens:
        - {bitcoin_price}, {btc_price}, {ethereum_price}, {eth_price}, etc.
        - {bitcoin_short}, {btc_short} - shorter price format
        - {bitcoin_full}, {btc_full} - price with 24h change

        Examples:
        - "CARTEL • Bitcoin {bitcoin_price}" -> "CARTEL • Bitcoin $117,626"
        - "Trading Hub • BTC {btc_short}" -> "Trading Hub • BTC $117,626"
        - "Crypto Zone • {ethereum_full}" -> "Crypto Zone • $2,962.44 📈2.1%"
        - "Market Watch • ETH {eth_price} • TON {ton_price}" -> "Market Watch • ETH $2,962.44 • TON $7.45"

        Args:
            name_template: Template string with tokens

        Returns:
            Processed name with dynamic values
        """
        processed_name = name_template

        # Find all price tokens in the template - multiple formats
        price_pattern_old = r'\{([a-zA-Z\-]+)_(price|short|full)\}'  # Old: {bitcoin_price}
        price_pattern_new = r'\$\{\{([a-zA-Z\-]+)\}\}'  # New: ${{bitcoin}}
        price_pattern_dollar = r'\$([a-zA-Z]+)'  # Current: $solana, $bitcoin

        # Process old format tokens
        matches_old = re.findall(price_pattern_old, processed_name, re.IGNORECASE)
        for crypto_name, format_type in matches_old:
            token = f"{{{crypto_name}_{format_type}}}"
            try:
                price_value = await self.fetch_crypto_price(crypto_name, format_type)
                if price_value is not None:
                    price_value = str(price_value)
                    processed_name = processed_name.replace(token, price_value)
                    logger.info(f"Replaced {token} with {price_value}")
                else:
                    fallback_value = f"${str(crypto_name)}:ERR"
                    processed_name = processed_name.replace(token, fallback_value)
                    logger.warning(f"Using fallback for {token}: {fallback_value}")
            except Exception as e:
                logger.warning(f"Error processing price token {token}: {e}")
                fallback_value = f"${str(crypto_name)}"
                processed_name = processed_name.replace(token, fallback_value)

        # Process new format tokens
        matches_new = re.findall(price_pattern_new, processed_name, re.IGNORECASE)
        for crypto_name in matches_new:
            token = f"${{{{{crypto_name}}}}}"  # Reconstruct full token: ${{bitcoin}}
            try:
                price_value = await self.fetch_crypto_price(crypto_name, "price")  # Default to price format
                if price_value is not None:
                    price_value = str(price_value)
                    processed_name = processed_name.replace(token, price_value)
                    logger.info(f"Replaced {token} with {price_value}")
                else:
                    fallback_value = f"${str(crypto_name)}:ERR"
                    processed_name = processed_name.replace(token, fallback_value)
            except Exception as e:
                logger.warning(f"Error processing price token {token}: {e}")
                fallback_value = f"${str(crypto_name)}:ERR"
                processed_name = processed_name.replace(token, fallback_value)

        # Process current dollar format tokens
        matches_dollar = re.findall(price_pattern_dollar, processed_name, re.IGNORECASE)
        for crypto_name in matches_dollar:
            token = f"${crypto_name}"
            try:
                price_value = await self.fetch_crypto_price(crypto_name, "price")
                if price_value is not None:
                    price_value = str(price_value)
                    processed_name = processed_name.replace(token, price_value)
                    logger.info(f"Replaced {token} with {price_value}")
                else:
                    fallback_value = f"${str(crypto_name)}:ERR"
                    processed_name = processed_name.replace(token, fallback_value)
            except Exception as e:
                logger.warning(f"Error processing price token {token}: {e}")
                fallback_value = f"${str(crypto_name)}:ERR"
                processed_name = processed_name.replace(token, fallback_value)

        return processed_name

    def get_db_connection(self):
        """Get database connection with timeout"""
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA busy_timeout=30000')
        return conn

    async def start_rotation_system(self):
        """Start only the price refresh system - rotation is handled by dedicated workflow"""
        try:
            logger.info("🚀 Starting price refresh system only (rotation disabled - handled by dedicated workflow)...")

            # Initialize bot reference if missing
            if not self.bot:
                logger.error("❌ Bot reference missing - cannot start price refresh")
                return False

            # Set only price refresh flag active - rotation is disabled
            self.rotation_active = False  # Disabled - handled by separate workflow
            self.price_refresh_active = True
            logger.info("✅ Price refresh flag set to active, rotation disabled")

            # DO NOT START rotation task - it's handled by separate workflow
            logger.info("🔄 Server name rotation DISABLED - handled by dedicated Server Name Rotator workflow")

            # Start price refresh task only
            if not hasattr(self, 'price_refresh_task') or self.price_refresh_task is None or self.price_refresh_task.done():
                self.price_refresh_task = asyncio.create_task(self.price_refresh_loop())
                logger.info("✅ Price refresh task started")
            else:
                logger.info("🔄 Price refresh task already running")

            logger.info("✅ Price refresh system started successfully (rotation handled by dedicated workflow)")
            return True

        except Exception as e:
            logger.error(f"❌ Error starting price refresh system: {e}")
            import traceback
            traceback.print_exc()
            return False

    async def stop_rotation_system(self):
        """Stop the server name rotation system and cache clearing"""
        self.rotation_active = False
        self.price_refresh_active = False

        if self.rotation_task:
            self.rotation_task.cancel()
            try:
                await self.rotation_task
            except asyncio.CancelledError:
                pass

        if self.cache_clear_task:
            self.cache_clear_task.cancel()
            try:
                await self.cache_clear_task
            except asyncio.CancelledError:
                pass

        if self.price_refresh_task:
            self.price_refresh_task.cancel()
            try:
                await self.price_refresh_task
            except asyncio.CancelledError:
                pass

        logger.info("Server name rotation system, cache clearing, and price refresh stopped")

    async def calculate_next_check_interval(self) -> int:
        """Calculate optimal interval until next rotation check"""
        try:
            if not self.guild_config_db:
                return 60  # Default 1 minute

            import psycopg2
            from datetime import timezone

            with psycopg2.connect(self.guild_config_db.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        SELECT guild_id, rotation_interval_hours, last_rotation
                        FROM server_name_config 
                        WHERE rotation_enabled = TRUE
                    ''')

                    guilds = cursor.fetchall()
                    if not guilds:
                        return 300  # Check every 5 minutes if no active rotations

                    current_time = datetime.now(timezone.utc)
                    min_time_to_next = float('inf')

                    for guild_id, interval_hours, last_rotation in guilds:
                        if last_rotation:
                            # Handle PostgreSQL timestamp format
                            if isinstance(last_rotation, str):
                                last_time = datetime.fromisoformat(last_rotation.replace('Z', '+00:00'))
                            else:
                                last_time = last_rotation

                            if last_time.tzinfo is None:
                                last_time = last_time.replace(tzinfo=timezone.utc)

                            # Calculate when the next rotation should occur
                            next_rotation_time = last_time + timedelta(hours=interval_hours)
                            time_until_next = (next_rotation_time - current_time).total_seconds()

                            if time_until_next < min_time_to_next:
                                min_time_to_next = time_until_next

                    # If any rotation is overdue, check immediately
                    if min_time_to_next <= 0:
                        return 1

                    # Check a bit before the actual rotation time (30 seconds early)
                    optimal_sleep = max(1, min(min_time_to_next - 30, 300))  # Max 5 minutes, min 1 second

                    return int(optimal_sleep)

        except Exception as e:
            logger.error(f"Error calculating next check interval: {e}")
            return 60  # Default to 1 minute on error

    async def verify_rotation_setup(self):
        """Verify that rotation is properly configured"""
        try:
            if not self.guild_config_db:
                logger.error("❌ Guild config database not available")
                return

            import psycopg2
            with psycopg2.connect(self.guild_config_db.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        SELECT guild_id, rotation_enabled, rotation_interval_hours
                        FROM server_name_config 
                        WHERE rotation_enabled = TRUE
                    ''')

                    enabled_guilds = cursor.fetchall()
                    logger.info(f"🔍 Found {len(enabled_guilds)} guilds with rotation enabled")

                    for guild_id, enabled, interval in enabled_guilds:
                        guild = self.bot.get_guild(guild_id)
                        if guild:
                            names = self.get_guild_names(guild_id)
                            logger.info(f"✅ Guild {guild.name}: {len(names)} names, {interval}h interval")
                        else:
                            logger.warning(f"⚠️ Guild {guild_id} not found in bot")

        except Exception as e:
            logger.error(f"Error verifying rotation setup: {e}")

    async def rotation_loop(self):
        """Main rotation loop with precise timing checks"""
        logger.info("🔄 Starting rotation loop...")
        while self.rotation_active:
            try:
                logger.info("🔄 Executing rotation check cycle...")
                await self.check_and_rotate_names()

                # Calculate optimal sleep time based on next rotation
                next_sleep = await self.calculate_next_check_interval()
                logger.info(f"Next rotation check in {next_sleep}s")

                await asyncio.sleep(next_sleep)
            except asyncio.CancelledError:
                logger.info("🔄 Rotation loop cancelled")
                break
            except Exception as e:
                logger.error(f"Error in name rotation loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

    async def cache_clear_loop(self):
        """Cache clearing loop that runs every 10 minutes to prevent heartbeat blocking"""
        while self.rotation_active:
            try:
                await self.clear_cached_data()
                await asyncio.sleep(600)  # Clear cache every 10 minutes
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cache clearing loop: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error

    async def price_refresh_loop(self):
        """Price refresh loop that updates server names with current prices"""
        logger.info("💰 Starting price refresh loop...")
        while self.price_refresh_active:
            try:
                logger.debug("💰 Executing price refresh check cycle...")
                await self.check_and_refresh_prices()
                await asyncio.sleep(60)  # Check every 1 minute to detect small intervals
            except asyncio.CancelledError:
                logger.info("💰 Price refresh loop cancelled")
                break
            except Exception as e:
                logger.error(f"Error in price refresh loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

    async def check_and_refresh_prices(self):
        """Check all guilds and refresh cryptocurrency prices if needed"""
        try:
            logger.info("Starting price refresh check...")
            # Get all guilds with rotation enabled and price refresh enabled
            if self.guild_config_db:
                try:
                    import asyncio
                    import asyncpg

                    # Use async database connection with manual timeout handling
                    try:
                        conn_task = asyncio.create_task(asyncpg.connect(self.guild_config_db.database_url))
                        conn = await asyncio.wait_for(conn_task, timeout=5.0)  # 5 second timeout

                        try:
                            # Get guilds with price refresh enabled
                            fetch_task = asyncio.create_task(conn.fetch('''
                                SELECT guild_id, price_refresh_interval_minutes, updated_at as last_price_refresh
                                FROM guild_config 
                                WHERE server_name_enabled = TRUE AND price_refresh_enabled = TRUE
                            '''))
                            guilds_to_refresh = await asyncio.wait_for(fetch_task, timeout=5.0)

                            for guild_id, interval_minutes, last_refresh in guilds_to_refresh:
                                if self.should_refresh_prices(last_refresh, interval_minutes):
                                    await self.refresh_guild_prices(guild_id)
                                    
                                    # Update timestamp
                                    update_task = asyncio.create_task(conn.execute('''
                                        UPDATE guild_config 
                                        SET updated_at = NOW() 
                                        WHERE guild_id = $1
                                    ''', guild_id))
                                    await asyncio.wait_for(update_task, timeout=3.0)
                                    logger.info(f"Updated last_price_refresh timestamp for guild {guild_id}")
                        finally:
                            await conn.close()
                    except asyncio.TimeoutError:
                        logger.error("Database operation timeout in price refresh check")

                except asyncio.TimeoutError:
                    logger.error("Database query timeout in price refresh check (10 seconds)")
                except Exception as e:
                    logger.error(f"Error during price refresh check: {e}")

        except Exception as e:
            logger.error(f"Error checking price refreshes: {e}")

    def should_refresh_prices(self, last_refresh, interval_minutes: int) -> bool:
        """Check if enough time has passed for price refresh"""
        try:
            if not last_refresh:
                return True  # Never refreshed, do it now

            # Handle PostgreSQL timestamp format - ensure UTC timezone
            if isinstance(last_refresh, str):
                last_time = datetime.fromisoformat(last_refresh.replace('Z', '+00:00'))
            else:
                last_time = last_refresh

            # Make sure we're comparing UTC times
            from datetime import timezone
            if last_time.tzinfo is None:
                last_time = last_time.replace(tzinfo=timezone.utc)

            current_time = datetime.now(timezone.utc)
            time_diff = current_time - last_time

            # Convert minutes to seconds for comparison
            required_seconds = interval_minutes * 60
            actual_seconds = time_diff.total_seconds()

            logger.info(f"Price refresh timing: last={last_time}, current={current_time}, diff={actual_seconds}s, required={required_seconds}s")

            return actual_seconds >= required_seconds

        except Exception as e:
            logger.error(f"Error checking price refresh time: {e}")
            return False

    async def refresh_guild_prices(self, guild_id: int):
        """Refresh cryptocurrency prices in current server name"""
        try:
            guild = self.bot.get_guild(guild_id)
            if not guild:
                logger.warning(f"Guild {guild_id} not found for price refresh")
                return

            current_name = guild.name
            logger.info(f"Price refresh check for guild {guild_id}: current name = '{current_name}'")

            # Get all available templates and current rotation state
            guild_names = self.get_guild_names(guild_id)
            config = self.get_guild_config(guild_id)
            current_index = config.get('current_name_index', 0)

            if not guild_names or current_index >= len(guild_names):
                logger.info(f"No valid server names found for price refresh in guild {guild_id}")
                return

            # CRITICAL: Get the current template from server_name_config table for proper coordination
            # This ensures the price refresh uses the SAME template the rotator is using
            config = self.get_guild_config(guild_id)
            current_rotation_index = config.get('current_name_index', 0)
            
            if current_rotation_index >= len(guild_names):
                current_rotation_index = 0
                
            original_template = guild_names[current_rotation_index]
            logger.info(f"Using CURRENT rotation template from database at index {current_rotation_index}: '{original_template}'")

            # Check if original template has price tokens - enhanced pattern detection
            price_pattern_old = r'\{([a-zA-Z\-]+)_(price|short|full)\}'  # Old format: {bitcoin_price}
            price_pattern_new = r'\$\{\{([a-zA-Z\-]+)\}\}'  # New format: ${{bitcoin}}
            price_pattern_dollar = r'\$([a-zA-Z]+)'  # Current format: $solana, $bitcoin, etc.
            
            has_price_tokens = (re.search(price_pattern_old, original_template, re.IGNORECASE) or 
                               re.search(price_pattern_new, original_template, re.IGNORECASE) or
                               re.search(price_pattern_dollar, original_template, re.IGNORECASE))
            
            logger.info(f"Original template has price tokens: {bool(has_price_tokens)}")
            logger.info(f"Template: '{original_template}'")
            logger.info(f"Pattern tests - old: {bool(re.search(price_pattern_old, original_template, re.IGNORECASE))}, new: {bool(re.search(price_pattern_new, original_template, re.IGNORECASE))}, dollar: {bool(re.search(price_pattern_dollar, original_template, re.IGNORECASE))}")

            # Force price refresh if any crypto symbols are detected
            crypto_symbols = ['btc', 'eth', 'sol', 'ton', 'bitcoin', 'ethereum', 'solana', 'toncoin']
            for symbol in crypto_symbols:
                if symbol.lower() in original_template.lower():
                    has_price_tokens = True
                    logger.info(f"Detected crypto symbol '{symbol}' in template, forcing price refresh")
                    break

            if has_price_tokens:
                # Clear cache to force fresh price fetch
                self.price_cache.clear()
                self.cache_expiry.clear()
                logger.info("Cleared price cache to force fresh fetch")

                # Process the original template with fresh prices
                refreshed_name = await self.process_dynamic_name(original_template)
                logger.info(f"Processed template result: '{refreshed_name}'")

                # Only update if the refreshed name is actually different
                if current_name.strip() != refreshed_name.strip():
                    logger.info(f"Price refresh needed: '{current_name}' -> '{refreshed_name}'")
                    try:
                        await guild.edit(name=refreshed_name)
                        logger.info(f"✅ Price refresh successful: '{current_name}' -> '{refreshed_name}'")

                        # Send notification to log channel
                        await self.send_price_refresh_notification(guild_id, current_name, refreshed_name)

                    except discord.Forbidden:
                        logger.error(f"❌ Permission denied refreshing prices for guild {guild_id}")
                    except discord.HTTPException as e:
                        logger.error(f"❌ Discord API error refreshing prices for guild {guild_id}: {e}")
                else:
                    logger.debug(f"Price refresh skipped - no price change detected for guild {guild_id}")
            else:
                logger.info(f"Price refresh skipped - template has no price tokens for guild {guild_id}")

        except Exception as e:
            logger.error(f"Error refreshing prices for guild {guild_id}: {e}")

    async def send_price_refresh_notification(self, guild_id: int, old_name: str, new_name: str):
        """Send price refresh notification to the configured log channel"""
        try:
            if not self.guild_config_db:
                return

            # Get the log channel ID
            log_channel_id = self.guild_config_db.get_log_channel_id(guild_id)
            if not log_channel_id:
                return

            # Get the log channel
            log_channel = self.bot.get_channel(log_channel_id)
            if not log_channel:
                return

            # Create embed for price refresh
            embed = discord.Embed(
                title="💰 Price Refresh",
                description=f"Cryptocurrency prices updated in server name",
                color=discord.Color.blue(),
                timestamp=datetime.now()
            )
            embed.add_field(name="Previous", value=f"`{old_name}`", inline=True)
            embed.add_field(name="Updated", value=f"`{new_name}`", inline=True)
            embed.set_footer(text="Automatic Price Refresh")

            await log_channel.send(embed=embed)

        except Exception as e:
            logger.error(f"Error sending price refresh notification: {e}")

    async def clear_cached_data(self):
        """Clear cached data to prevent inconsistencies - lightweight version"""
        try:
            # Clear only expired entries to avoid blocking
            current_time = time.time()
            expired_keys = []

            for key, expiry_time in self.cache_expiry.items():
                if current_time > expiry_time:
                    expired_keys.append(key)

            for key in expired_keys:
                self.price_cache.pop(key, None)
                self.cache_expiry.pop(key, None)

            if expired_keys:
                logger.info(f"Cleared {len(expired_keys)} expired cache entries")

        except Exception as e:
            logger.error(f"Error clearing cached data: {e}")

    async def force_refresh_all_data(self):
        """Force immediate refresh of all cached data - lightweight version"""
        try:
            # Clear all caches immediately
            self.price_cache.clear()
            self.cache_expiry.clear()

            logger.info("Force refreshed all cached data")

        except Exception as e:
            logger.error(f"Error in force refresh: {e}")

    async def should_update_prices_during_rotation(self, guild_id: int) -> bool:
        """Check if prices should be updated during rotation based on price refresh settings"""
        try:
            if not self.guild_config_db:
                return True  # Default to updating prices if no config

            import psycopg2
            with psycopg2.connect(self.guild_config_db.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        SELECT price_refresh_enabled, price_refresh_interval_minutes, last_price_refresh
                        FROM server_name_config 
                        WHERE guild_id = %s
                    ''', (guild_id,))

                    result = cursor.fetchone()
                    if not result:
                        return True

                    price_refresh_enabled, interval_minutes, last_price_refresh = result

                    # If price refresh is disabled, update prices during rotation
                    if not price_refresh_enabled:
                        return True

                    # If price refresh is enabled, only update if it's time for a refresh
                    return self.should_refresh_prices(last_price_refresh, interval_minutes)

        except Exception as e:
            logger.error(f"Error checking price update timing: {e}")
            return True  # Default to updating on error

    async def process_dynamic_name_with_cached_prices(self, name: str) -> str:
        """Process dynamic name tokens but use cached prices to avoid frequent updates"""
        try:
            # Look for existing price in current server name to reuse
            import re

            # Find all price tokens in the name
            price_pattern = r'\{([a-zA-Z\-]+)_(price|short|full)\}'
            matches = re.findall(price_pattern, name, re.IGNORECASE)

            if not matches:
                return name  # No price tokens found

            processed_name = name
            for crypto_name, format_type in matches:
                # Try to get cached price first
                cache_key = f"{crypto_name}_{format_type}"
                if cache_key in self.price_cache:
                    cached_price = self.price_cache[cache_key]
                    token = "{" + crypto_name + "_" + format_type + "}"
                    processed_name = processed_name.replace(token, cached_price)
                    logger.debug(f"Used cached price for {crypto_name}: {cached_price}")
                else:
                    # If no cached price, fetch new one
                    fresh_price = await self.fetch_crypto_price(crypto_name, format_type)
                    token = "{" + crypto_name + "_" + format_type + "}"
                    processed_name = processed_name.replace(token, fresh_price)
                    logger.debug(f"Fetched fresh price for {crypto_name}: {fresh_price}")

            return processed_name

        except Exception as e:
            logger.error(f"Error processing dynamic name with cached prices: {e}")
            return name  # Return original name on error

    async def check_and_rotate_names(self):
        """Check all guilds and rotate names if needed"""
        try:
            # Use PostgreSQL database for rotation data
            if self.guild_config_db:
                import psycopg2
                from datetime import timezone
                with psycopg2.connect(self.guild_config_db.database_url) as conn:
                    with conn.cursor() as cursor:
                        # Get all guilds with rotation enabled
                        cursor.execute('''
                            SELECT guild_id, rotation_interval_hours, current_name_index, 
                                   last_rotation, rotation_mode, backup_original_name
                            FROM server_name_config 
                            WHERE rotation_enabled = TRUE
                        ''')

                        guilds_to_rotate = cursor.fetchall()

                        for guild_data in guilds_to_rotate:
                            guild_id, interval_hours, current_index, last_rotation, mode, backup_name = guild_data

                            logger.debug(f"Checking rotation for guild {guild_id}: mode={mode}, last_rotation={last_rotation}")

                            # Check if it's time to rotate
                            should_rotate = False
                            if last_rotation:
                                try:
                                    if isinstance(last_rotation, str):
                                        last_rotation = datetime.fromisoformat(last_rotation.replace('Z', '+00:00'))

                                    if last_rotation.tzinfo is None:
                                        last_rotation = last_rotation.replace(tzinfo=timezone.utc)

                                    time_since = (datetime.now(timezone.utc) - last_rotation).total_seconds()
                                    hours_since = time_since / 3600

                                    logger.debug(f"Guild {guild_id}: {hours_since:.2f} hours since last rotation (need {interval_hours})")

                                    if hours_since >= interval_hours:
                                        should_rotate = True
                                        logger.info(f"🔄 Time to rotate guild {guild_id} (last: {hours_since:.2f}h ago)")
                                    else:
                                        logger.debug(f"Guild {guild_id} not due for rotation yet")

                                except Exception as e:
                                    logger.error(f"Error parsing rotation time for guild {guild_id}: {e}")
                                    should_rotate = True  # Force rotation on error
                            else:
                                # No previous rotation, rotate now
                                should_rotate = True
                                logger.info(f"🔄 First rotation for guild {guild_id}")

                            if should_rotate:
                                try:
                                    await self.rotate_guild_name(guild_id, current_index, mode, 'automatic')
                                    logger.info(f"✅ Successfully rotated guild {guild_id}")
                                    
                                    # Add small delay to prevent immediate price refresh conflict
                                    await asyncio.sleep(2)
                                    
                                except Exception as rotate_error:
                                    logger.error(f"❌ Failed to rotate guild {guild_id}: {rotate_error}")

        except Exception as e:
            logger.error(f"Error checking name rotations: {e}")

    def should_rotate_name(self, last_rotation: str, interval_hours: int) -> bool:
        """Check if enough time has passed for rotation with precise timing"""
        try:
            # If no previous rotation, always rotate
            if last_rotation is None:
                logger.info("No previous rotation found, allowing rotation")
                return True

            # Handle PostgreSQL timestamp format - ensure UTC timezone
            if isinstance(last_rotation, str):
                last_time = datetime.fromisoformat(last_rotation.replace('Z', '+00:00'))
            else:
                last_time = last_rotation

            # Make sure we're comparing UTC times
            from datetime import timezone
            if last_time.tzinfo is None:
                last_time = last_time.replace(tzinfo=timezone.utc)

            current_time = datetime.now(timezone.utc)
            time_diff = current_time - last_time

            # Convert hours to seconds for comparison
            required_seconds = interval_hours * 3600
            actual_seconds = time_diff.total_seconds()

            # Log precise timing information
            hours_elapsed = actual_seconds / 3600
            minutes_elapsed = (actual_seconds % 3600) / 60
            required_hours = required_seconds / 3600

            logger.info(f"Rotation timing check: {hours_elapsed:.2f}h elapsed ({minutes_elapsed:.0f}m), {required_hours:.0f}h required")

            # Return True if we've reached or exceeded the required time
            return actual_seconds >= required_seconds
        except Exception as e:
            logger.error(f"Error checking rotation time: {e}")
            return False

    async def rotate_guild_name(self, guild_id: int, current_index: int = None, mode: str = None, rotation_type: str = 'automatic'):
        """Rotate the server name for a specific guild"""
        try:
            guild = self.bot.get_guild(guild_id)
            if not guild:
                logger.warning(f"Guild {guild_id} not found for name rotation")
                return

            # Get available names
            names = self.get_guild_names(guild_id)
            if not names:
                logger.warning(f"No names configured for guild {guild_id}")
                return

            # Get config if not provided
            if current_index is None or mode is None:
                config = self.get_guild_config(guild_id)
                if current_index is None:
                    current_index = config.get('current_name_index', 0)
                if mode is None:
                    mode = config.get('rotation_mode', 'sequential')

            # Get next name based on rotation mode
            logger.info(f"Rotation mode for guild {guild_id}: {mode}")
            if mode == 'random':
                logger.info(f"Using random mode with {len(names)} names available")

                # For random mode, ensure we never select the same index twice in a row
                if len(names) > 1:
                    # Create list of all indices except current one
                    available_indices = [i for i in range(len(names)) if i != current_index]

                    if available_indices:
                        next_index = random.choice(available_indices)
                        next_name = names[next_index]
                        logger.info(f"Random selection (avoiding index {current_index}): chose '{next_name}' at index {next_index}")
                    else:
                        # Safety fallback - choose next index in sequence
                        next_index = (current_index + 1) % len(names)
                        next_name = names[next_index]
                        logger.info(f"Random selection (safety fallback): chose '{next_name}' at index {next_index}")
                else:
                    # Only one name available
                    next_name = names[0]
                    next_index = 0
                    logger.info(f"Random selection (single name): chose '{next_name}' at index {next_index}")
            else:  # sequential mode (default)
                logger.info(f"Using sequential mode, current index: {current_index}")
                # Ensure index is within bounds
                if current_index >= len(names):
                    current_index = 0

                next_index = (current_index + 1) % len(names)
                next_name = names[next_index]
                logger.info(f"Sequential selection: chose '{next_name}' at index {next_index}")

            # Store old name
            old_name = guild.name

            # Process dynamic tokens in the name (e.g., cryptocurrency prices)
            # For manual rotations, always fetch fresh prices by clearing cache first
            if rotation_type == 'manual':
                # Clear price cache to ensure fresh prices for manual rotations
                self.price_cache.clear()
                self.cache_expiry.clear()
                logger.info(f"Manual rotation: cleared price cache to fetch fresh prices")

            processed_name = await self.process_dynamic_name(next_name)
            logger.info(f"Processed name for {rotation_type} rotation: '{next_name}' -> '{processed_name}'")

            # Change server name
            try:
                await guild.edit(name=processed_name)
                success = True
                error_msg = None
                logger.info(f"Successfully rotated name for guild {guild_id}: '{old_name}' -> '{processed_name}'")
            except discord.Forbidden:
                success = False
                error_msg = "Bot lacks permission to change server name"
                logger.error(f"Permission denied changing name for guild {guild_id}")
            except discord.HTTPException as e:
                success = False
                error_msg = f"Discord API error: {str(e)}"
                logger.error(f"Discord API error changing name for guild {guild_id}: {e}")

            # Update database FIRST before sending notifications
            if success:
                self.update_rotation_status(guild_id, next_index, success)
            self.log_rotation(guild_id, old_name, processed_name, rotation_type, success, error_msg or "")

            # Send notification to lifecycle/log channel and update usage count
            if success:
                self.update_name_usage(guild_id, next_name)
                
                # Send rotation notification for successful rotations
                try:
                    await self.send_rotation_notification(guild_id, old_name, processed_name, success, error_msg or "")
                    logger.info(f"✅ Rotation notification sent for guild {guild_id}")
                except Exception as notify_error:
                    logger.error(f"❌ Failed to send rotation notification: {notify_error}")
            else:
                # Send error notification for failed rotations
                try:
                    await self.send_rotation_notification(guild_id, old_name, processed_name, success, error_msg or "")
                    logger.info(f"❌ Error notification sent for guild {guild_id}")
                except Exception as notify_error:
                    logger.error(f"❌ Failed to send error notification: {notify_error}")

        except Exception as e:
            logger.error(f"Error rotating guild name for {guild_id}: {e}")
            self.log_rotation(guild_id, "", "", rotation_type, False, str(e))
            # Send error notification to log channel
            await self.send_rotation_notification(guild_id, "", "", False, str(e))

    def get_guild_names(self, guild_id: int) -> List[str]:
        """Get list of names for a guild from PostgreSQL"""
        try:
            if self.guild_config_db:
                return self.guild_config_db.get_server_names(guild_id)
            else:
                logger.error("No guild_config_db available")
                return []

        except Exception as e:
            logger.error(f"Error getting guild names: {e}")
            return []

    async def send_rotation_notification(self, guild_id: int, old_name: str, new_name: str, success: bool, error_msg: str = ""):
        """Send server name rotation notification to the configured lifecycle channel"""
        try:
            # Skip if no guild_config_db available
            if not self.guild_config_db:
                logger.warning(f"No guild_config_db available for rotation notification")
                return

            # Try to get lifecycle channel first, then fall back to log channel
            lifecycle_channel_id = None
            try:
                # Check if guild has lifecycle channel configured
                import psycopg2
                with psycopg2.connect(self.guild_config_db.database_url) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute('''
                            SELECT lifecycle_channel_id 
                            FROM guild_config 
                            WHERE guild_id = %s
                        ''', (guild_id,))
                        result = cursor.fetchone()
                        if result and result[0]:
                            lifecycle_channel_id = result[0]
                            logger.info(f"Found lifecycle channel {lifecycle_channel_id} for guild {guild_id}")
            except Exception as db_error:
                logger.warning(f"Error getting lifecycle channel: {db_error}")

            # If no lifecycle channel, try log channel as fallback
            if not lifecycle_channel_id:
                try:
                    lifecycle_channel_id = self.guild_config_db.get_log_channel_id(guild_id)
                    if lifecycle_channel_id:
                        logger.info(f"Using log channel {lifecycle_channel_id} as fallback for guild {guild_id}")
                except Exception as log_error:
                    logger.warning(f"Error getting log channel: {log_error}")

            if not lifecycle_channel_id:
                logger.info(f"No lifecycle or log channel configured for guild {guild_id}")
                return

            # Get the channel
            channel = self.bot.get_channel(lifecycle_channel_id)
            if not channel:
                logger.warning(f"Channel {lifecycle_channel_id} not found for guild {guild_id}")
                return

            # Create embed based on success/failure
            if success:
                embed = discord.Embed(
                    title="🔄 Server Name Rotation",
                    description=f"Server name has been automatically rotated",
                    color=0x00d4ff,
                    timestamp=datetime.now()
                )
                embed.add_field(name="🏷️ Name Change", value=f"**Previous:** `{old_name}`\n**Current:** `{new_name}`", inline=False)

                # Get actual rotation mode and next rotation time
                config = self.get_guild_config(guild_id)
                mode = config.get('rotation_mode', 'sequential').title()
                interval_hours = config.get('rotation_interval_hours', 1)

                embed.add_field(name="🎲 Rotation Details", value=f"**Mode:** {mode}\n**Interval:** {interval_hours} hour{'s' if interval_hours != 1 else ''}", inline=True)

                # Calculate next rotation time
                from datetime import timezone, timedelta
                next_rotation = datetime.now(timezone.utc) + timedelta(hours=interval_hours)
                embed.add_field(name="⏰ Next Rotation", value=f"<t:{int(next_rotation.timestamp())}:R>", inline=True)

                embed.set_footer(text="🎲 Automatic Server Name Rotation System")

                # Add thumbnail if guild has icon
                guild = self.bot.get_guild(guild_id)
                if guild and guild.icon:
                    embed.set_thumbnail(url=guild.icon.url)

            else:
                embed = discord.Embed(
                    title="❌ Server Name Rotation Failed",
                    description=f"Failed to rotate server name automatically",
                    color=0xff4444,
                    timestamp=datetime.now()
                )
                if old_name:
                    embed.add_field(name="Current Name", value=f"`{old_name}`", inline=True)
                if new_name:
                    embed.add_field(name="Attempted Name", value=f"`{new_name}`", inline=True)
                if error_msg:
                    embed.add_field(name="Error Details", value=f"```{error_msg[:1000]}``", inline=False)
                embed.set_footer(text="Server Name Rotation Error")

            # Send the embed
            await channel.send(embed=embed)
            logger.info(f"✅ Sent server name rotation notification to {channel.name} ({channel.id}) for guild {guild_id}")

        except Exception as e:
            logger.error(f"❌ Error sending server name rotation notification: {e}")
            import traceback
            traceback.print_exc()

    def update_rotation_status(self, guild_id: int, new_index: int, success: bool):
        """Update rotation status in database"""
        try:
            # Use PostgreSQL through guild_config_db
            if self.guild_config_db:
                success = self.guild_config_db.update_server_name_config(
                    guild_id,
                    current_name_index=new_index,
                    last_rotation=datetime.now().isoformat()
                )
                if success:
                    logger.info(f"Updated rotation status for guild {guild_id}: index {new_index}")
                else:
                    logger.error(f"Failed to update rotation status for guild {guild_id}")
            else:
                logger.error("No guild_config_db available for updating rotation status")

        except Exception as e:
            logger.error(f"Error updating rotation status: {e}")

    def log_rotation(self, guild_id: int, old_name: str, new_name: str, 
                    rotation_type: str, success: bool, error_msg: str = "", triggered_by: int | None = None):
        """Log name rotation event"""
        try:
            # Use PostgreSQL through guild_config_db
            if self.guild_config_db:
                import psycopg2
                with psycopg2.connect(self.guild_config_db.database_url) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute('''
                            INSERT INTO name_rotation_history 
                            (guild_id, old_name, new_name, rotation_type, success, error_message, triggered_by)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ''', (guild_id, old_name, new_name, rotation_type, success, error_msg, triggered_by))

                        conn.commit()
                        logger.info(f"Logged rotation event for guild {guild_id}: {old_name} -> {new_name}")
            else:
                logger.error("No guild_config_db available for logging rotation")

        except Exception as e:
            logger.error(f"Error logging rotation: {e}")

    def update_name_usage(self, guild_id: int, name_text: str):
        """Update usage count for a name"""
        try:
            # Use PostgreSQL through guild_config_db
            if self.guild_config_db:
                import psycopg2
                with psycopg2.connect(self.guild_config_db.database_url) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute('''
                            UPDATE server_names 
                            SET usage_count = usage_count + 1, last_used = CURRENT_TIMESTAMP
                            WHERE guild_id = %s AND name_text = %s
                        ''', (guild_id, name_text))

                        conn.commit()
                        logger.info(f"Updated usage count for name '{name_text}' in guild {guild_id}")
            else:
                logger.error("No guild_config_db available for updating name usage")

        except Exception as e:
            logger.error(f"Error updating name usage: {e}")

    def get_guild_config(self, guild_id: int) -> Dict:
        """Get guild name configuration from PostgreSQL"""
        try:
            if self.guild_config_db:
                # Use the server name config method for consistent data
                config = self.guild_config_db.get_server_name_config(guild_id)
                logger.info(f"Retrieved guild config for {guild_id}: {config}")
                return config
            else:
                logger.error("No guild_config_db available")
                return {}

        except Exception as e:
            logger.error(f"Error getting guild config: {e}")
            return {}

    def create_default_config(self, guild_id: int, original_name: str = None) -> Dict:
        """Create default configuration for guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()

            cursor.execute('''
                INSERT OR REPLACE INTO guild_name_config 
                (guild_id, rotation_enabled, rotation_interval_hours, rotation_mode, backup_original_name)
                VALUES (?, ?, ?, ?, ?)
            ''', (guild_id, False, 3, 'sequential', original_name))

            conn.commit()
            conn.close()

            return {
                'rotation_enabled': False,
                'rotation_interval_hours': 3,
                'current_name_index': 0,
                'last_rotation': datetime.now().isoformat(),
                'rotation_mode': 'random',
                'backup_original_name': original_name
            }

        except Exception as e:
            logger.error(f"Error creating default config: {e}")
            return {}

    def repair_database_consistency(self, guild_id: int):
        """Repair database consistency issues and clear cache"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()

            # 1. Fix any inactive names that should be active
            cursor.execute('''
                UPDATE server_names 
                SET is_active = 1 
                WHERE guild_id = ? AND is_active = 0
            ''', (guild_id,))

            # 2. Fix name ordering - ensure sequential 0,1,2,3,4...
            cursor.execute('''
                SELECT id FROM server_names 
                WHERE guild_id = ? AND is_active = 1 
                ORDER BY name_order ASC
            ''', (guild_id,))

            rows = cursor.fetchall()
            for i, (name_id,) in enumerate(rows):
                cursor.execute('''
                    UPDATE server_names 
                    SET name_order = ? 
                    WHERE id = ?
                ''', (i, name_id))

            # 3. Get correct count of active names
            cursor.execute('''
                SELECT COUNT(*) FROM server_names 
                WHERE guild_id = ? AND is_active = 1
            ''', (guild_id,))
            active_count = cursor.fetchone()[0]

            # 4. Fix current_name_index if out of bounds
            cursor.execute('''
                SELECT current_name_index FROM guild_name_config 
                WHERE guild_id = ?
            ''', (guild_id,))

            config_row = cursor.fetchone()
            if config_row and config_row[0] >= active_count:
                # Reset to 0 if index is out of bounds
                cursor.execute('''
                    UPDATE guild_name_config 
                    SET current_name_index = 0 
                    WHERE guild_id = ?
                ''', (guild_id,))

            conn.commit()
            conn.close()

            logger.info(f"Database consistency repaired for guild {guild_id}: {active_count} active names")
            return active_count

        except Exception as e:
            logger.error(f"Error repairing database consistency: {e}")
            return 0

    def get_server_names_with_repair(self, guild_id: int) -> List[Dict]:
        """Get server names with automatic database repair"""
        try:
            # First repair any consistency issues
            self.repair_database_consistency(guild_id)

            conn = self.get_db_connection()
            cursor = conn.cursor()

            cursor.execute('''
                SELECT name_text, name_order, usage_count, last_used 
                FROM server_names 
                WHERE guild_id = ? AND is_active = TRUE 
                ORDER BY name_order ASC
            ''', (guild_id,))

            names = []
            for row in cursor.fetchall():
                names.append({
                    'name': row[0],
                    'order': row[1],
                    'usage_count': row[2],
                    'last_used': row[3]
                })

            conn.close()
            return names

        except Exception as e:
            logger.error(f"Error getting server names with repair: {e}")
            return []

    def add_server_name(self, guild_id: int, name_text: str, added_by: int) -> bool:
        """Add a server name to the rotation list using PostgreSQL"""
        try:
            # Validate input
            if not name_text or len(name_text.strip()) == 0:
                logger.error("Cannot add empty server name")
                return False

            name_text = name_text.strip()

            if self.guild_config_db:
                success = self.guild_config_db.add_server_name(guild_id, name_text, added_by)
                if success:
                    logger.info(f"Added server name '{name_text}' for guild {guild_id}")

                    # Check if this is the first name - if so, immediately change server name
                    names = self.guild_config_db.get_server_names(guild_id)
                    if len(names) == 1:
                        # This is the first name, change server name immediately
                        try:
                            asyncio.create_task(self.change_to_first_rotation_name(guild_id))
                        except RuntimeError:
                            logger.info(f"Will change server name to '{name_text}' via Discord command context")

                return success
            else:
                logger.error("Guild config database not available")
                return False
        except Exception as e:
            logger.error(f"Error adding server name: {e}")
            return False

    async def change_to_first_rotation_name(self, guild_id: int):
        """Change server name to the first rotation name"""
        try:
            # Get guild
            guild = self.bot.get_guild(guild_id)
            if not guild:
                logger.error(f"Guild {guild_id} not found")
                return False

            # Get first name
            names = self.get_guild_names(guild_id)
            if not names:
                logger.error(f"No names configured for guild {guild_id}")
                return False

            new_name = names[0]
            next_index = 0

            # Apply rotation
            guild = self.bot.get_guild(guild_id)
            if not guild:
                logger.error(f"Guild {guild_id} not found")
                return False

            old_name = guild.name  # Capture old name before rotation
            success = await self.rotate_server_name(guild, new_name, next_index, old_name)
            if success:
                return True
            else:
                return False

        except Exception as e:
            logger.error(f"Error changing server name to first rotation name: {e}")
            return False

    async def rotate_server_name(self, guild, new_name: str, next_index: int, old_name: str = None) -> bool:
        """Rotate server name and send lifecycle notifications"""
        try:
            await guild.edit(name=new_name)
            logger.info(f"✅ Server name updated to: {new_name}")

            # Send lifecycle notification
            if old_name and old_name != new_name:
                await self.send_lifecycle_notification(guild, new_name, old_name)

            # Update database with new name and timestamp
            await self.update_guild_rotation_data(guild.id, new_name, next_index)

            return True
        except Exception as e:
            logger.error(f"❌ Error rotating server name: {e}")
            return False

    async def send_lifecycle_notification(self, guild, new_name: str, old_name: str):
        """Send notification to lifecycle channel about server name change"""
        try:
            # Get lifecycle channel from guild config
            from utils.guild_config import GuildConfigDatabase
            guild_config = GuildConfigDatabase()
            config = guild_config.get_guild_config(guild.id)

            if not config or not config.get('lifecycle_channel_id'):
                logger.debug(f"No lifecycle channel configured for guild {guild.id}")
                return

            lifecycle_channel = guild.get_channel(config['lifecycle_channel_id'])
            if not lifecycle_channel:
                logger.error(f"Lifecycle channel {config['lifecycle_channel_id']} not found in guild {guild.id}")
                return

            # Create embed for server name rotation notification
            import discord
            embed = discord.Embed(
                title="🔄 Server Name Rotation",
                description=f"Server name has been automatically rotated",
                color=0x00ff00,
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name="Previous Name", value=f"`{old_name}`", inline=False)
            embed.add_field(name="New Name", value=f"`{new_name}`", inline=False)
            embed.set_footer(text="Automatic rotation system")

            await lifecycle_channel.send(embed=embed)
            logger.info(f"✅ Sent server name rotation notification to lifecycle channel in {guild.name}")

        except Exception as e:
            logger.error(f"❌ Error sending lifecycle notification: {e}")

    async def update_guild_rotation_data(self, guild_id: int, new_name: str, next_index: int):
        """Update guild rotation data in database"""
        try:
            # Use PostgreSQL through guild_config_db
            if self.guild_config_db:
                success = self.guild_config_db.update_server_name_config(
                    guild_id,
                    current_name_index=next_index,
                    last_rotation=datetime.now().isoformat()
                )
                if success:
                    logger.info(f"Updated rotation data for guild {guild_id}: index {next_index}")
                else:
                    logger.error(f"Failed to update rotation data for guild {guild_id}")
            else:
                logger.error("No guild_config_db available for updating rotation data")

        except Exception as e:
            logger.error(f"Error updating rotation data: {e}")