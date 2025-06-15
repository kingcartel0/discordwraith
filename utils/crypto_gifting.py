"""
Cryptocurrency Gifting System for Bot Managers
Real money transfers with confirmation workflows and notification preferences
"""

import discord
import sqlite3
import asyncio
import logging
import time
import secrets
from typing import Dict, List, Optional, Tuple
from utils.casino_system import casino_system

logger = logging.getLogger(__name__)

class CryptoGiftingSystem:
    """Advanced cryptocurrency gifting system with real money transfers"""
    
    def __init__(self, db_path: str = "crypto_gifting.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize gifting database with all required tables"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Gift transactions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS gift_transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    gift_id TEXT UNIQUE NOT NULL,
                    sender_id INTEGER NOT NULL,
                    recipient_id INTEGER NOT NULL,
                    currency TEXT NOT NULL,
                    amount REAL NOT NULL,
                    status TEXT DEFAULT 'pending',
                    reason TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    confirmed_at TIMESTAMP,
                    completed_at TIMESTAMP,
                    tx_hash TEXT,
                    confirmation_message_id INTEGER,
                    notes TEXT
                )
            ''')
            
            # Main wallet balances table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS main_wallet (
                    id INTEGER PRIMARY KEY,
                    currency TEXT UNIQUE NOT NULL,
                    balance REAL DEFAULT 0.0,
                    reserved_balance REAL DEFAULT 0.0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # User notification preferences
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS notification_preferences (
                    user_id INTEGER PRIMARY KEY,
                    btc_notifications BOOLEAN DEFAULT TRUE,
                    eth_notifications BOOLEAN DEFAULT TRUE,
                    dm_notifications BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Gift approval log
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS approval_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    gift_id TEXT NOT NULL,
                    approver_id INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    notes TEXT
                )
            ''')
            
            # Initialize main wallet if empty
            cursor.execute('SELECT COUNT(*) FROM main_wallet')
            if cursor.fetchone()[0] == 0:
                cursor.execute('INSERT INTO main_wallet (currency, balance) VALUES (?, ?)', ('btc', 0.0))
                cursor.execute('INSERT INTO main_wallet (currency, balance) VALUES (?, ?)', ('eth', 0.0))
            
            conn.commit()
            conn.close()
            logger.info("Crypto gifting database initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize crypto gifting database: {e}")
            raise
    
    def get_main_wallet_balance(self, currency: str) -> Dict:
        """Get main wallet balance and available funds"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT balance, reserved_balance, last_updated 
            FROM main_wallet 
            WHERE currency = ?
        ''', (currency.lower(),))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            balance, reserved, last_updated = result
            return {
                'currency': currency.upper(),
                'total_balance': balance,
                'reserved_balance': reserved,
                'available_balance': balance - reserved,
                'last_updated': last_updated
            }
        return None
    
    def update_main_wallet_balance(self, currency: str, amount: float, operation: str = 'add'):
        """Update main wallet balance with proper connection management"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            
            if operation == 'add':
                cursor.execute('''
                    UPDATE main_wallet 
                    SET balance = balance + ?, last_updated = CURRENT_TIMESTAMP 
                    WHERE currency = ?
                ''', (amount, currency.lower()))
            elif operation == 'subtract':
                cursor.execute('''
                    UPDATE main_wallet 
                    SET balance = balance - ?, last_updated = CURRENT_TIMESTAMP 
                    WHERE currency = ?
                ''', (amount, currency.lower()))
            elif operation == 'reserve':
                cursor.execute('''
                    UPDATE main_wallet 
                    SET reserved_balance = reserved_balance + ?, last_updated = CURRENT_TIMESTAMP 
                    WHERE currency = ?
                ''', (amount, currency.lower()))
            elif operation == 'unreserve':
                cursor.execute('''
                    UPDATE main_wallet 
                    SET reserved_balance = reserved_balance - ?, last_updated = CURRENT_TIMESTAMP 
                    WHERE currency = ?
                ''', (amount, currency.lower()))
            
            conn.commit()
    
    def create_gift_transaction(self, sender_id: int, recipient_id: int, currency: str, 
                              amount: float, reason: str = "") -> str:
        """Create a new gift transaction with proper connection management"""
        gift_id = f"gift_{int(time.time())}_{secrets.token_hex(8)}"
        
        # Check main wallet has sufficient funds
        wallet = self.get_main_wallet_balance(currency)
        if not wallet or wallet['available_balance'] < amount:
            raise ValueError(f"Insufficient funds in main wallet. Available: {wallet['available_balance'] if wallet else 0:.8f} {currency.upper()}")
        
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            
            # Create gift transaction
            cursor.execute('''
                INSERT INTO gift_transactions 
                (gift_id, sender_id, recipient_id, currency, amount, reason, status)
                VALUES (?, ?, ?, ?, ?, ?, 'pending')
            ''', (gift_id, sender_id, recipient_id, currency.lower(), amount, reason))
            
            conn.commit()
        
        # Reserve funds in main wallet (separate transaction)
        self.update_main_wallet_balance(currency, amount, 'reserve')
        
        logger.info(f"Created gift transaction {gift_id}: {amount} {currency.upper()} from {sender_id} to {recipient_id}")
        return gift_id
    
    def get_gift_transaction(self, gift_id: str) -> Optional[Dict]:
        """Get gift transaction details"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT gift_id, sender_id, recipient_id, currency, amount, status, 
                   reason, created_at, confirmed_at, completed_at, tx_hash, notes
            FROM gift_transactions 
            WHERE gift_id = ?
        ''', (gift_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'gift_id': result[0],
                'sender_id': result[1],
                'recipient_id': result[2],
                'currency': result[3],
                'amount': result[4],
                'status': result[5],
                'reason': result[6],
                'created_at': result[7],
                'confirmed_at': result[8],
                'completed_at': result[9],
                'tx_hash': result[10],
                'notes': result[11]
            }
        return None
    
    def approve_gift(self, gift_id: str, approver_id: int, notes: str = "") -> bool:
        """Approve a gift transaction"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Update gift status
        cursor.execute('''
            UPDATE gift_transactions 
            SET status = 'approved', confirmed_at = CURRENT_TIMESTAMP, notes = ?
            WHERE gift_id = ? AND status = 'pending'
        ''', (notes, gift_id))
        
        if cursor.rowcount == 0:
            conn.close()
            return False
        
        # Log approval
        cursor.execute('''
            INSERT INTO approval_log (gift_id, approver_id, action, notes)
            VALUES (?, ?, 'approved', ?)
        ''', (gift_id, approver_id, notes))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Gift {gift_id} approved by {approver_id}")
        return True
    
    def deny_gift(self, gift_id: str, approver_id: int, reason: str = "") -> bool:
        """Deny a gift transaction and unreserve funds"""
        gift = self.get_gift_transaction(gift_id)
        if not gift or gift['status'] != 'pending':
            return False
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Update gift status
        cursor.execute('''
            UPDATE gift_transactions 
            SET status = 'denied', notes = ?
            WHERE gift_id = ? AND status = 'pending'
        ''', (reason, gift_id))
        
        if cursor.rowcount == 0:
            conn.close()
            return False
        
        # Unreserve funds
        self.update_main_wallet_balance(gift['currency'], gift['amount'], 'unreserve')
        
        # Log denial
        cursor.execute('''
            INSERT INTO approval_log (gift_id, approver_id, action, notes)
            VALUES (?, ?, 'denied', ?)
        ''', (gift_id, approver_id, reason))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Gift {gift_id} denied by {approver_id}")
        return True
    
    async def complete_gift_transfer(self, gift_id: str) -> bool:
        """Complete the gift transfer by moving funds to recipient"""
        gift = self.get_gift_transaction(gift_id)
        if not gift or gift['status'] != 'approved':
            return False
        
        try:
            # Transfer funds to recipient's casino account
            casino_system.update_user_balance(
                gift['recipient_id'], 
                gift['currency'], 
                gift['amount'], 
                'add'
            )
            
            # Create transaction record in casino system
            tx_hash = f"gift_{gift_id}_{int(time.time())}"
            await casino_system.process_deposit(
                gift['recipient_id'], 
                gift['currency'], 
                gift['amount'], 
                tx_hash
            )
            
            # Update gift status
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE gift_transactions 
                SET status = 'completed', completed_at = CURRENT_TIMESTAMP, tx_hash = ?
                WHERE gift_id = ?
            ''', (tx_hash, gift_id))
            
            # Remove reserved funds from main wallet
            self.update_main_wallet_balance(gift['currency'], gift['amount'], 'unreserve')
            self.update_main_wallet_balance(gift['currency'], gift['amount'], 'subtract')
            
            conn.commit()
            conn.close()
            
            logger.info(f"Gift {gift_id} completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to complete gift transfer {gift_id}: {e}")
            return False
    
    def get_user_notification_preferences(self, user_id: int) -> Dict:
        """Get user notification preferences"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=10.0)
            conn.execute('PRAGMA journal_mode=WAL')
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT btc_notifications, eth_notifications, dm_notifications, updated_at
                FROM notification_preferences 
                WHERE user_id = ?
            ''', (user_id,))
            
            result = cursor.fetchone()
            
            if not result:
                # Create default preferences
                cursor.execute('''
                    INSERT INTO notification_preferences (user_id, btc_notifications, eth_notifications, dm_notifications)
                    VALUES (?, TRUE, TRUE, TRUE)
                ''', (user_id,))
                conn.commit()
                result = (True, True, True, None)
            
            conn.close()
            
            return {
                'btc_notifications': bool(result[0]),
                'eth_notifications': bool(result[1]),
                'dm_notifications': bool(result[2]),
                'updated_at': result[3] if len(result) > 3 else None
            }
        except sqlite3.OperationalError as e:
            logger.error(f"Database error in get_user_notification_preferences: {e}")
            # Return default preferences if database is locked
            return {
                'btc_notifications': True,
                'eth_notifications': True,
                'dm_notifications': True,
                'updated_at': None
            }
        except Exception as e:
            logger.error(f"Error in get_user_notification_preferences: {e}")
            return {
                'btc_notifications': True,
                'eth_notifications': True,
                'dm_notifications': True,
                'updated_at': None
            }
    
    def update_notification_preferences(self, user_id: int, btc_notifications: bool = None, 
                                      eth_notifications: bool = None, dm_notifications: bool = None):
        """Update user notification preferences"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get current preferences
        current = self.get_user_notification_preferences(user_id)
        
        # Update only specified preferences
        new_btc = btc_notifications if btc_notifications is not None else current['btc_notifications']
        new_eth = eth_notifications if eth_notifications is not None else current['eth_notifications']
        new_dm = dm_notifications if dm_notifications is not None else current['dm_notifications']
        
        cursor.execute('''
            UPDATE notification_preferences 
            SET btc_notifications = ?, eth_notifications = ?, dm_notifications = ?, 
                updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (new_btc, new_eth, new_dm, user_id))
        
        if cursor.rowcount == 0:
            cursor.execute('''
                INSERT INTO notification_preferences 
                (user_id, btc_notifications, eth_notifications, dm_notifications)
                VALUES (?, ?, ?, ?)
            ''', (user_id, new_btc, new_eth, new_dm))
        
        conn.commit()
        conn.close()
    
    def get_pending_gifts(self) -> List[Dict]:
        """Get all pending gift transactions"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT gift_id, sender_id, recipient_id, currency, amount, reason, created_at
            FROM gift_transactions 
            WHERE status = 'pending'
            ORDER BY created_at DESC
        ''', )
        
        results = cursor.fetchall()
        conn.close()
        
        return [{
            'gift_id': row[0],
            'sender_id': row[1],
            'recipient_id': row[2],
            'currency': row[3],
            'amount': row[4],
            'reason': row[5],
            'created_at': row[6]
        } for row in results]
    
    def get_gift_history(self, user_id: int = None, limit: int = 20) -> List[Dict]:
        """Get gift transaction history"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if user_id:
            cursor.execute('''
                SELECT gift_id, sender_id, recipient_id, currency, amount, status, 
                       reason, created_at, completed_at
                FROM gift_transactions 
                WHERE sender_id = ? OR recipient_id = ?
                ORDER BY created_at DESC 
                LIMIT ?
            ''', (user_id, user_id, limit))
        else:
            cursor.execute('''
                SELECT gift_id, sender_id, recipient_id, currency, amount, status, 
                       reason, created_at, completed_at
                FROM gift_transactions 
                ORDER BY created_at DESC 
                LIMIT ?
            ''', (limit,))
        
        results = cursor.fetchall()
        conn.close()
        
        return [{
            'gift_id': row[0],
            'sender_id': row[1],
            'recipient_id': row[2],
            'currency': row[3],
            'amount': row[4],
            'status': row[5],
            'reason': row[6],
            'created_at': row[7],
            'completed_at': row[8]
        } for row in results]
    
    def reserve_wallet_balance(self, currency: str, amount: float):
        """Reserve amount from main wallet balance"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Update reserved balance
            cursor.execute('''
                UPDATE main_wallet 
                SET reserved_balance = reserved_balance + ?
                WHERE currency = ?
            ''', (amount, currency))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error reserving wallet balance: {e}")
    
    def transfer_to_user_wallet(self, recipient_id: int, currency: str, amount: float, 
                              gift_type: str = "gift_drop_claim", notes: str = None) -> bool:
        """Transfer cryptocurrency to user's main wallet"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Add to user's wallet balance
            cursor.execute('''
                INSERT OR REPLACE INTO user_wallets 
                (user_id, currency, balance)
                VALUES (?, ?, COALESCE((SELECT balance FROM user_wallets WHERE user_id = ? AND currency = ?), 0) + ?)
            ''', (recipient_id, currency, recipient_id, currency, amount))
            
            # Create transaction record
            import time
            transaction_id = f"giftdrop_{int(time.time())}_{recipient_id}"
            
            cursor.execute('''
                INSERT INTO gift_transactions 
                (gift_id, sender_id, recipient_id, currency, amount, status, reason, created_at, completed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (transaction_id, 0, recipient_id, currency, amount, 'completed', 
                  notes or gift_type, int(time.time()), int(time.time())))
            
            # Reduce reserved balance from main wallet
            cursor.execute('''
                UPDATE main_wallet 
                SET reserved_balance = reserved_balance - ?
                WHERE currency = ?
            ''', (amount, currency))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Transferred {amount} {currency} to user {recipient_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error transferring to user wallet: {e}")
            return False

# Global instance
crypto_gifting_system = CryptoGiftingSystem()