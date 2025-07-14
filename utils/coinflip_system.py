import sqlite3
from .currency_config import CurrencyConfig
import asyncio
import random
import logging
import discord
from datetime import datetime, timezone
from typing import Optional, Dict, List, Tuple

logger = logging.getLogger(__name__)

class CoinflipSystem:
    def __init__(self, db_path: str = "coinflip.db"):
        self.db_path = db_path
        self.bot = None
        self.guild_config_db = None
        self.casino_system = None
        self.fake_currency_system = None
        self.init_database()
    
    def init_database(self):
        """Initialize the coinflip database"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            # Coinflip challenges table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS coinflip_challenges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    challenger_id INTEGER NOT NULL,
                    challenged_id INTEGER,
                    guild_id INTEGER NOT NULL,
                    amount REAL NOT NULL,
                    currency TEXT NOT NULL,
                    mode TEXT NOT NULL DEFAULT 'fake',
                    status TEXT NOT NULL DEFAULT 'pending',
                    challenger_choice TEXT,
                    challenged_choice TEXT,
                    result TEXT,
                    winner_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP,
                    completed_at TIMESTAMP
                )
            """)
            
            # Coinflip history table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS coinflip_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    challenge_id INTEGER NOT NULL,
                    challenger_id INTEGER NOT NULL,
                    challenged_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    amount REAL NOT NULL,
                    currency TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    challenger_choice TEXT NOT NULL,
                    challenged_choice TEXT NOT NULL,
                    coin_result TEXT NOT NULL,
                    winner_id INTEGER NOT NULL,
                    loser_id INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            conn.close()
            logger.info("Coinflip database initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing coinflip database: {e}")
    
    def create_challenge(self, challenger_id: int, guild_id: int, amount: float, 
                        currency: str, mode: str = 'fake') -> int:
        """Create a new coinflip challenge"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            # Set expiration time (5 minutes from now)
            expires_at = datetime.now().timestamp() + 300
            
            cursor = conn.execute("""
                INSERT INTO coinflip_challenges 
                (challenger_id, guild_id, amount, currency, mode, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (challenger_id, guild_id, amount, currency, mode, expires_at))
            
            challenge_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            return challenge_id
            
        except Exception as e:
            logger.error(f"Error creating coinflip challenge: {e}")
            return None
    
    def accept_challenge(self, challenge_id: int, challenged_id: int) -> bool:
        """Accept a coinflip challenge"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            # Check if challenge exists and is pending
            cursor = conn.execute("""
                SELECT challenger_id, amount, currency, mode, expires_at
                FROM coinflip_challenges 
                WHERE id = ? AND status = 'pending' AND challenged_id IS NULL
            """, (challenge_id,))
            
            result = cursor.fetchone()
            if not result:
                conn.close()
                return False
            
            challenger_id, amount, currency, mode, expires_at = result
            
            # Check if challenge hasn't expired
            if datetime.now().timestamp() > expires_at:
                conn.close()
                return False
            
            # Can't challenge yourself
            if challenger_id == challenged_id:
                conn.close()
                return False
            
            # Update challenge with challenged user
            conn.execute("""
                UPDATE coinflip_challenges 
                SET challenged_id = ?, status = 'accepted'
                WHERE id = ?
            """, (challenged_id, challenge_id))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Error accepting coinflip challenge: {e}")
            return False
    
    def set_choice(self, challenge_id: int, user_id: int, choice: str) -> bool:
        """Set user's choice (heads or tails)"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            # Get challenge info
            cursor = conn.execute("""
                SELECT challenger_id, challenged_id, status, challenger_choice, challenged_choice
                FROM coinflip_challenges 
                WHERE id = ?
            """, (challenge_id,))
            
            result = cursor.fetchone()
            if not result:
                conn.close()
                return False
            
            challenger_id, challenged_id, status, challenger_choice, challenged_choice = result
            
            if status != 'accepted':
                conn.close()
                return False
            
            # Set choice based on user role
            if user_id == challenger_id:
                conn.execute("""
                    UPDATE coinflip_challenges 
                    SET challenger_choice = ?
                    WHERE id = ?
                """, (choice, challenge_id))
            elif user_id == challenged_id:
                conn.execute("""
                    UPDATE coinflip_challenges 
                    SET challenged_choice = ?
                    WHERE id = ?
                """, (choice, challenge_id))
            else:
                conn.close()
                return False
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Error setting coinflip choice: {e}")
            return False
    
    def execute_flip(self, challenge_id: int, actual_transfer_amount: float = None) -> Optional[Dict]:
        """Execute the coinflip and determine winner with balance transfer"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            # Get challenge info
            cursor = conn.execute("""
                SELECT challenger_id, challenged_id, amount, currency, mode, guild_id,
                       challenger_choice, challenged_choice, status
                FROM coinflip_challenges 
                WHERE id = ?
            """, (challenge_id,))
            
            result = cursor.fetchone()
            if not result:
                conn.close()
                return None
            
            (challenger_id, challenged_id, amount, currency, mode, guild_id,
             challenger_choice, challenged_choice, status) = result
            
            if status != 'accepted' or not challenger_choice or not challenged_choice:
                conn.close()
                return None
            
            # Flip the coin
            coin_result = random.choice(['heads', 'tails'])
            
            # Determine winner
            if challenger_choice.lower() == coin_result:
                winner_id = challenger_id
                loser_id = challenged_id
            else:
                winner_id = challenged_id
                loser_id = challenger_id
            
            # Use the actual transfer amount provided (calculated in the view)
            if actual_transfer_amount:
                transfer_amount = actual_transfer_amount
            else:
                # For regular challenges, double the amount
                transfer_amount = amount * 2 if amount > 0 else 0
            
            # Update challenge status
            conn.execute("""
                UPDATE coinflip_challenges 
                SET status = 'completed', result = ?, winner_id = ?, completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (coin_result, winner_id, challenge_id))
            
            # Add to history with actual transfer amount
            conn.execute("""
                INSERT INTO coinflip_history 
                (challenge_id, challenger_id, challenged_id, guild_id, amount, currency, mode,
                 challenger_choice, challenged_choice, coin_result, winner_id, loser_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (challenge_id, challenger_id, challenged_id, guild_id, transfer_amount, currency, mode,
                  challenger_choice, challenged_choice, coin_result, winner_id, loser_id))
            
            conn.commit()
            conn.close()
            
            # Perform actual balance transfer
            if transfer_amount > 0:
                if mode == 'real':
                    # Real cryptocurrency transfer
                    if self.casino_system:
                        # Deduct from loser
                        loser_balance = self.casino_system.get_balance(loser_id).get(currency, 0)
                        self.casino_system.subtract_balance(loser_id, min(loser_balance, transfer_amount/2), currency)
                        
                        # Add to winner  
                        challenger_balance = self.casino_system.get_balance(challenger_id).get(currency, 0) if challenger_id != winner_id else 0
                        challenged_balance = self.casino_system.get_balance(challenged_id).get(currency, 0) if challenged_id != winner_id else 0
                        total_to_transfer = challenger_balance + challenged_balance
                        self.casino_system.add_balance(winner_id, total_to_transfer, currency)
                        
                        # Zero out loser's balance for versus mode
                        if amount < 0.001:  # Versus mode
                            self.casino_system.subtract_balance(loser_id, loser_balance, currency)
                else:
                    # Fake currency transfer
                    if self.fake_currency_system:
                        # Get current balances
                        challenger_balance = self.fake_currency_system.get_balance(challenger_id, guild_id)
                        challenged_balance = self.fake_currency_system.get_balance(challenged_id, guild_id)
                        
                        # For versus mode, winner takes all
                        if amount < 0.001:  # Versus mode
                            total_balance = challenger_balance + challenged_balance
                            
                            # Get individual balances for proper transfer
                            challenger_wallet = self.fake_currency_system.get_fake_wallet(challenger_id, guild_id)
                            challenged_wallet = self.fake_currency_system.get_fake_wallet(challenged_id, guild_id)
                            
                            # Zero both balances by subtracting their actual amounts
                            if challenger_wallet['configured currency'] > 0:
                                self.fake_currency_system.subtract_balance(challenger_id, guild_id, "btc", challenger_wallet['fake_btc'], "Coinflip versus loss")
                            if challenger_wallet['fake_eth'] > 0:
                                self.fake_currency_system.subtract_balance(challenger_id, guild_id, "eth", challenger_wallet['fake_eth'], "Coinflip versus loss")
                            if challenged_wallet['fake_btc'] > 0:
                                self.fake_currency_system.subtract_balance(challenged_id, guild_id, "btc", challenged_wallet['fake_btc'], "Coinflip versus loss")
                            if challenged_wallet['fake_eth'] > 0:
                                self.fake_currency_system.subtract_balance(challenged_id, guild_id, "eth", challenged_wallet['fake_eth'], "Coinflip versus loss")
                            
                            # Give total to winner as BTC (simpler)
                            self.fake_currency_system.add_balance(winner_id, guild_id, "btc", total_balance, "Coinflip versus win")
                        else:
                            # Regular mode - loser pays winner the amount (use BTC)
                            self.fake_currency_system.subtract_balance(loser_id, guild_id, "btc", amount, "Coinflip loss")
                            self.fake_currency_system.add_balance(winner_id, guild_id, "btc", amount, "Coinflip win")
            
            return {
                'challenge_id': challenge_id,
                'challenger_id': challenger_id,
                'challenged_id': challenged_id,
                'amount': transfer_amount,  # Use actual transfer amount instead of original amount
                'currency': currency,
                'mode': mode,
                'challenger_choice': challenger_choice,
                'challenged_choice': challenged_choice,
                'coin_result': coin_result,
                'winner_id': winner_id,
                'loser_id': loser_id
            }
            
        except Exception as e:
            logger.error(f"Error executing coinflip: {e}")
            return None
    
    def get_challenge(self, challenge_id: int) -> Optional[Dict]:
        """Get challenge information"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            cursor = conn.execute("""
                SELECT challenger_id, challenged_id, guild_id, amount, currency, mode,
                       status, challenger_choice, challenged_choice, result, winner_id,
                       created_at, expires_at, completed_at
                FROM coinflip_challenges 
                WHERE id = ?
            """, (challenge_id,))
            
            result = cursor.fetchone()
            conn.close()
            
            if result:
                return {
                    'id': challenge_id,
                    'challenger_id': result[0],
                    'challenged_id': result[1],
                    'guild_id': result[2],
                    'amount': result[3],
                    'currency': result[4],
                    'mode': result[5],
                    'status': result[6],
                    'challenger_choice': result[7],
                    'challenged_choice': result[8],
                    'result': result[9],
                    'winner_id': result[10],
                    'created_at': result[11],
                    'expires_at': result[12],
                    'completed_at': result[13]
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting coinflip challenge: {e}")
            return None
    
    def cancel_challenge(self, challenge_id: int, user_id: int) -> bool:
        """Cancel a pending challenge"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            # Only challenger can cancel pending challenges
            cursor = conn.execute("""
                SELECT challenger_id FROM coinflip_challenges 
                WHERE id = ? AND status = 'pending' AND challenger_id = ?
            """, (challenge_id, user_id))
            
            if cursor.fetchone():
                conn.execute("""
                    UPDATE coinflip_challenges 
                    SET status = 'cancelled'
                    WHERE id = ?
                """, (challenge_id,))
                
                conn.commit()
                conn.close()
                return True
            
            conn.close()
            return False
            
        except Exception as e:
            logger.error(f"Error cancelling coinflip challenge: {e}")
            return False
    
    def expire_challenge(self, challenge_id: int) -> bool:
        """Mark a challenge as expired"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            # Update challenge status to expired
            cursor = conn.execute("""
                UPDATE coinflip_challenges 
                SET status = 'expired'
                WHERE id = ? AND status = 'pending'
            """, (challenge_id,))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            return success
            
        except Exception as e:
            logger.error(f"Error expiring coinflip challenge: {e}")
            return False
    
    def get_user_stats(self, user_id: int, mode: str = None) -> Dict:
        """Get user's coinflip statistics"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            where_clause = "WHERE (challenger_id = ? OR challenged_id = ?)"
            params = [user_id, user_id]
            
            if mode:
                where_clause += " AND mode = ?"
                params.append(mode)
            
            # Get wins
            cursor = conn.execute(f"""
                SELECT COUNT(*), COALESCE(SUM(amount), 0)
                FROM coinflip_history 
                {where_clause} AND winner_id = ?
            """, params + [user_id])
            
            wins, total_won = cursor.fetchone()
            
            # Get losses
            cursor = conn.execute(f"""
                SELECT COUNT(*), COALESCE(SUM(amount), 0)
                FROM coinflip_history 
                {where_clause} AND loser_id = ?
            """, params + [user_id])
            
            losses, total_lost = cursor.fetchone()
            
            conn.close()
            
            return {
                'wins': wins or 0,
                'losses': losses or 0,
                'total_games': (wins or 0) + (losses or 0),
                'total_won': total_won or 0,
                'total_lost': total_lost or 0,
                'net_profit': (total_won or 0) - (total_lost or 0),
                'win_rate': (wins / ((wins or 0) + (losses or 0))) * 100 if (wins or 0) + (losses or 0) > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Error getting coinflip stats: {e}")
            return {
                'wins': 0, 'losses': 0, 'total_games': 0,
                'total_won': 0, 'total_lost': 0, 'net_profit': 0, 'win_rate': 0
            }
    
    def cleanup_expired_challenges(self):
        """Clean up expired challenges"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")
            
            current_time = datetime.now().timestamp()
            
            conn.execute("""
                UPDATE coinflip_challenges 
                SET status = 'expired'
                WHERE status = 'pending' AND expires_at < ?
            """, (current_time,))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error cleaning up expired challenges: {e}")
    
    async def _send_coinflip_lifecycle_event(self, challenger_id: int, challenged_id: int, guild_id: int, 
                                           amount: float, currency: str, mode: str, result: str, 
                                           winner_id: int, description: str):
        """Send coinflip lifecycle event to configured lifecycle channels"""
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
                challenger = self.bot.get_user(challenger_id) or await self.bot.fetch_user(challenger_id)
                challenger_name = challenger.display_name if challenger else f"User{challenger_id}"
            except:
                challenger_name = f"User{challenger_id}"
                
            try:
                challenged = self.bot.get_user(challenged_id) or await self.bot.fetch_user(challenged_id)
                challenged_name = challenged.display_name if challenged else f"User{challenged_id}"
            except:
                challenged_name = f"User{challenged_id}"
                
            try:
                winner = self.bot.get_user(winner_id) or await self.bot.fetch_user(winner_id)
                winner_name = winner.display_name if winner else f"User{winner_id}"
            except:
                winner_name = f"User{winner_id}"
            
            # Determine colors and emojis based on mode
            if mode == "real":
                emoji = "🪙" if winner_id == challenger_id else "💰"
                color = 0x00ff00 if winner_id == challenger_id else 0xff0000  # Green for win, red for loss
                mode_text = "Real Money"
            else:
                emoji = "🎭" if winner_id == challenger_id else "📚"
                color = 0x00ff88 if winner_id == challenger_id else 0xff6600  # Different colors for fake
                mode_text = "Practice/Fake Money"
            
            embed = discord.Embed(
                title=f"{emoji} Coinflip Game Completed",
                description=f"**{winner_name}** won the coinflip!",
                color=color,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Add cryptocurrency thumbnail
            if currency.lower() == 'btc':
                embed.set_thumbnail(url="https://cryptologos.cc/logos/bitcoin-btc-logo.png")
            elif currency.lower() == 'eth':
                embed.set_thumbnail(url="https://cryptologos.cc/logos/ethereum-eth-logo.png")
            
            embed.add_field(
                name="Challenger",
                value=challenger_name,
                inline=True
            )
            
            embed.add_field(
                name="Challenged",
                value=challenged_name,
                inline=True
            )
            
            embed.add_field(
                name="Winner",
                value=winner_name,
                inline=True
            )
            
            embed.add_field(
                name="Amount",
                value=f"{amount:.6f} {currency.upper()}",
                inline=True
            )
            
            embed.add_field(
                name="Result",
                value=result.title(),
                inline=True
            )
            
            embed.add_field(
                name="Mode",
                value=mode_text,
                inline=True
            )
            
            embed.add_field(
                name="Challenger ID",
                value=f"`{challenger_id}`",
                inline=True
            )
            
            embed.add_field(
                name="Challenged ID",
                value=f"`{challenged_id}`",
                inline=True
            )
            
            embed.add_field(
                name="Guild ID",
                value=f"`{guild_id}`",
                inline=True
            )
            
            embed.set_footer(text=f"Coinflip System - {mode_text}")
            
            await channel.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error sending coinflip lifecycle event: {e}")