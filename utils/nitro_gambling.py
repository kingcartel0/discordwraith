import sqlite3
import random
import asyncio
import discord
from datetime import datetime
from cryptography.fernet import Fernet
import os
import base64
import requests
import json

class NitroGamblingSystem:
    def __init__(self, bot=None, guild_config_db=None):
        self.bot = bot
        self.guild_config_db = guild_config_db
        self.db_path = "nitro_gambling.db"
        self.encryption_key = self._get_or_create_encryption_key()
        self.fernet = Fernet(self.encryption_key)
        self._init_database()
    
    def _get_or_create_encryption_key(self):
        """Get or create encryption key for gift links"""
        key_file = ".nitro_encryption_key"
        if os.path.exists(key_file):
            with open(key_file, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_file, 'wb') as f:
                f.write(key)
            return key
    
    def _init_database(self):
        """Initialize the nitro gambling database"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=30000")
        
        # Nitro gift storage
        conn.execute('''CREATE TABLE IF NOT EXISTS nitro_gifts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            encrypted_link TEXT NOT NULL,
            added_by INTEGER NOT NULL,
            added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            claimed_by INTEGER NULL,
            claimed_date TIMESTAMP NULL,
            is_used BOOLEAN DEFAULT FALSE
        )''')
        
        # Guild punishment settings (renamed for compatibility)
        conn.execute('''CREATE TABLE IF NOT EXISTS guild_settings (
            guild_id INTEGER PRIMARY KEY,
            punishment_enabled BOOLEAN DEFAULT FALSE,
            punishment_type TEXT DEFAULT 'ban',
            punishment_duration INTEGER NULL,
            coinflip_cost REAL DEFAULT 0.0025,
            number_guess_cost REAL DEFAULT 0.0025,
            number_range_min INTEGER DEFAULT 1,
            number_range_max INTEGER DEFAULT 10,
            coinflip_daily_limit INTEGER DEFAULT 1,
            number_guess_daily_limit INTEGER DEFAULT 1,
            cooldown_hours INTEGER DEFAULT 24,
            updated_by INTEGER NOT NULL,
            updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        
        # Also create the old table name for backward compatibility if it doesn't exist
        conn.execute('''CREATE TABLE IF NOT EXISTS guild_punishment_settings (
            guild_id INTEGER PRIMARY KEY,
            punishment_enabled BOOLEAN DEFAULT FALSE,
            punishment_type TEXT DEFAULT 'ban',
            punishment_duration INTEGER NULL,
            coinflip_cost REAL DEFAULT 0.0025,
            number_guess_cost REAL DEFAULT 0.0025,
            number_range_min INTEGER DEFAULT 1,
            number_range_max INTEGER DEFAULT 10,
            coinflip_daily_limit INTEGER DEFAULT 1,
            number_guess_daily_limit INTEGER DEFAULT 1,
            cooldown_hours INTEGER DEFAULT 24,
            updated_by INTEGER NOT NULL,
            updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        
        # Gambling history
        conn.execute('''CREATE TABLE IF NOT EXISTS nitro_gambling_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            guild_id INTEGER NOT NULL,
            game_type TEXT NOT NULL,
            bet_amount REAL NOT NULL,
            currency TEXT NOT NULL,
            user_choice TEXT NOT NULL,
            winning_choice TEXT NOT NULL,
            won BOOLEAN NOT NULL,
            gift_claimed INTEGER NULL,
            punishment_applied BOOLEAN DEFAULT FALSE,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        
        # Daily gambling limits table
        conn.execute('''CREATE TABLE IF NOT EXISTS nitro_daily_limits (
            user_id INTEGER NOT NULL,
            guild_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            coinflip_attempts INTEGER DEFAULT 0,
            number_guess_attempts INTEGER DEFAULT 0,
            last_coinflip_timestamp TIMESTAMP NULL,
            last_number_guess_timestamp TIMESTAMP NULL,
            PRIMARY KEY (user_id, guild_id, date)
        )''')
        
        conn.commit()
        conn.close()
    
    def add_nitro_gift(self, gift_link: str, added_by: int) -> bool:
        """Add encrypted nitro gift to database"""
        try:
            encrypted_link = self.fernet.encrypt(gift_link.encode())
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            conn.execute(
                "INSERT INTO nitro_gifts (encrypted_link, added_by) VALUES (?, ?)",
                (encrypted_link, added_by)
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error adding nitro gift: {e}")
            return False
    
    def get_random_unused_gift(self) -> dict:
        """Get a random unused nitro gift"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            cursor = conn.execute(
                "SELECT id, encrypted_link FROM nitro_gifts WHERE is_used = FALSE ORDER BY RANDOM() LIMIT 1"
            )
            result = cursor.fetchone()
            conn.close()
            
            if result:
                gift_id, encrypted_link = result
                decrypted_link = self.fernet.decrypt(encrypted_link).decode()
                return {"id": gift_id, "link": decrypted_link}
            return None
        except Exception as e:
            print(f"Error getting nitro gift: {e}")
            return None
    
    def mark_gift_as_used(self, gift_id: int, claimed_by: int):
        """Mark a gift as used"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            conn.execute(
                "UPDATE nitro_gifts SET is_used = TRUE, claimed_by = ?, claimed_date = CURRENT_TIMESTAMP WHERE id = ?",
                (claimed_by, gift_id)
            )
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error marking gift as used: {e}")
    
    def add_gift_link(self, gift_link: str, added_by: int) -> bool:
        """Add an encrypted Nitro gift link to the database"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            # Encrypt the gift link
            encrypted_link = self.fernet.encrypt(gift_link.encode())
            
            conn.execute(
                "INSERT INTO nitro_gifts (encrypted_link, added_by) VALUES (?, ?)",
                (encrypted_link, added_by)
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error adding gift link: {e}")
            return False
    
    def get_guild_settings(self, guild_id: int) -> dict:
        """Get guild punishment settings"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            cursor = conn.execute(
                "SELECT * FROM guild_punishment_settings WHERE guild_id = ?",
                (guild_id,)
            )
            result = cursor.fetchone()
            conn.close()
            
            if result:
                return {
                    "guild_id": result[0],
                    "punishment_enabled": bool(result[1]),
                    "punishment_type": result[2],
                    "punishment_duration": result[3],
                    "coinflip_cost": result[4],
                    "number_guess_cost": result[5],
                    "number_range_min": result[6],
                    "number_range_max": result[7],
                    "coinflip_daily_limit": result[8] if len(result) > 8 else 1,
                    "number_guess_daily_limit": result[9] if len(result) > 9 else 1,
                    "cooldown_hours": result[10] if len(result) > 10 else 24,
                    "currency": "BTC"  # Default currency for display
                }
            return {
                "guild_id": guild_id,
                "punishment_enabled": False,
                "punishment_type": "ban",
                "punishment_duration": None,
                "coinflip_cost": 0.0025,
                "number_guess_cost": 0.0025,
                "number_range_min": 1,
                "number_range_max": 10,
                "coinflip_daily_limit": 1,
                "number_guess_daily_limit": 1,
                "cooldown_hours": 24,
                "currency": "BTC"  # Default currency for display
            }
        except Exception as e:
            print(f"Error getting guild settings: {e}")
            return {}
    
    def update_guild_settings(self, guild_id: int, updated_by: int = 0, **kwargs) -> bool:
        """Update guild punishment settings with flexible parameters"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            # Get current settings
            current = self.get_guild_settings(guild_id)
            
            # Update with new values
            settings = {
                'punishment_enabled': kwargs.get('punishment_enabled', current.get('punishment_enabled', False)),
                'punishment_type': kwargs.get('punishment_type', current.get('punishment_type', 'ban')),
                'punishment_duration': kwargs.get('punishment_duration', current.get('punishment_duration')),
                'coinflip_cost': kwargs.get('coinflip_cost', current.get('coinflip_cost', 0.0025)),
                'number_guess_cost': kwargs.get('number_guess_cost', current.get('number_guess_cost', 0.0025)),
                'number_range_min': kwargs.get('number_range_min', current.get('number_range_min', 1)),
                'number_range_max': kwargs.get('number_range_max', current.get('number_range_max', 10)),
                'coinflip_daily_limit': kwargs.get('coinflip_daily_limit', current.get('coinflip_daily_limit', 1)),
                'number_guess_daily_limit': kwargs.get('number_guess_daily_limit', current.get('number_guess_daily_limit', 1)),
                'cooldown_hours': kwargs.get('cooldown_hours', current.get('cooldown_hours', 24))
            }
            
            conn.execute(
                '''INSERT OR REPLACE INTO guild_punishment_settings 
                   (guild_id, punishment_enabled, punishment_type, punishment_duration, 
                    coinflip_cost, number_guess_cost, number_range_min, number_range_max,
                    coinflip_daily_limit, number_guess_daily_limit, cooldown_hours, updated_by) 
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (guild_id, settings['punishment_enabled'], settings['punishment_type'],
                 settings['punishment_duration'], settings['coinflip_cost'],
                 settings['number_guess_cost'], settings['number_range_min'],
                 settings['number_range_max'], settings['coinflip_daily_limit'],
                 settings['number_guess_daily_limit'], settings['cooldown_hours'], updated_by)
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error updating guild settings: {e}")
            return False
    
    def record_gambling_attempt(self, user_id: int, guild_id: int, game_type: str, 
                               bet_amount: float, currency: str, user_choice: str, 
                               winning_choice: str, won: bool, gift_claimed: int = None) -> int:
        """Record gambling attempt in history"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            cursor = conn.execute(
                '''INSERT INTO nitro_gambling_history 
                   (user_id, guild_id, game_type, bet_amount, currency, user_choice, 
                    winning_choice, won, gift_claimed) 
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (user_id, guild_id, game_type, bet_amount, currency, user_choice, 
                 winning_choice, won, gift_claimed)
            )
            record_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return record_id
        except Exception as e:
            print(f"Error recording gambling attempt: {e}")
            return None
    
    def get_crypto_prices(self) -> dict:
        """Get current cryptocurrency prices in USD and EUR"""
        try:
            response = requests.get(
                "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum&vs_currencies=usd,eur",
                timeout=10
            )
            if response.status_code == 200:
                return response.json()
            return {}
        except Exception as e:
            print(f"Error fetching crypto prices: {e}")
            return {}
    
    def calculate_usd_eur_value(self, amount: float, currency: str) -> dict:
        """Calculate USD and EUR value of cryptocurrency amount"""
        prices = self.get_crypto_prices()
        
        if currency.upper() == "BTC" and "bitcoin" in prices:
            btc_usd = prices["bitcoin"]["usd"]
            btc_eur = prices["bitcoin"]["eur"]
            return {
                "usd": amount * btc_usd,
                "eur": amount * btc_eur
            }
        elif currency.upper() == "ETH" and "ethereum" in prices:
            eth_usd = prices["ethereum"]["usd"]
            eth_eur = prices["ethereum"]["eur"]
            return {
                "usd": amount * eth_usd,
                "eur": amount * eth_eur
            }
        return {"usd": 0, "eur": 0}
    
    async def apply_punishment(self, guild: discord.Guild, user: discord.Member, punishment_type: str, duration: int = None):
        """Apply punishment to user for losing"""
        try:
            if punishment_type == "ban":
                await user.ban(reason="Lost Nitro gambling challenge")
                return True
            elif punishment_type == "kick":
                await user.kick(reason="Lost Nitro gambling challenge")
                return True
            elif punishment_type == "timeout" and duration:
                await user.timeout(discord.utils.utcnow() + discord.timedelta(minutes=duration), 
                                 reason="Lost Nitro gambling challenge")
                return True
            return False
        except Exception as e:
            print(f"Error applying punishment: {e}")
            return False
    
    async def send_lifecycle_event(self, guild_id: int, embed: discord.Embed):
        """Send lifecycle event to configured channel"""
        try:
            if not self.guild_config_db or not self.bot:
                return
            
            lifecycle_channel_id = self.guild_config_db.get_lifecycle_channel_id(guild_id)
            if not lifecycle_channel_id:
                return
            
            channel = self.bot.get_channel(lifecycle_channel_id)
            if channel:
                await channel.send(embed=embed)
        except Exception as e:
            print(f"Error sending lifecycle event: {e}")
    
    def get_gift_count(self) -> int:
        """Get count of unused gifts"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            cursor = conn.execute("SELECT COUNT(*) FROM nitro_gifts WHERE is_used = FALSE")
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except Exception:
            return 0
    
    def get_gambling_stats(self, guild_id: int = None) -> dict:
        """Get gambling statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            where_clause = "WHERE guild_id = ?" if guild_id else ""
            params = (guild_id,) if guild_id else ()
            
            # Total games
            cursor = conn.execute(f"SELECT COUNT(*) FROM nitro_gambling_history {where_clause}", params)
            total_games = cursor.fetchone()[0]
            
            # Wins
            cursor = conn.execute(f"SELECT COUNT(*) FROM nitro_gambling_history {where_clause} {'AND' if guild_id else 'WHERE'} won = TRUE", params)
            total_wins = cursor.fetchone()[0]
            
            # Gifts claimed
            cursor = conn.execute(f"SELECT COUNT(*) FROM nitro_gambling_history {where_clause} {'AND' if guild_id else 'WHERE'} gift_claimed IS NOT NULL", params)
            gifts_claimed = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                "total_games": total_games,
                "total_wins": total_wins,
                "total_losses": total_games - total_wins,
                "gifts_claimed": gifts_claimed,
                "win_rate": (total_wins / total_games * 100) if total_games > 0 else 0
            }
        except Exception as e:
            print(f"Error getting gambling stats: {e}")
            return {"total_games": 0, "total_wins": 0, "total_losses": 0, "gifts_claimed": 0, "win_rate": 0}
    
    def check_daily_limit(self, user_id: int, guild_id: int, game_type: str) -> dict:
        """Check if user can play based on 24-hour cooldown with guild-configurable settings"""
        try:
            from datetime import datetime, timedelta
            import time
            
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            # Get guild settings for cooldown configuration
            guild_settings = self.get_guild_settings(guild_id)
            cooldown_hours = guild_settings.get('cooldown_hours', 24)
            
            if game_type == "coinflip":
                max_attempts = guild_settings.get('coinflip_daily_limit', 1)
            elif game_type == "number_guess":
                max_attempts = guild_settings.get('number_guess_daily_limit', 1)
            else:
                conn.close()
                return {"can_play": False, "error": "Invalid game type"}
            
            current_timestamp = time.time()
            current_date = datetime.now().strftime('%Y-%m-%d')
            
            # Get user's cooldown record
            cursor = conn.execute(
                '''SELECT coinflip_attempts, number_guess_attempts, 
                          last_coinflip_timestamp, last_number_guess_timestamp 
                   FROM nitro_daily_limits 
                   WHERE user_id = ? AND guild_id = ? AND date = ?''',
                (user_id, guild_id, current_date)
            )
            
            result = cursor.fetchone()
            
            if not result:
                # Create new record for today
                conn.execute(
                    '''INSERT INTO nitro_daily_limits 
                       (user_id, guild_id, date, coinflip_attempts, number_guess_attempts) 
                       VALUES (?, ?, ?, 0, 0)''',
                    (user_id, guild_id, current_date)
                )
                conn.commit()
                conn.close()
                return {
                    "can_play": True,
                    "attempts_today": 0,
                    "max_attempts": max_attempts,
                    "reset_time": f"{cooldown_hours} hours",
                    "last_attempt": None
                }
            
            coinflip_attempts, number_guess_attempts, last_coinflip, last_number_guess = result
            
            # Check specific game type limits and cooldown
            if game_type == "coinflip":
                attempts_today = coinflip_attempts or 0
                last_attempt_timestamp = last_coinflip
            else:  # number_guess
                attempts_today = number_guess_attempts or 0
                last_attempt_timestamp = last_number_guess
            
            # Check if user has reached max attempts
            if attempts_today >= max_attempts and last_attempt_timestamp:
                # Check if cooldown period has passed
                cooldown_seconds = cooldown_hours * 3600
                time_since_last = current_timestamp - float(last_attempt_timestamp)
                
                if time_since_last < cooldown_seconds:
                    # Still in cooldown
                    remaining_seconds = cooldown_seconds - time_since_last
                    remaining_hours = int(remaining_seconds // 3600)
                    remaining_minutes = int((remaining_seconds % 3600) // 60)
                    
                    if remaining_hours > 0:
                        reset_time = f"{remaining_hours} hours {remaining_minutes} minutes"
                    else:
                        reset_time = f"{remaining_minutes} minutes"
                    
                    conn.close()
                    return {
                        "can_play": False,
                        "attempts_today": attempts_today,
                        "max_attempts": max_attempts,
                        "reset_time": reset_time,
                        "last_attempt": last_attempt_timestamp,
                        "cooldown_active": True
                    }
                else:
                    # Cooldown has expired, reset attempts for new period
                    if game_type == "coinflip":
                        conn.execute(
                            '''UPDATE nitro_daily_limits 
                               SET coinflip_attempts = 0, last_coinflip_timestamp = NULL
                               WHERE user_id = ? AND guild_id = ? AND date = ?''',
                            (user_id, guild_id, current_date)
                        )
                    else:
                        conn.execute(
                            '''UPDATE nitro_daily_limits 
                               SET number_guess_attempts = 0, last_number_guess_timestamp = NULL
                               WHERE user_id = ? AND guild_id = ? AND date = ?''',
                            (user_id, guild_id, current_date)
                        )
                    conn.commit()
                    attempts_today = 0
            
            can_play = attempts_today < max_attempts
            
            conn.close()
            
            return {
                "can_play": can_play,
                "attempts_today": attempts_today,
                "max_attempts": max_attempts,
                "reset_time": f"{cooldown_hours} hours after last attempt",
                "last_attempt": last_attempt_timestamp,
                "cooldown_active": False
            }
            
        except Exception as e:
            print(f"Error checking daily limit: {e}")
            return {"can_play": True, "attempts_today": 0, "max_attempts": 1, "reset_time": "Unknown"}
    
    def record_daily_attempt(self, user_id: int, guild_id: int, game_type: str):
        """Record a daily gambling attempt"""
        try:
            from datetime import datetime
            import time
            
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA busy_timeout=30000")
            
            current_date = datetime.now().strftime('%Y-%m-%d')
            current_timestamp = time.time()
            
            # Update or insert the daily record
            if game_type == "coinflip":
                conn.execute('''
                    INSERT OR REPLACE INTO nitro_daily_limits 
                    (user_id, guild_id, date, coinflip_attempts, number_guess_attempts, 
                     last_coinflip_timestamp, last_number_guess_timestamp)
                    VALUES (?, ?, ?, 
                           COALESCE((SELECT coinflip_attempts FROM nitro_daily_limits 
                                    WHERE user_id = ? AND guild_id = ? AND date = ?), 0) + 1,
                           COALESCE((SELECT number_guess_attempts FROM nitro_daily_limits 
                                    WHERE user_id = ? AND guild_id = ? AND date = ?), 0),
                           ?, 
                           COALESCE((SELECT last_number_guess_timestamp FROM nitro_daily_limits 
                                    WHERE user_id = ? AND guild_id = ? AND date = ?), NULL))
                ''', (user_id, guild_id, current_date, user_id, guild_id, current_date,
                      user_id, guild_id, current_date, current_timestamp,
                      user_id, guild_id, current_date))
            else:  # number_guess
                conn.execute('''
                    INSERT OR REPLACE INTO nitro_daily_limits 
                    (user_id, guild_id, date, coinflip_attempts, number_guess_attempts, 
                     last_coinflip_timestamp, last_number_guess_timestamp)
                    VALUES (?, ?, ?, 
                           COALESCE((SELECT coinflip_attempts FROM nitro_daily_limits 
                                    WHERE user_id = ? AND guild_id = ? AND date = ?), 0),
                           COALESCE((SELECT number_guess_attempts FROM nitro_daily_limits 
                                    WHERE user_id = ? AND guild_id = ? AND date = ?), 0) + 1,
                           COALESCE((SELECT last_coinflip_timestamp FROM nitro_daily_limits 
                                    WHERE user_id = ? AND guild_id = ? AND date = ?), NULL),
                           ?)
                ''', (user_id, guild_id, current_date, user_id, guild_id, current_date,
                      user_id, guild_id, current_date, user_id, guild_id, current_date,
                      current_timestamp))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Error recording daily attempt: {e}")
    
    def _get_reset_time(self) -> str:
        """Get the next reset time (midnight UTC)"""
        from datetime import datetime, timedelta
        tomorrow = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
        return tomorrow.strftime('%Y-%m-%d %H:%M:%S UTC')
    
    def get_daily_stats(self, user_id: int, guild_id: int) -> dict:
        """Get daily gambling statistics for a user"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            today = datetime.now().strftime('%Y-%m-%d')
            now = datetime.now().isoformat()
            
            # Check if record exists for today
            cursor = conn.execute("""
                SELECT coinflip_attempts, number_guess_attempts 
                FROM nitro_daily_limits 
                WHERE user_id = ? AND guild_id = ? AND date = ?
            """, (user_id, guild_id, today))
            
            row = cursor.fetchone()
            
            if row:
                # Update existing record
                coinflip_attempts, number_guess_attempts = row
                
                if game_type == "coinflip":
                    conn.execute("""
                        UPDATE nitro_daily_limits 
                        SET coinflip_attempts = ?, last_coinflip_timestamp = ?
                        WHERE user_id = ? AND guild_id = ? AND date = ?
                    """, (coinflip_attempts + 1, now, user_id, guild_id, today))
                else:  # number_guess
                    conn.execute("""
                        UPDATE nitro_daily_limits 
                        SET number_guess_attempts = ?, last_number_guess_timestamp = ?
                        WHERE user_id = ? AND guild_id = ? AND date = ?
                    """, (number_guess_attempts + 1, now, user_id, guild_id, today))
            else:
                # Create new record
                if game_type == "coinflip":
                    conn.execute("""
                        INSERT INTO nitro_daily_limits 
                        (user_id, guild_id, date, coinflip_attempts, last_coinflip_timestamp)
                        VALUES (?, ?, ?, 1, ?)
                    """, (user_id, guild_id, today, now))
                else:  # number_guess
                    conn.execute("""
                        INSERT INTO nitro_daily_limits 
                        (user_id, guild_id, date, number_guess_attempts, last_number_guess_timestamp)
                        VALUES (?, ?, ?, 1, ?)
                    """, (user_id, guild_id, today, now))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            print(f"Error recording daily attempt: {e}")
            return False
    
    def _get_reset_time(self) -> str:
        """Get the next reset time (midnight UTC)"""
        from datetime import datetime, timedelta
        tomorrow = datetime.now() + timedelta(days=1)
        reset_time = tomorrow.replace(hour=0, minute=0, second=0, microsecond=0)
        return reset_time.strftime('%Y-%m-%d %H:%M:%S UTC')
    
    def get_daily_stats(self, user_id: int, guild_id: int) -> dict:
        """Get daily gambling statistics for a user"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            today = datetime.now().strftime('%Y-%m-%d')
            
            cursor = conn.execute("""
                SELECT coinflip_attempts, number_guess_attempts,
                       last_coinflip_timestamp, last_number_guess_timestamp
                FROM nitro_daily_limits 
                WHERE user_id = ? AND guild_id = ? AND date = ?
            """, (user_id, guild_id, today))
            
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return {
                    "coinflip_attempts": 0,
                    "number_guess_attempts": 0,
                    "total_attempts": 0,
                    "last_coinflip": None,
                    "last_number_guess": None,
                    "reset_time": self._get_reset_time()
                }
            
            coinflip_attempts, number_guess_attempts, last_coinflip, last_number_guess = row
            
            return {
                "coinflip_attempts": coinflip_attempts,
                "number_guess_attempts": number_guess_attempts,
                "total_attempts": coinflip_attempts + number_guess_attempts,
                "last_coinflip": last_coinflip,
                "last_number_guess": last_number_guess,
                "reset_time": self._get_reset_time()
            }
            
        except Exception as e:
            print(f"Error getting daily stats: {e}")
            return {
                "coinflip_attempts": 0,
                "number_guess_attempts": 0,
                "total_attempts": 0,
                "last_coinflip": None,
                "last_number_guess": None,
                "reset_time": None
            }