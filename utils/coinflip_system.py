import sqlite3
import asyncio
import random
import logging
from datetime import datetime
from typing import Optional, Dict, List, Tuple

logger = logging.getLogger(__name__)

class CoinflipSystem:
    def __init__(self, db_path: str = "coinflip.db"):
        self.db_path = db_path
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
    
    def execute_flip(self, challenge_id: int) -> Optional[Dict]:
        """Execute the coinflip and determine winner"""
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
            
            # Update challenge status
            conn.execute("""
                UPDATE coinflip_challenges 
                SET status = 'completed', result = ?, winner_id = ?, completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (coin_result, winner_id, challenge_id))
            
            # Add to history
            conn.execute("""
                INSERT INTO coinflip_history 
                (challenge_id, challenger_id, challenged_id, guild_id, amount, currency, mode,
                 challenger_choice, challenged_choice, coin_result, winner_id, loser_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (challenge_id, challenger_id, challenged_id, guild_id, amount, currency, mode,
                  challenger_choice, challenged_choice, coin_result, winner_id, loser_id))
            
            conn.commit()
            conn.close()
            
            return {
                'challenge_id': challenge_id,
                'challenger_id': challenger_id,
                'challenged_id': challenged_id,
                'amount': amount,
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