"""
CARTEL Dollars System for Casino Practice Mode
Completely separate from real cryptocurrency systems
"""

import sqlite3
import discord
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple
import random
from .currency_config import CurrencyConfig

logger = logging.getLogger(__name__)

class FakeCurrencySystem:
    """System for managing fake currency in casino fake money mode"""
    
    def __init__(self):
        self.db_path = "fake_currency.db"
        self.bot = None  # Will be set by main bot
        self.guild_config_db = None  # Will be set by main bot
        self.currency_config = CurrencyConfig()
        self.init_database()
    
    def get_currency_display_name(self, currency_code: str) -> str:
        """Get display name for currency code"""
        if currency_code.lower() in ['btc', 'configured currency']:
            return self.currency_config.get_primary_currency_name()
        elif currency_code.lower() in ['eth', 'fake_eth']:
            return self.currency_config.get_secondary_currency_name()
        return currency_code.upper()
    
    def get_currency_symbol(self, currency_code: str) -> str:
        """Get symbol for currency code"""
        if currency_code.lower() in ['btc', 'fake_btc']:
            return self.currency_config.get_primary_currency_symbol()
        elif currency_code.lower() in ['eth', 'fake_eth']:
            return self.currency_config.get_secondary_currency_symbol()
        return currency_code.upper()
    
    def init_database(self):
        """Initialize fake currency database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Fake currency wallets table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS fake_wallets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    configured currency REAL DEFAULT 0.0,
                    fake_eth REAL DEFAULT 0.0,
                    last_daily_bonus TEXT,
                    total_earned REAL DEFAULT 0.0,
                    total_lost REAL DEFAULT 0.0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(user_id, guild_id)
                )
            ''')
            
            # Fake currency transactions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS fake_transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    transaction_type TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    amount REAL NOT NULL,
                    balance_before REAL NOT NULL,
                    balance_after REAL NOT NULL,
                    description TEXT,
                    created_at TEXT NOT NULL
                )
            ''')
            
            # Daily bonus tracking
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS daily_bonuses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    bonus_date TEXT NOT NULL,
                    btc_amount REAL NOT NULL,
                    eth_amount REAL NOT NULL,
                    streak_count INTEGER DEFAULT 1,
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, guild_id, bonus_date)
                )
            ''')
            
            # Fake currency casino sessions
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS fake_casino_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    session_start TEXT NOT NULL,
                    session_end TEXT,
                    starting_balance_btc REAL NOT NULL,
                    starting_balance_eth REAL NOT NULL,
                    ending_balance_btc REAL,
                    ending_balance_eth REAL,
                    total_wagered_btc REAL DEFAULT 0.0,
                    total_wagered_eth REAL DEFAULT 0.0,
                    games_played INTEGER DEFAULT 0,
                    games_won INTEGER DEFAULT 0,
                    biggest_win_btc REAL DEFAULT 0.0,
                    biggest_win_eth REAL DEFAULT 0.0,
                    is_active BOOLEAN DEFAULT TRUE
                )
            ''')
            
            # Create indexes for performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_fake_wallets_user_guild ON fake_wallets(user_id, guild_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_fake_transactions_user ON fake_transactions(user_id, guild_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_daily_bonuses_user_date ON daily_bonuses(user_id, guild_id, bonus_date)')
            
            # Enable WAL mode for better concurrency
            cursor.execute('PRAGMA journal_mode=WAL')
            cursor.execute('PRAGMA synchronous=NORMAL')
            cursor.execute('PRAGMA busy_timeout=30000')
            
            conn.commit()
            conn.close()
            logger.info("Fake currency database initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing fake currency database: {e}")
            raise
    
    def get_fake_wallet(self, user_id: int, guild_id: int) -> Dict:
        """Get user's fake currency wallet"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute('PRAGMA journal_mode=WAL')
            conn.execute('PRAGMA synchronous=NORMAL')
            conn.execute('PRAGMA busy_timeout=30000')
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT configured currency, fake_eth, last_daily_bonus, total_earned, total_lost
                FROM fake_wallets
                WHERE user_id = ? AND guild_id = ?
            ''', (user_id, guild_id))
            
            result = cursor.fetchone()
            
            if result:
                wallet = {
                    'fake_btc': result[0],
                    'fake_eth': result[1], 
                    'last_daily_bonus': result[2],
                    'total_earned': result[3],
                    'total_lost': result[4]
                }
            else:
                # Create new wallet with starting balance
                starting_btc = 0.001  # Starting fake BTC
                starting_eth = 0.01   # Starting fake ETH
                now = datetime.now(timezone.utc).isoformat()
                
                cursor.execute('''
                    INSERT INTO fake_wallets 
                    (user_id, guild_id, configured currency, fake_eth, total_earned, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (user_id, guild_id, starting_btc, starting_eth, starting_btc + starting_eth, now, now))
                
                wallet = {
                    'fake_btc': starting_btc,
                    'fake_eth': starting_eth,
                    'last_daily_bonus': None,
                    'total_earned': starting_btc + starting_eth,
                    'total_lost': 0.0
                }
            
            conn.commit()
            conn.close()
            return wallet
            
        except Exception as e:
            logger.error(f"Error getting fake wallet for user {user_id}: {e}")
            return {'fake_btc': 0.0, 'fake_eth': 0.0, 'last_daily_bonus': None, 'total_earned': 0.0, 'total_lost': 0.0}
    
    def get_balance(self, user_id: int, guild_id: int) -> float:
        """Get total fake currency balance for user (BTC + ETH combined)"""
        wallet = self.get_fake_wallet(user_id, guild_id)
        return wallet['fake_btc'] + wallet['fake_eth']
    
    def update_fake_balance(self, user_id: int, guild_id: int, currency: str, amount: float, 
                          transaction_type: str, description: str = None) -> bool:
        """Update user's fake currency balance"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute('PRAGMA journal_mode=WAL')
            conn.execute('PRAGMA synchronous=NORMAL')
            conn.execute('PRAGMA busy_timeout=30000')
            cursor = conn.cursor()
            
            # Get current balance
            current_wallet = self.get_fake_wallet(user_id, guild_id)
            
            # Handle currency name normalization - remove fake_ prefix if it exists
            if currency.startswith('fake_'):
                currency = currency[5:]  # Remove 'fake_' prefix
            
            current_balance = current_wallet.get(f'fake_{currency}', 0.0)
            
            # Calculate new balance
            new_balance = current_balance + amount
            
            # Prevent negative balances
            if new_balance < 0:
                new_balance = 0.0
                amount = -current_balance  # Adjust amount to actual change
            
            # Update wallet
            now = datetime.now(timezone.utc).isoformat()
            cursor.execute(f'''
                UPDATE fake_wallets 
                SET fake_{currency} = ?, updated_at = ?
                WHERE user_id = ? AND guild_id = ?
            ''', (new_balance, now, user_id, guild_id))
            
            # Record transaction
            cursor.execute('''
                INSERT INTO fake_transactions
                (user_id, guild_id, transaction_type, currency, amount, balance_before, balance_after, description, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, guild_id, transaction_type, currency, amount, current_balance, new_balance, description, now))
            
            # Update totals
            if amount > 0:
                cursor.execute('''
                    UPDATE fake_wallets 
                    SET total_earned = total_earned + ?
                    WHERE user_id = ? AND guild_id = ?
                ''', (amount, user_id, guild_id))
            else:
                cursor.execute('''
                    UPDATE fake_wallets 
                    SET total_lost = total_lost + ?
                    WHERE user_id = ? AND guild_id = ?
                ''', (abs(amount), user_id, guild_id))
            
            conn.commit()
            conn.close()
            
            # Send lifecycle event for fake gambling activity
            if self.bot and self.guild_config_db and description and "game" in description.lower():
                try:
                    import asyncio
                    loop = asyncio.get_event_loop()
                    loop.create_task(self._send_fake_gambling_event(user_id, guild_id, currency, amount, transaction_type, description))
                except Exception as e:
                    logger.error(f"Error sending fake gambling lifecycle event: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating fake balance for user {user_id}: {e}")
            return False
    
    def subtract_balance(self, user_id: int, guild_id: int, currency: str, amount: float, description: str = "Balance deduction") -> bool:
        """Subtract balance from user's fake currency account"""
        return self.update_fake_balance(user_id, guild_id, currency, -amount, "debit", description)
    
    def add_balance(self, user_id: int, guild_id: int, currency: str, amount: float, description: str = "Balance addition") -> bool:
        """Add balance to user's fake currency account"""
        return self.update_fake_balance(user_id, guild_id, currency, amount, "credit", description)
    
    def claim_daily_bonus(self, user_id: int, guild_id: int) -> Tuple[bool, str, Dict]:
        """Claim daily bonus for fake currency"""
        conn = None
        try:
            # Enhanced connection management
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute('PRAGMA journal_mode=WAL')
            conn.execute('PRAGMA synchronous=NORMAL')
            conn.execute('PRAGMA busy_timeout=30000')
            conn.execute('PRAGMA wal_autocheckpoint=1000')
            cursor = conn.cursor()
            
            today = datetime.now(timezone.utc).date().isoformat()
            
            # Check if already claimed today
            cursor.execute('''
                SELECT streak_count FROM daily_bonuses
                WHERE user_id = ? AND guild_id = ? AND bonus_date = ?
            ''', (user_id, guild_id, today))
            
            if cursor.fetchone():
                return False, "You have already claimed your daily bonus today!", {}
            
            # Get current streak
            cursor.execute('''
                SELECT bonus_date, streak_count FROM daily_bonuses
                WHERE user_id = ? AND guild_id = ?
                ORDER BY created_at DESC LIMIT 1
            ''', (user_id, guild_id))
            
            last_bonus = cursor.fetchone()
            streak_count = 1
            
            if last_bonus:
                last_date = datetime.fromisoformat(last_bonus[0]).date()
                yesterday = datetime.now(timezone.utc).date() - timedelta(days=1)
                
                if last_date == yesterday:
                    streak_count = last_bonus[1] + 1
                elif last_date < yesterday:
                    streak_count = 1  # Reset streak
            
            # Calculate bonus amounts (increases with streak)
            base_btc = 0.0001
            base_eth = 0.001
            
            streak_multiplier = min(1 + (streak_count - 1) * 0.1, 3.0)  # Max 3x multiplier
            bonus_btc = base_btc * streak_multiplier
            bonus_eth = base_eth * streak_multiplier
            
            # Add some randomness (±20%)
            import random
            bonus_btc *= random.uniform(0.8, 1.2)
            bonus_eth *= random.uniform(0.8, 1.2)
            
            # Record bonus
            now = datetime.now(timezone.utc).isoformat()
            cursor.execute('''
                INSERT INTO daily_bonuses
                (user_id, guild_id, bonus_date, btc_amount, eth_amount, streak_count, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, guild_id, today, bonus_btc, bonus_eth, streak_count, now))
            
            # Update wallet balances
            self.update_fake_balance(user_id, guild_id, 'btc', bonus_btc, 'daily_bonus', f'Daily bonus (streak: {streak_count})')
            self.update_fake_balance(user_id, guild_id, 'eth', bonus_eth, 'daily_bonus', f'Daily bonus (streak: {streak_count})')
            
            # Update last daily bonus timestamp
            cursor.execute('''
                UPDATE fake_wallets
                SET last_daily_bonus = ?
                WHERE user_id = ? AND guild_id = ?
            ''', (now, user_id, guild_id))
            
            conn.commit()
            
            bonus_info = {
                'btc_amount': bonus_btc,
                'eth_amount': bonus_eth,
                'streak_count': streak_count,
                'multiplier': streak_multiplier
            }
            
            return True, "Daily bonus claimed successfully!", bonus_info
            
        except sqlite3.OperationalError as e:
            logger.error(f"Database operational error claiming daily bonus for user {user_id}: {e}")
            return False, "Database is temporarily busy. Please try again.", {}
        except Exception as e:
            logger.error(f"Error claiming daily bonus for user {user_id}: {e}")
            return False, "An error occurred while claiming your daily bonus.", {}
        finally:
            if conn:
                try:
                    conn.close()
                except Exception as e:
                    logger.error(f"Error closing database connection: {e}")
    
    def can_claim_daily_bonus(self, user_id: int, guild_id: int) -> Tuple[bool, Optional[str]]:
        """Check if user can claim daily bonus and return time remaining if not"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute('PRAGMA journal_mode=WAL')
            conn.execute('PRAGMA synchronous=NORMAL')
            conn.execute('PRAGMA busy_timeout=30000')
            conn.execute('PRAGMA wal_autocheckpoint=1000')
            cursor = conn.cursor()
            
            # Get the last bonus timestamp from wallet
            cursor.execute('''
                SELECT last_daily_bonus FROM fake_wallets
                WHERE user_id = ? AND guild_id = ?
            ''', (user_id, guild_id))
            
            result = cursor.fetchone()
            
            if not result or not result[0]:
                return True, None  # No previous bonus, can claim
            
            last_bonus_time = datetime.fromisoformat(result[0])
            current_time = datetime.now(timezone.utc)
            time_diff = current_time - last_bonus_time
            
            # 24 hours = 86400 seconds
            if time_diff.total_seconds() >= 86400:
                return True, None  # 24 hours have passed, can claim
            
            # Calculate remaining time
            remaining_seconds = 86400 - time_diff.total_seconds()
            hours = int(remaining_seconds // 3600)
            minutes = int((remaining_seconds % 3600) // 60)
            
            time_remaining = f"{hours}h {minutes}m"
            return False, time_remaining
            
        except sqlite3.OperationalError as e:
            logger.error(f"Database operational error checking daily bonus eligibility: {e}")
            return False, "Database busy"
        except Exception as e:
            logger.error(f"Error checking daily bonus eligibility: {e}")
            return False, None
        finally:
            if conn:
                try:
                    conn.close()
                except Exception as e:
                    logger.error(f"Error closing database connection: {e}")
    
    def get_fake_transaction_history(self, user_id: int, guild_id: int, limit: int = 20) -> List[Dict]:
        """Get user's fake currency transaction history"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute('PRAGMA journal_mode=WAL')
            conn.execute('PRAGMA synchronous=NORMAL')
            conn.execute('PRAGMA busy_timeout=30000')
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT transaction_type, currency, amount, balance_before, balance_after, description, created_at
                FROM fake_transactions
                WHERE user_id = ? AND guild_id = ?
                ORDER BY created_at DESC
                LIMIT ?
            ''', (user_id, guild_id, limit))
            
            results = cursor.fetchall()
            conn.close()
            
            return [{
                'transaction_type': row[0],
                'currency': row[1],
                'amount': row[2],
                'balance_before': row[3],
                'balance_after': row[4],
                'description': row[5],
                'created_at': row[6]
            } for row in results]
            
        except Exception as e:
            logger.error(f"Error getting fake transaction history: {e}")
            return []
    
    def get_user_stats(self, user_id: int, guild_id: int) -> Dict:
        """Get user's fake currency gambling statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get game-related transactions
            cursor.execute('''
                SELECT transaction_type, currency, amount, description
                FROM fake_transactions
                WHERE user_id = ? AND guild_id = ? AND transaction_type = 'game_result'
            ''', (user_id, guild_id))
            
            transactions = cursor.fetchall()
            
            # Calculate statistics
            total_games = len(transactions)
            games_won = 0
            total_wagered = 0.0
            total_won = 0.0
            
            for tx in transactions:
                amount = tx[2]
                description = tx[3] or ""
                
                if "fake" in description.lower():
                    if amount > 0:
                        # Positive amount means winnings
                        games_won += 1
                        total_won += amount
                    else:
                        # Negative amount means losses
                        total_wagered += abs(amount)
            
            win_rate = (games_won / total_games * 100) if total_games > 0 else 0.0
            net_profit = total_won - total_wagered
            
            conn.close()
            
            return {
                'total_games': total_games,
                'games_won': games_won,
                'win_rate': win_rate,
                'total_wagered': total_wagered,
                'total_won': total_won,
                'net_profit': net_profit
            }
            
        except Exception as e:
            logger.error(f"Error getting user stats: {e}")
            return {
                'total_games': 0,
                'games_won': 0,
                'win_rate': 0.0,
                'total_wagered': 0.0,
                'total_won': 0.0,
                'net_profit': 0.0
            }
    
    def get_fake_leaderboard(self, guild_id: int, currency: str = 'btc', limit: int = 10) -> List[Dict]:
        """Get fake currency leaderboard for guild"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute('PRAGMA journal_mode=WAL')
            conn.execute('PRAGMA synchronous=NORMAL')
            conn.execute('PRAGMA busy_timeout=30000')
            cursor = conn.cursor()
            
            cursor.execute(f'''
                SELECT user_id, fake_{currency}, total_earned, total_lost
                FROM fake_wallets
                WHERE guild_id = ?
                ORDER BY fake_{currency} DESC
                LIMIT ?
            ''', (guild_id, limit))
            
            results = cursor.fetchall()
            conn.close()
            
            return [{
                'user_id': row[0],
                'balance': row[1],
                'total_earned': row[2],
                'total_lost': row[3],
                'rank': i + 1
            } for i, row in enumerate(results)]
            
        except Exception as e:
            logger.error(f"Error getting fake leaderboard: {e}")
            return []
    
    def auto_initialize_guild_users(self, guild_id: int, user_ids: List[int]) -> int:
        """Auto-initialize fake currency wallets for guild members"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute('PRAGMA journal_mode=WAL')
            conn.execute('PRAGMA synchronous=NORMAL')
            conn.execute('PRAGMA busy_timeout=30000')
            cursor = conn.cursor()
            
            initialized_count = 0
            now = datetime.now(timezone.utc).isoformat()
            
            for user_id in user_ids:
                # Check if user already exists
                cursor.execute('''
                    SELECT user_id FROM fake_wallets 
                    WHERE user_id = ? AND guild_id = ?
                ''', (user_id, guild_id))
                
                if not cursor.fetchone():
                    # Initialize new user with starting balance
                    starting_btc = 0.001
                    starting_eth = 0.01
                    
                    cursor.execute('''
                        INSERT INTO fake_wallets 
                        (user_id, guild_id, configured currency, fake_eth, total_earned, total_lost, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (user_id, guild_id, starting_btc, starting_eth, 
                          starting_btc + starting_eth, 0.0, now, now))
                    
                    initialized_count += 1
            
            conn.commit()
            conn.close()
            
            if initialized_count > 0:
                logger.info(f"Auto-initialized {initialized_count} fake currency wallets for guild {guild_id}")
            
            return initialized_count
            
        except Exception as e:
            logger.error(f"Error auto-initializing guild users: {e}")
            return 0
    
    def reset_fake_wallet(self, user_id: int, guild_id: int) -> bool:
        """Reset user's fake wallet to starting balances"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            starting_btc = 0.001
            starting_eth = 0.01
            now = datetime.now(timezone.utc).isoformat()
            
            cursor.execute('''
                UPDATE fake_wallets
                SET fake_btc = ?, fake_eth = ?, total_earned = ?, total_lost = 0.0, updated_at = ?
                WHERE user_id = ? AND guild_id = ?
            ''', (starting_btc, starting_eth, starting_btc + starting_eth, now, user_id, guild_id))
            
            # Record reset transaction
            cursor.execute('''
                INSERT INTO fake_transactions
                (user_id, guild_id, transaction_type, currency, amount, balance_before, balance_after, description, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, guild_id, 'reset', 'btc', starting_btc, 0.0, starting_btc, 'Wallet reset', now))
            
            cursor.execute('''
                INSERT INTO fake_transactions
                (user_id, guild_id, transaction_type, currency, amount, balance_before, balance_after, description, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, guild_id, 'reset', 'eth', starting_eth, 0.0, starting_eth, 'Wallet reset', now))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Error resetting fake wallet: {e}")
            return False
    
    def get_fake_stats(self, guild_id: int = None) -> Dict:
        """Get fake currency statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if guild_id:
                cursor.execute('''
                    SELECT COUNT(*) as total_users,
                           SUM(configured currency) as total_btc,
                           SUM(fake_eth) as total_eth,
                           SUM(total_earned) as total_earned,
                           SUM(total_lost) as total_lost
                    FROM fake_wallets WHERE guild_id = ?
                ''', (guild_id,))
            else:
                cursor.execute('''
                    SELECT COUNT(*) as total_users,
                           SUM(fake_btc) as total_btc,
                           SUM(fake_eth) as total_eth,
                           SUM(total_earned) as total_earned,
                           SUM(total_lost) as total_lost
                    FROM fake_wallets
                ''')
            
            row = cursor.fetchone()
            conn.close()
            
            return {
                'total_users': row[0] or 0,
                'total_btc': row[1] or 0.0,
                'total_eth': row[2] or 0.0,
                'total_earned': row[3] or 0.0,
                'total_lost': row[4] or 0.0
            }
            
        except Exception as e:
            logger.error(f"Error getting fake stats: {e}")
            return {'total_users': 0, 'total_btc': 0.0, 'total_eth': 0.0, 'total_earned': 0.0, 'total_lost': 0.0}
    
    async def _send_fake_gambling_event(self, user_id: int, guild_id: int, currency: str, amount: float, transaction_type: str, description: str):
        """Send fake gambling lifecycle event to configured lifecycle channels"""
        try:
            if not self.bot or not self.guild_config_db:
                return
                
            # Get lifecycle channel for this guild
            lifecycle_channel_id = self.guild_config_db.get_lifecycle_channel_id(guild_id)
            if not lifecycle_channel_id:
                return
                
            channel = self.bot.get_channel(lifecycle_channel_id)
            if not channel:
                return
                
            # Get user info
            try:
                user = self.bot.get_user(user_id) or await self.bot.fetch_user(user_id)
                username = user.display_name if user else f"User{user_id}"
            except:
                username = f"User{user_id}"
            
            # Determine if it's a win or loss from description
            is_win = "win" in description.lower() or "won" in description.lower() or amount > 0
            
            # Create embed for fake gambling event
            if is_win:
                emoji = "🎭"  # Theater mask for fake gambling
                status = "**Practice Win**"
                color = 0x00ff88  # Green-ish but different from real gambling
            else:
                emoji = "📚"  # Book for practice/learning
                status = "**Practice Loss**"
                color = 0xff6600  # Orange-ish but different from real gambling
            
            embed = discord.Embed(
                title=f"{emoji} Fake Currency Gambling Event",
                description=f"{status} | **{username}** used practice mode",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add cryptocurrency thumbnail for fake currencies
            if currency.lower() == 'btc':
                embed.set_thumbnail(url="https://cryptologos.cc/logos/bitcoin-btc-logo.png")
            elif currency.lower() == 'eth':
                embed.set_thumbnail(url="https://cryptologos.cc/logos/ethereum-eth-logo.png")
            
            embed.add_field(
                name="Amount",
                value=f"{abs(amount):.6f} {self.get_currency_display_name(currency)}",
                inline=True
            )
            
            embed.add_field(
                name="Activity",
                value=description,
                inline=True
            )
            
            embed.add_field(
                name="Mode",
                value="🎭 Practice/Fake Money",
                inline=True
            )
            
            embed.add_field(
                name="User ID",
                value=f"`{user_id}`",
                inline=True
            )
            
            embed.add_field(
                name="Guild ID", 
                value=f"`{guild_id}`",
                inline=True
            )
            
            embed.set_footer(text="Fake Currency System - Practice Mode Only")
            
            await channel.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error sending fake gambling lifecycle event: {e}")

# Global instance
fake_currency_system = FakeCurrencySystem()