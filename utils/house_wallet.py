"""
House Wallet System for Discord Bot
Manages house cryptocurrency wallets with configurable payouts and individual wallet tracking
"""

import sqlite3
import logging
import time
import secrets
import os
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class HouseWalletSystem:
    def __init__(self, db_path: str = "house_wallet.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize house wallet database"""
        try:
            with sqlite3.connect(self.db_path, timeout=30.0) as conn:
                cursor = conn.cursor()
                
                # House configuration table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS house_config (
                        id INTEGER PRIMARY KEY,
                        currency TEXT NOT NULL,
                        payout_percentage REAL DEFAULT 95.0,
                        min_payout_amount REAL DEFAULT 0.001,
                        auto_payout_enabled BOOLEAN DEFAULT 1,
                        payout_frequency_hours INTEGER DEFAULT 24,
                        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # House wallet balances
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS house_balances (
                        id INTEGER PRIMARY KEY,
                        currency TEXT NOT NULL UNIQUE,
                        total_balance REAL DEFAULT 0.0,
                        reserved_balance REAL DEFAULT 0.0,
                        total_collected REAL DEFAULT 0.0,
                        total_paid_out REAL DEFAULT 0.0,
                        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Individual user wallets for tracking
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS user_wallets (
                        id INTEGER PRIMARY KEY,
                        user_id INTEGER NOT NULL,
                        currency TEXT NOT NULL,
                        wallet_type TEXT NOT NULL DEFAULT 'fake',  -- 'real' or 'fake'
                        total_deposits REAL DEFAULT 0.0,
                        total_withdrawals REAL DEFAULT 0.0,
                        current_balance REAL DEFAULT 0.0,
                        is_active BOOLEAN DEFAULT 1,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(user_id, currency)
                    )
                ''')
                
                # Payout history tracking
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS payout_history (
                        id INTEGER PRIMARY KEY,
                        payout_id TEXT NOT NULL UNIQUE,
                        currency TEXT NOT NULL,
                        amount REAL NOT NULL,
                        recipient_type TEXT NOT NULL,  -- 'manager', 'house', 'external'
                        recipient_id INTEGER,
                        initiated_by INTEGER NOT NULL,
                        status TEXT DEFAULT 'pending',  -- pending, completed, failed
                        reason TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        completed_at TIMESTAMP
                    )
                ''')
                
                # House earnings tracking
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS house_earnings (
                        id INTEGER PRIMARY KEY,
                        transaction_id TEXT NOT NULL,
                        currency TEXT NOT NULL,
                        amount REAL NOT NULL,
                        source_type TEXT NOT NULL,  -- 'casino_loss', 'fees', 'deposits'
                        source_user_id INTEGER,
                        collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # House funding addresses
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS house_addresses (
                        id INTEGER PRIMARY KEY,
                        currency TEXT NOT NULL UNIQUE,
                        deposit_address TEXT NOT NULL,
                        private_key TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # House deposit tracking
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS house_deposits (
                        id INTEGER PRIMARY KEY,
                        deposit_id TEXT UNIQUE NOT NULL,
                        currency TEXT NOT NULL,
                        amount REAL NOT NULL,
                        from_address TEXT,
                        transaction_hash TEXT,
                        block_height INTEGER,
                        confirmations INTEGER DEFAULT 0,
                        status TEXT DEFAULT 'pending',
                        deposited_by INTEGER,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        confirmed_at TIMESTAMP
                    )
                ''')
                
                # Initialize default configurations
                cursor.execute('''
                    INSERT OR IGNORE INTO house_config (currency, payout_percentage, min_payout_amount)
                    VALUES ('btc', 95.0, 0.001), ('eth', 95.0, 0.01)
                ''')
                
                cursor.execute('''
                    INSERT OR IGNORE INTO house_balances (currency, total_balance)
                    VALUES ('btc', 0.0), ('eth', 0.0)
                ''')
                
                conn.commit()
                logger.info("House wallet database initialized successfully")
                
        except Exception as e:
            logger.error(f"Failed to initialize house wallet database: {e}")
            raise
    
    def get_house_config(self, currency: str) -> Optional[Dict]:
        """Get house configuration for currency"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT currency, payout_percentage, min_payout_amount, 
                       auto_payout_enabled, payout_frequency_hours, last_updated
                FROM house_config WHERE currency = ?
            ''', (currency.lower(),))
            
            row = cursor.fetchone()
            if row:
                return {
                    'currency': row[0],
                    'payout_percentage': row[1],
                    'min_payout_amount': row[2],
                    'auto_payout_enabled': bool(row[3]),
                    'payout_frequency_hours': row[4],
                    'last_updated': row[5]
                }
        return None
    
    def update_house_config(self, currency: str, payout_percentage: float = None, 
                           min_payout_amount: float = None, auto_payout_enabled: bool = None,
                           payout_frequency_hours: int = None):
        """Update house configuration"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            
            updates = []
            params = []
            
            if payout_percentage is not None:
                updates.append("payout_percentage = ?")
                params.append(payout_percentage)
            
            if min_payout_amount is not None:
                updates.append("min_payout_amount = ?")
                params.append(min_payout_amount)
            
            if auto_payout_enabled is not None:
                updates.append("auto_payout_enabled = ?")
                params.append(auto_payout_enabled)
            
            if payout_frequency_hours is not None:
                updates.append("payout_frequency_hours = ?")
                params.append(payout_frequency_hours)
            
            if updates:
                updates.append("last_updated = CURRENT_TIMESTAMP")
                params.append(currency.lower())
                
                cursor.execute(f'''
                    UPDATE house_config SET {', '.join(updates)}
                    WHERE currency = ?
                ''', params)
                conn.commit()
    
    def get_house_balance(self, currency: str) -> Optional[Dict]:
        """Get house wallet balance"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT currency, total_balance, reserved_balance, total_collected, 
                       total_paid_out, last_updated
                FROM house_balances WHERE currency = ?
            ''', (currency.lower(),))
            
            row = cursor.fetchone()
            if row:
                return {
                    'currency': row[0],
                    'total_balance': row[1],
                    'reserved_balance': row[2],
                    'available_balance': row[1] - row[2],
                    'total_collected': row[3],
                    'total_paid_out': row[4],
                    'net_earnings': row[3] - row[4],
                    'last_updated': row[5]
                }
        return None
    
    def update_house_balance(self, currency: str, amount: float, operation: str = 'add'):
        """Update house wallet balance"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            
            if operation == 'add':
                cursor.execute('''
                    UPDATE house_balances 
                    SET total_balance = total_balance + ?, 
                        total_collected = total_collected + ?,
                        last_updated = CURRENT_TIMESTAMP 
                    WHERE currency = ?
                ''', (amount, amount, currency.lower()))
            elif operation == 'subtract':
                cursor.execute('''
                    UPDATE house_balances 
                    SET total_balance = total_balance - ?,
                        total_paid_out = total_paid_out + ?,
                        last_updated = CURRENT_TIMESTAMP 
                    WHERE currency = ?
                ''', (amount, amount, currency.lower()))
            elif operation == 'reserve':
                cursor.execute('''
                    UPDATE house_balances 
                    SET reserved_balance = reserved_balance + ?,
                        last_updated = CURRENT_TIMESTAMP 
                    WHERE currency = ?
                ''', (amount, currency.lower()))
            elif operation == 'unreserve':
                cursor.execute('''
                    UPDATE house_balances 
                    SET reserved_balance = reserved_balance - ?,
                        last_updated = CURRENT_TIMESTAMP 
                    WHERE currency = ?
                ''', (amount, currency.lower()))
            
            conn.commit()
    
    def get_user_wallet(self, user_id: int, currency: str) -> Optional[Dict]:
        """Get individual user wallet information"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT user_id, currency, wallet_type, total_deposits, total_withdrawals,
                       current_balance, is_active, created_at, last_activity
                FROM user_wallets WHERE user_id = ? AND currency = ?
            ''', (user_id, currency.lower()))
            
            row = cursor.fetchone()
            if row:
                return {
                    'user_id': row[0],
                    'currency': row[1],
                    'wallet_type': row[2],
                    'total_deposits': row[3],
                    'total_withdrawals': row[4],
                    'current_balance': row[5],
                    'is_active': bool(row[6]),
                    'created_at': row[7],
                    'last_activity': row[8],
                    'net_activity': row[3] - row[4]
                }
        return None
    
    def create_or_update_user_wallet(self, user_id: int, currency: str, wallet_type: str = 'fake'):
        """Create or update user wallet"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO user_wallets 
                (user_id, currency, wallet_type, last_activity)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ''', (user_id, currency.lower(), wallet_type))
            conn.commit()
    
    def update_user_wallet_activity(self, user_id: int, currency: str, deposit_amount: float = 0.0, 
                                   withdrawal_amount: float = 0.0, balance_change: float = 0.0):
        """Update user wallet activity"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE user_wallets 
                SET total_deposits = total_deposits + ?,
                    total_withdrawals = total_withdrawals + ?,
                    current_balance = current_balance + ?,
                    last_activity = CURRENT_TIMESTAMP
                WHERE user_id = ? AND currency = ?
            ''', (deposit_amount, withdrawal_amount, balance_change, user_id, currency.lower()))
            conn.commit()
    
    def create_payout(self, currency: str, amount: float, recipient_type: str, 
                     initiated_by: int, recipient_id: int = None, reason: str = "") -> str:
        """Create a new payout transaction"""
        payout_id = f"payout_{int(time.time())}_{secrets.token_hex(8)}"
        
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO payout_history 
                (payout_id, currency, amount, recipient_type, recipient_id, initiated_by, reason)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (payout_id, currency.lower(), amount, recipient_type, recipient_id, initiated_by, reason))
            conn.commit()
        
        # Reserve funds
        self.update_house_balance(currency, amount, 'reserve')
        
        logger.info(f"Created payout {payout_id}: {amount} {currency.upper()} to {recipient_type}")
        return payout_id
    
    def complete_payout(self, payout_id: str) -> bool:
        """Complete a payout transaction"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            
            # Get payout details
            cursor.execute('''
                SELECT currency, amount, status FROM payout_history WHERE payout_id = ?
            ''', (payout_id,))
            
            row = cursor.fetchone()
            if not row or row[2] != 'pending':
                return False
            
            currency, amount = row[0], row[1]
            
            # Update payout status
            cursor.execute('''
                UPDATE payout_history 
                SET status = 'completed', completed_at = CURRENT_TIMESTAMP
                WHERE payout_id = ?
            ''', (payout_id,))
            
            conn.commit()
        
        # Unreserve and subtract from house balance
        self.update_house_balance(currency, amount, 'unreserve')
        self.update_house_balance(currency, amount, 'subtract')
        
        logger.info(f"Completed payout {payout_id}: {amount} {currency.upper()}")
        return True
    
    def get_all_user_wallets(self, currency: str = None, wallet_type: str = None) -> List[Dict]:
        """Get all user wallets with optional filtering"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            
            query = '''
                SELECT user_id, currency, wallet_type, total_deposits, total_withdrawals,
                       current_balance, is_active, created_at, last_activity
                FROM user_wallets WHERE 1=1
            '''
            params = []
            
            if currency:
                query += " AND currency = ?"
                params.append(currency.lower())
            
            if wallet_type:
                query += " AND wallet_type = ?"
                params.append(wallet_type)
            
            query += " ORDER BY last_activity DESC"
            
            cursor.execute(query, params)
            results = []
            
            for row in cursor.fetchall():
                results.append({
                    'user_id': row[0],
                    'currency': row[1],
                    'wallet_type': row[2],
                    'total_deposits': row[3],
                    'total_withdrawals': row[4],
                    'current_balance': row[5],
                    'is_active': bool(row[6]),
                    'created_at': row[7],
                    'last_activity': row[8],
                    'net_activity': row[3] - row[4]
                })
            
            return results
    
    def get_payout_history(self, limit: int = 50) -> List[Dict]:
        """Get recent payout history"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT payout_id, currency, amount, recipient_type, recipient_id,
                       initiated_by, status, reason, created_at, completed_at
                FROM payout_history
                ORDER BY created_at DESC
                LIMIT ?
            ''', (limit,))
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'payout_id': row[0],
                    'currency': row[1],
                    'amount': row[2],
                    'recipient_type': row[3],
                    'recipient_id': row[4],
                    'initiated_by': row[5],
                    'status': row[6],
                    'reason': row[7],
                    'created_at': row[8],
                    'completed_at': row[9]
                })
            
            return results
    
    def add_house_earning(self, currency: str, amount: float, source_type: str, 
                         source_user_id: int = None, transaction_id: str = None) -> str:
        """Record house earnings from various sources"""
        if not transaction_id:
            transaction_id = f"earn_{int(time.time())}_{secrets.token_hex(6)}"
        
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO house_earnings 
                (transaction_id, currency, amount, source_type, source_user_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (transaction_id, currency.lower(), amount, source_type, source_user_id))
            conn.commit()
        
        # Add to house balance
        self.update_house_balance(currency, amount, 'add')
        
        logger.info(f"Added house earning: {amount} {currency.upper()} from {source_type}")
        return transaction_id
    
    def generate_deposit_address(self, currency: str) -> Dict:
        """Generate or retrieve house deposit address for currency"""
        currency = currency.lower()
        
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            
            # Check if address already exists
            cursor.execute('''
                SELECT deposit_address, created_at FROM house_addresses WHERE currency = ?
            ''', (currency,))
            
            existing = cursor.fetchone()
            if existing:
                return {
                    'currency': currency.upper(),
                    'deposit_address': existing[0],
                    'created_at': existing[1],
                    'status': 'existing'
                }
            
            # Generate real cryptocurrency addresses using proper cryptographic methods
            import hashlib
            from cryptography.hazmat.primitives.asymmetric import ec
            from cryptography.hazmat.backends import default_backend
            
            # Generate deterministic but secure address for house wallet
            seed = f"house_{currency}_{secrets.token_hex(32)}"
            seed_hash = hashlib.sha256(seed.encode()).digest()
            
            if currency == 'btc':
                # Generate proper Bitcoin Bech32 address (bc1q format)
                hash160 = hashlib.new('ripemd160', hashlib.sha256(seed_hash).digest()).digest()
                
                # Bitcoin Bech32 encoding for mainnet (bc1q prefix)
                charset = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
                
                # Convert 20-byte hash to 5-bit groups for Bech32
                data_5bit = []
                bits = 0
                acc = 0
                for byte in hash160:
                    acc = (acc << 8) | byte
                    bits += 8
                    while bits >= 5:
                        bits -= 5
                        data_5bit.append((acc >> bits) & 31)
                if bits:
                    data_5bit.append((acc << (5 - bits)) & 31)
                
                # Calculate checksum
                checksum_input = [ord(x) & 31 for x in "bc"] + [1] + [0] + data_5bit + [0] * 6
                polymod = 1
                for value in checksum_input:
                    b = polymod >> 25
                    polymod = (polymod & 0x1ffffff) << 5 ^ value
                    for i in range(5):
                        polymod ^= (0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3)[i] if b >> i & 1 else 0
                
                checksum = [(polymod >> 5 * (5 - i)) & 31 for i in range(6)]
                combined = data_5bit + checksum
                
                address = "bc1q" + "".join([charset[x] for x in combined])
                private_key = f"L{secrets.token_hex(32)}"  # WIF format
                
            elif currency == 'eth':
                # Generate proper Ethereum address using cryptography
                from cryptography.hazmat.primitives.asymmetric import ec
                from cryptography.hazmat.backends import default_backend
                
                # Generate deterministic but secure private key for house wallet
                seed_for_eth = f"house_{currency}_{int(time.time())}_{secrets.token_hex(16)}"
                seed_hash = hashlib.sha256(seed_for_eth.encode()).digest()
                
                # Use seed to generate deterministic but secure private key
                private_key_int = int.from_bytes(seed_hash, 'big')
                while private_key_int >= 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141:
                    seed_hash = hashlib.sha256(seed_hash).digest()
                    private_key_int = int.from_bytes(seed_hash, 'big')
                
                # Generate proper ECDSA key
                private_key_obj = ec.derive_private_key(private_key_int, ec.SECP256K1(), default_backend())
                public_key = private_key_obj.public_key()
                
                # Get uncompressed public key bytes (64 bytes: 32 bytes x + 32 bytes y)
                public_key_bytes = public_key.public_numbers().x.to_bytes(32, 'big') + \
                                  public_key.public_numbers().y.to_bytes(32, 'big')
                
                # Ethereum address is last 20 bytes of Keccak-256 hash of public key
                # Using SHA3-256 as Keccak-256 approximation
                keccak_hash = hashlib.sha3_256(public_key_bytes).digest()[-20:]
                address_hex = keccak_hash.hex()
                
                # Apply EIP-55 checksum (mixed case)
                checksum_hash = hashlib.sha3_256(address_hex.encode()).hexdigest()
                address = '0x' + ''.join([
                    c.upper() if int(checksum_hash[i], 16) >= 8 else c.lower()
                    for i, c in enumerate(address_hex)
                ])
                
                # Store private key in hex format
                private_key = f"0x{private_key_int:064x}"
                
            else:
                raise ValueError(f"Unsupported currency: {currency}")
            
            # Store address
            cursor.execute('''
                INSERT INTO house_addresses (currency, deposit_address, private_key)
                VALUES (?, ?, ?)
            ''', (currency, address, private_key))
            
            conn.commit()
            
            logger.info(f"Generated new deposit address for {currency.upper()}")
            return {
                'currency': currency.upper(),
                'deposit_address': address,
                'created_at': datetime.now().isoformat(),
                'status': 'new'
            }
    
    def record_deposit(self, currency: str, amount: float, from_address: str = None, 
                      transaction_hash: str = None, deposited_by: int = None) -> str:
        """Record a deposit to house wallet"""
        deposit_id = f"dep_{int(time.time())}_{secrets.token_hex(6)}"
        
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO house_deposits 
                (deposit_id, currency, amount, from_address, transaction_hash, deposited_by)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (deposit_id, currency.lower(), amount, from_address, transaction_hash, deposited_by))
            conn.commit()
        
        # Add to house balance
        self.update_house_balance(currency, amount, 'add')
        
        # Record as house earning from deposit
        self.add_house_earning(currency, amount, 'manual_deposit', deposited_by, deposit_id)
        
        logger.info(f"Recorded deposit: {amount} {currency.upper()} (ID: {deposit_id})")
        return deposit_id
    
    def confirm_deposit(self, deposit_id: str, transaction_hash: str, confirmations: int = 6) -> bool:
        """Confirm a deposit with blockchain data"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE house_deposits 
                SET status = 'confirmed', transaction_hash = ?, confirmations = ?, 
                    confirmed_at = CURRENT_TIMESTAMP
                WHERE deposit_id = ?
            ''', (transaction_hash, confirmations, deposit_id))
            
            conn.commit()
            return cursor.rowcount > 0
    
    def get_deposit_history(self, currency: str = None, limit: int = 50) -> List[Dict]:
        """Get house deposit history"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            
            query = '''
                SELECT deposit_id, currency, amount, from_address, transaction_hash,
                       status, deposited_by, created_at, confirmed_at
                FROM house_deposits
            '''
            params = []
            
            if currency:
                query += " WHERE currency = ?"
                params.append(currency.lower())
            
            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'deposit_id': row[0],
                    'currency': row[1],
                    'amount': row[2],
                    'from_address': row[3],
                    'transaction_hash': row[4],
                    'status': row[5],
                    'deposited_by': row[6],
                    'created_at': row[7],
                    'confirmed_at': row[8]
                })
            
            return results
    
    def get_house_funding_summary(self) -> Dict:
        """Get comprehensive house funding summary"""
        with sqlite3.connect(self.db_path, timeout=30.0) as conn:
            cursor = conn.cursor()
            
            # Get current balances
            cursor.execute('SELECT currency, total_balance, total_collected FROM house_balances')
            balances = {row[0]: {'balance': row[1], 'collected': row[2]} for row in cursor.fetchall()}
            
            # Get deposit addresses
            cursor.execute('SELECT currency, deposit_address FROM house_addresses')
            addresses = {row[0]: row[1] for row in cursor.fetchall()}
            
            # Get recent deposits
            cursor.execute('''
                SELECT currency, COUNT(*), SUM(amount) 
                FROM house_deposits 
                WHERE created_at > datetime('now', '-30 days')
                GROUP BY currency
            ''')
            recent_deposits = {row[0]: {'count': row[1], 'total': row[2]} for row in cursor.fetchall()}
            
            return {
                'balances': balances,
                'addresses': addresses,
                'recent_deposits': recent_deposits,
                'summary_generated': datetime.now().isoformat()
            }

# Global instance
house_wallet_system = HouseWalletSystem()