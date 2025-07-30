"""
Cryptocurrency Gifting System for Bot Managers
Real money transfers with confirmation workflows and notification preferences
Fixed version using PostgreSQL only
"""

import discord
import asyncio
import logging
import time
import secrets
from typing import Dict, List, Optional, Tuple
from .database_connection import db_manager

logger = logging.getLogger(__name__)

class CryptoGiftingSystem:
    """Advanced cryptocurrency gifting system with real money transfers"""
    
    def __init__(self):
        self._database_initialized = False
    
    def _ensure_database_initialized(self):
        """Lazy initialization of database"""
        if not self._database_initialized:
            self.init_database()
            self._database_initialized = True
    
    def init_database(self):
        """Initialize gifting database with all required tables"""
        try:
            # Create gift transactions table
            create_gift_transactions = '''
                CREATE TABLE IF NOT EXISTS gift_transactions (
                    id SERIAL PRIMARY KEY,
                    gift_id VARCHAR(255) UNIQUE NOT NULL,
                    sender_id BIGINT NOT NULL,
                    recipient_id BIGINT NOT NULL,
                    currency VARCHAR(50) NOT NULL,
                    amount DECIMAL(20,8) NOT NULL,
                    status VARCHAR(50) DEFAULT 'pending',
                    reason TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    confirmed_at TIMESTAMP,
                    completed_at TIMESTAMP,
                    tx_hash VARCHAR(255),
                    confirmation_message_id BIGINT,
                    notes TEXT
                )
            '''
            db_manager.execute_query(create_gift_transactions)
            
            # Main wallet balances table
            create_main_wallet = '''
                CREATE TABLE IF NOT EXISTS main_wallet (
                    id SERIAL PRIMARY KEY,
                    currency VARCHAR(50) UNIQUE NOT NULL,
                    balance DECIMAL(20,8) DEFAULT 0.0,
                    reserved_balance DECIMAL(20,8) DEFAULT 0.0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''
            db_manager.execute_query(create_main_wallet)
            
            # User notification preferences
            create_notification_prefs = '''
                CREATE TABLE IF NOT EXISTS notification_preferences (
                    user_id BIGINT PRIMARY KEY,
                    btc_notifications BOOLEAN DEFAULT TRUE,
                    eth_notifications BOOLEAN DEFAULT TRUE,
                    dm_notifications BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''
            db_manager.execute_query(create_notification_prefs)
            
            # Gift approval log
            create_approval_log = '''
                CREATE TABLE IF NOT EXISTS approval_log (
                    id SERIAL PRIMARY KEY,
                    gift_id VARCHAR(255) NOT NULL,
                    approver_id BIGINT NOT NULL,
                    action VARCHAR(100) NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    notes TEXT
                )
            '''
            db_manager.execute_query(create_approval_log)
            
            # Initialize main wallet if empty
            count_query = 'SELECT COUNT(*) as count FROM main_wallet'
            result = db_manager.execute_query(count_query, fetch_one=True)
            if result and result['count'] == 0:
                insert_btc = "INSERT INTO main_wallet (currency, balance) VALUES (%s, %s)"
                insert_eth = "INSERT INTO main_wallet (currency, balance) VALUES (%s, %s)"
                db_manager.execute_query(insert_btc, ('btc', 0.0))
                db_manager.execute_query(insert_eth, ('eth', 0.0))
            
            logger.info("Crypto gifting database initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize crypto gifting database: {e}")
            raise
    
    def get_main_wallet_balance(self, currency: str) -> Dict:
        """Get main wallet balance and available funds"""
        self._ensure_database_initialized()
        query = '''
            SELECT balance, reserved_balance, last_updated 
            FROM main_wallet 
            WHERE currency = %s
        '''
        result = db_manager.execute_query(query, (currency.lower(),), fetch_one=True)
        
        if result:
            return {
                'currency': currency.upper(),
                'total_balance': float(result['balance']),
                'reserved_balance': float(result['reserved_balance']),
                'available_balance': float(result['balance']) - float(result['reserved_balance']),
                'last_updated': result['last_updated']
            }
        return None
    
    def update_main_wallet_balance(self, currency: str, amount: float, operation: str = 'add'):
        """Update main wallet balance with proper connection management"""
        self._ensure_database_initialized()
        if operation == 'add':
            query = '''
                UPDATE main_wallet 
                SET balance = balance + %s, last_updated = CURRENT_TIMESTAMP 
                WHERE currency = %s
            '''
        elif operation == 'subtract':
            query = '''
                UPDATE main_wallet 
                SET balance = balance - %s, last_updated = CURRENT_TIMESTAMP 
                WHERE currency = %s
            '''
        elif operation == 'reserve':
            query = '''
                UPDATE main_wallet 
                SET reserved_balance = reserved_balance + %s, last_updated = CURRENT_TIMESTAMP 
                WHERE currency = %s
            '''
        elif operation == 'unreserve':
            query = '''
                UPDATE main_wallet 
                SET reserved_balance = reserved_balance - %s, last_updated = CURRENT_TIMESTAMP 
                WHERE currency = %s
            '''
        else:
            logger.error(f"Invalid operation: {operation}")
            return
        
        db_manager.execute_query(query, (amount, currency.lower()))
        logger.info(f"Main wallet balance updated: {operation} {amount} {currency.upper()}")
    
    def create_gift_transaction(self, sender_id: int, recipient_id: int, currency: str, 
                              amount: float, reason: str = "") -> str:
        """Create a new gift transaction with proper connection management"""
        self._ensure_database_initialized()
        gift_id = f"gift_{int(time.time())}_{secrets.token_hex(8)}"
        
        # Check main wallet has sufficient funds
        wallet = self.get_main_wallet_balance(currency)
        if not wallet or wallet['available_balance'] < amount:
            raise ValueError(f"Insufficient funds in main wallet. Available: {wallet['available_balance'] if wallet else 0:.8f} {currency.upper()}")
        
        # Create gift transaction
        insert_query = '''
            INSERT INTO gift_transactions 
            (gift_id, sender_id, recipient_id, currency, amount, reason, status)
            VALUES (%s, %s, %s, %s, %s, %s, 'pending')
        '''
        db_manager.execute_query(insert_query, (gift_id, sender_id, recipient_id, currency.lower(), amount, reason))
        
        # Reserve funds in main wallet
        self.update_main_wallet_balance(currency, amount, 'reserve')
        
        logger.info(f"Created gift transaction {gift_id}: {amount} {currency.upper()} from {sender_id} to {recipient_id}")
        return gift_id
    
    def get_gift_transaction(self, gift_id: str) -> Optional[Dict]:
        """Get gift transaction details"""
        query = '''
            SELECT gift_id, sender_id, recipient_id, currency, amount, status, 
                   reason, created_at, confirmed_at, completed_at, tx_hash, notes
            FROM gift_transactions 
            WHERE gift_id = %s
        '''
        result = db_manager.execute_query(query, (gift_id,), fetch_one=True)
        
        if result:
            return {
                'gift_id': result['gift_id'],
                'sender_id': result['sender_id'],
                'recipient_id': result['recipient_id'],
                'currency': result['currency'],
                'amount': float(result['amount']),
                'status': result['status'],
                'reason': result['reason'],
                'created_at': result['created_at'],
                'confirmed_at': result['confirmed_at'],
                'completed_at': result['completed_at'],
                'tx_hash': result['tx_hash'],
                'notes': result['notes']
            }
        return None
    
    def approve_gift(self, gift_id: str, approver_id: int, notes: str = "") -> bool:
        """Approve a gift transaction"""
        # Update gift status
        update_query = '''
            UPDATE gift_transactions 
            SET status = 'approved', confirmed_at = CURRENT_TIMESTAMP, notes = %s
            WHERE gift_id = %s AND status = 'pending'
        '''
        rows_affected = db_manager.execute_query(update_query, (notes, gift_id))
        
        if rows_affected == 0:
            return False
        
        # Log approval
        log_query = '''
            INSERT INTO approval_log (gift_id, approver_id, action, notes)
            VALUES (%s, %s, 'approved', %s)
        '''
        db_manager.execute_query(log_query, (gift_id, approver_id, notes))
        
        logger.info(f"Gift {gift_id} approved by {approver_id}")
        return True
    
    def complete_gift(self, gift_id: str, tx_hash: str) -> bool:
        """Mark gift as completed with transaction hash"""
        # Get gift details first
        gift = self.get_gift_transaction(gift_id)
        if not gift or gift['status'] != 'approved':
            return False
        
        # Update gift status
        update_query = '''
            UPDATE gift_transactions 
            SET status = 'completed', completed_at = CURRENT_TIMESTAMP, tx_hash = %s
            WHERE gift_id = %s
        '''
        rows_affected = db_manager.execute_query(update_query, (tx_hash, gift_id))
        
        if rows_affected > 0:
            # Unreserve and subtract from main wallet
            self.update_main_wallet_balance(gift['currency'], gift['amount'], 'unreserve')
            self.update_main_wallet_balance(gift['currency'], gift['amount'], 'subtract')
            
            logger.info(f"Gift {gift_id} completed with tx_hash {tx_hash}")
            return True
        
        return False
    
    def reject_gift(self, gift_id: str, approver_id: int, reason: str = "") -> bool:
        """Reject a gift transaction"""
        # Get gift details first
        gift = self.get_gift_transaction(gift_id)
        if not gift or gift['status'] != 'pending':
            return False
        
        # Update gift status
        update_query = '''
            UPDATE gift_transactions 
            SET status = 'rejected', notes = %s
            WHERE gift_id = %s
        '''
        rows_affected = db_manager.execute_query(update_query, (reason, gift_id))
        
        if rows_affected > 0:
            # Unreserve funds
            self.update_main_wallet_balance(gift['currency'], gift['amount'], 'unreserve')
            
            # Log rejection
            log_query = '''
                INSERT INTO approval_log (gift_id, approver_id, action, notes)
                VALUES (%s, %s, 'rejected', %s)
            '''
            db_manager.execute_query(log_query, (gift_id, approver_id, reason))
            
            logger.info(f"Gift {gift_id} rejected by {approver_id}: {reason}")
            return True
        
        return False
    
    def get_user_notification_preferences(self, user_id: int) -> Dict:
        """Get user notification preferences"""
        query = '''
            SELECT btc_notifications, eth_notifications, dm_notifications
            FROM notification_preferences
            WHERE user_id = %s
        '''
        result = db_manager.execute_query(query, (user_id,), fetch_one=True)
        
        if result:
            return {
                'btc_notifications': result['btc_notifications'],
                'eth_notifications': result['eth_notifications'],
                'dm_notifications': result['dm_notifications']
            }
        else:
            # Return defaults if no preferences set
            return {
                'btc_notifications': True,
                'eth_notifications': True,
                'dm_notifications': True
            }
    
    def update_user_notification_preferences(self, user_id: int, btc: bool = None, 
                                           eth: bool = None, dm: bool = None) -> bool:
        """Update user notification preferences"""
        try:
            # Use upsert (INSERT ... ON CONFLICT)
            query = '''
                INSERT INTO notification_preferences (user_id, btc_notifications, eth_notifications, dm_notifications)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (user_id) DO UPDATE SET
                btc_notifications = COALESCE(%s, notification_preferences.btc_notifications),
                eth_notifications = COALESCE(%s, notification_preferences.eth_notifications),
                dm_notifications = COALESCE(%s, notification_preferences.dm_notifications),
                updated_at = CURRENT_TIMESTAMP
            '''
            db_manager.execute_query(query, (user_id, btc, eth, dm, btc, eth, dm))
            return True
        except Exception as e:
            logger.error(f"Error updating notification preferences: {e}")
            return False
    
    def get_pending_gifts(self) -> List[Dict]:
        """Get all pending gift transactions"""
        query = '''
            SELECT gift_id, sender_id, recipient_id, currency, amount, reason, created_at
            FROM gift_transactions
            WHERE status = 'pending'
            ORDER BY created_at ASC
        '''
        results = db_manager.execute_query(query, fetch_all=True)
        
        gifts = []
        for result in results:
            gifts.append({
                'gift_id': result['gift_id'],
                'sender_id': result['sender_id'],
                'recipient_id': result['recipient_id'],
                'currency': result['currency'],
                'amount': float(result['amount']),
                'reason': result['reason'],
                'created_at': result['created_at']
            })
        
        return gifts
    
    def get_recent_gifts(self, limit: int = 10) -> List[Dict]:
        """Get recent gift transactions"""
        self._ensure_database_initialized()
        query = '''
            SELECT gift_id, sender_id, recipient_id, currency, amount, status, created_at, completed_at
            FROM gift_transactions
            ORDER BY created_at DESC
            LIMIT %s
        '''
        results = db_manager.execute_query(query, (limit,), fetch_all=True)
        
        gifts = []
        for result in results:
            gifts.append({
                'gift_id': result['gift_id'],
                'sender_id': result['sender_id'],
                'recipient_id': result['recipient_id'],
                'currency': result['currency'],
                'amount': float(result['amount']),
                'status': result['status'],
                'created_at': result['created_at'],
                'completed_at': result['completed_at']
            })
        
        return gifts

# Create global instance
crypto_gifting_system = CryptoGiftingSystem()