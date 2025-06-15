"""
Crypto Gift Drop System
Allows dropping cryptocurrency gifts in channels for users to claim
"""

import sqlite3
import discord
import asyncio
import random
import string
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class CryptoGiftDropSystem:
    """System for managing cryptocurrency gift drops in Discord channels"""
    
    def __init__(self):
        self.db_path = "crypto_gift_drops.db"
        self.init_database()
    
    def init_database(self):
        """Initialize gift drops database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create gift drops table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS gift_drops (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    drop_id TEXT UNIQUE NOT NULL,
                    creator_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    channel_id INTEGER NOT NULL,
                    message_id INTEGER,
                    currency TEXT NOT NULL,
                    amount REAL NOT NULL,
                    max_claims INTEGER NOT NULL,
                    current_claims INTEGER DEFAULT 0,
                    expires_at TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    is_active BOOLEAN DEFAULT TRUE,
                    claim_message TEXT,
                    drop_type TEXT DEFAULT 'first_come'
                )
            ''')
            
            # Create gift claims table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS gift_claims (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    drop_id TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    claimed_at TEXT NOT NULL,
                    amount_claimed REAL NOT NULL,
                    currency TEXT NOT NULL,
                    processed BOOLEAN DEFAULT FALSE,
                    FOREIGN KEY (drop_id) REFERENCES gift_drops (drop_id)
                )
            ''')
            
            # Create indexes for performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_drop_id ON gift_drops(drop_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_active_drops ON gift_drops(is_active, expires_at)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_claims_drop ON gift_claims(drop_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_claims_user ON gift_claims(user_id)')
            
            conn.commit()
            conn.close()
            logger.info("Crypto gift drops database initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing gift drops database: {e}")
            raise
    
    def generate_drop_id(self) -> str:
        """Generate unique drop ID"""
        return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    
    def create_gift_drop(self, creator_id: int, guild_id: int, channel_id: int, 
                        currency: str, amount: float, max_claims: int, 
                        duration_minutes: int = 60, claim_message: str = None,
                        drop_type: str = "first_come") -> str:
        """Create a new gift drop"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            drop_id = self.generate_drop_id()
            expires_at = (datetime.now(timezone.utc) + timedelta(minutes=duration_minutes)).isoformat()
            created_at = datetime.now(timezone.utc).isoformat()
            
            cursor.execute('''
                INSERT INTO gift_drops 
                (drop_id, creator_id, guild_id, channel_id, currency, amount, 
                 max_claims, expires_at, created_at, claim_message, drop_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (drop_id, creator_id, guild_id, channel_id, currency, amount,
                  max_claims, expires_at, created_at, claim_message, drop_type))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Created gift drop {drop_id} by user {creator_id}")
            return drop_id
            
        except Exception as e:
            logger.error(f"Error creating gift drop: {e}")
            raise
    
    def get_gift_drop(self, drop_id: str) -> Optional[Dict]:
        """Get gift drop information"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM gift_drops WHERE drop_id = ? AND is_active = TRUE
            ''', (drop_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                columns = [desc[0] for desc in cursor.description]
                return dict(zip(columns, row))
            return None
            
        except Exception as e:
            logger.error(f"Error getting gift drop {drop_id}: {e}")
            return None
    
    def claim_gift(self, drop_id: str, user_id: int) -> Tuple[bool, str, float]:
        """
        Claim a gift from a drop
        Returns: (success, message, amount_claimed)
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get drop info
            cursor.execute('''
                SELECT * FROM gift_drops 
                WHERE drop_id = ? AND is_active = TRUE
            ''', (drop_id,))
            
            drop_row = cursor.fetchone()
            if not drop_row:
                conn.close()
                return False, "Gift drop not found or expired", 0.0
            
            # Map row to dictionary
            columns = ['id', 'drop_id', 'creator_id', 'guild_id', 'channel_id', 
                      'message_id', 'currency', 'amount', 'max_claims', 'current_claims',
                      'expires_at', 'created_at', 'is_active', 'claim_message', 'drop_type']
            drop = dict(zip(columns, drop_row))
            
            # Check if expired
            expires_at = datetime.fromisoformat(drop['expires_at'])
            if datetime.now(timezone.utc) > expires_at:
                cursor.execute('UPDATE gift_drops SET is_active = FALSE WHERE drop_id = ?', (drop_id,))
                conn.commit()
                conn.close()
                return False, "This gift drop has expired", 0.0
            
            # Check if user already claimed
            cursor.execute('''
                SELECT COUNT(*) FROM gift_claims 
                WHERE drop_id = ? AND user_id = ?
            ''', (drop_id, user_id))
            
            if cursor.fetchone()[0] > 0:
                conn.close()
                return False, "You have already claimed from this gift drop", 0.0
            
            # Check if drop is full
            if drop['current_claims'] >= drop['max_claims']:
                cursor.execute('UPDATE gift_drops SET is_active = FALSE WHERE drop_id = ?', (drop_id,))
                conn.commit()
                conn.close()
                return False, "This gift drop has been fully claimed", 0.0
            
            # Calculate claim amount based on drop type
            if drop['drop_type'] == 'first_come':
                # Equal distribution among max claims
                claim_amount = drop['amount'] / drop['max_claims']
            elif drop['drop_type'] == 'random':
                # Random amount between 10% and remaining amount
                remaining_claims = drop['max_claims'] - drop['current_claims']
                remaining_amount = drop['amount'] - (drop['current_claims'] * (drop['amount'] / drop['max_claims']))
                min_amount = drop['amount'] * 0.1
                max_amount = min(remaining_amount * 0.8, drop['amount'] * 0.5)
                claim_amount = random.uniform(min_amount, max_amount)
            else:
                claim_amount = drop['amount'] / drop['max_claims']
            
            # Record the claim
            claimed_at = datetime.now(timezone.utc).isoformat()
            cursor.execute('''
                INSERT INTO gift_claims 
                (drop_id, user_id, claimed_at, amount_claimed, currency)
                VALUES (?, ?, ?, ?, ?)
            ''', (drop_id, user_id, claimed_at, claim_amount, drop['currency']))
            
            # Update drop claim count
            cursor.execute('''
                UPDATE gift_drops 
                SET current_claims = current_claims + 1
                WHERE drop_id = ?
            ''', (drop_id,))
            
            # Check if drop is now full
            new_claims = drop['current_claims'] + 1
            if new_claims >= drop['max_claims']:
                cursor.execute('UPDATE gift_drops SET is_active = FALSE WHERE drop_id = ?', (drop_id,))
            
            conn.commit()
            conn.close()
            
            return True, f"Successfully claimed {claim_amount:.8f} {drop['currency'].upper()}!", claim_amount
            
        except Exception as e:
            logger.error(f"Error claiming gift {drop_id} by user {user_id}: {e}")
            return False, "An error occurred while claiming the gift", 0.0
    
    def get_user_claims(self, user_id: int, limit: int = 10) -> List[Dict]:
        """Get user's recent gift claims"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT gc.*, gd.creator_id, gd.guild_id, gd.channel_id
                FROM gift_claims gc
                JOIN gift_drops gd ON gc.drop_id = gd.drop_id
                WHERE gc.user_id = ?
                ORDER BY gc.claimed_at DESC
                LIMIT ?
            ''', (user_id, limit))
            
            rows = cursor.fetchall()
            conn.close()
            
            claims = []
            for row in rows:
                columns = ['id', 'drop_id', 'user_id', 'claimed_at', 'amount_claimed', 
                          'currency', 'processed', 'creator_id', 'guild_id', 'channel_id']
                claims.append(dict(zip(columns, row)))
            
            return claims
            
        except Exception as e:
            logger.error(f"Error getting user claims for {user_id}: {e}")
            return []
    
    def get_active_drops(self, guild_id: int = None) -> List[Dict]:
        """Get active gift drops"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if guild_id:
                cursor.execute('''
                    SELECT * FROM gift_drops 
                    WHERE guild_id = ? AND is_active = TRUE AND expires_at > ?
                    ORDER BY created_at DESC
                ''', (guild_id, datetime.now(timezone.utc).isoformat()))
            else:
                cursor.execute('''
                    SELECT * FROM gift_drops 
                    WHERE is_active = TRUE AND expires_at > ?
                    ORDER BY created_at DESC
                ''', (datetime.now(timezone.utc).isoformat(),))
            
            rows = cursor.fetchall()
            conn.close()
            
            drops = []
            for row in rows:
                columns = ['id', 'drop_id', 'creator_id', 'guild_id', 'channel_id', 
                          'message_id', 'currency', 'amount', 'max_claims', 'current_claims',
                          'expires_at', 'created_at', 'is_active', 'claim_message', 'drop_type']
                drops.append(dict(zip(columns, row)))
            
            return drops
            
        except Exception as e:
            logger.error(f"Error getting active drops: {e}")
            return []
    
    def update_message_id(self, drop_id: str, message_id: int):
        """Update the message ID for a gift drop"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE gift_drops SET message_id = ? WHERE drop_id = ?
            ''', (message_id, drop_id))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating message ID for drop {drop_id}: {e}")
    
    def cleanup_expired_drops(self):
        """Clean up expired gift drops"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE gift_drops 
                SET is_active = FALSE 
                WHERE expires_at < ? AND is_active = TRUE
            ''', (datetime.now(timezone.utc).isoformat(),))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error cleaning up expired drops: {e}")
    
    def delete_gift_drop(self, drop_id: str) -> bool:
        """Delete a gift drop (for cleanup purposes)"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Delete claims first (foreign key constraint)
            cursor.execute('DELETE FROM gift_claims WHERE drop_id = ?', (drop_id,))
            
            # Delete the drop
            cursor.execute('DELETE FROM gift_drops WHERE drop_id = ?', (drop_id,))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Deleted gift drop {drop_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting gift drop {drop_id}: {e}")
            return False
    
    def get_drop_stats(self, creator_id: int = None) -> Dict:
        """Get gift drop statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if creator_id:
                # Stats for specific creator
                cursor.execute('''
                    SELECT COUNT(*) as total_drops,
                           SUM(amount) as total_amount,
                           SUM(current_claims) as total_claims
                    FROM gift_drops WHERE creator_id = ?
                ''', (creator_id,))
            else:
                # Global stats
                cursor.execute('''
                    SELECT COUNT(*) as total_drops,
                           SUM(amount) as total_amount,
                           SUM(current_claims) as total_claims
                    FROM gift_drops
                ''')
            
            row = cursor.fetchone()
            conn.close()
            
            return {
                'total_drops': row[0] or 0,
                'total_amount': row[1] or 0.0,
                'total_claims': row[2] or 0
            }
            
        except Exception as e:
            logger.error(f"Error getting drop stats: {e}")
            return {'total_drops': 0, 'total_amount': 0.0, 'total_claims': 0}

# Global instance
crypto_gift_drop_system = CryptoGiftDropSystem()