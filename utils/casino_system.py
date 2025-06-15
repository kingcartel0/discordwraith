"""
Comprehensive Casino System with Cryptocurrency Integration
Features: Games, Bitcoin/Ethereum deposits/withdrawals, balance management, security
"""

import asyncio
import aiohttp
import json
import logging
import random
import sqlite3
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import hashlib
import secrets
from decimal import Decimal, ROUND_DOWN

logger = logging.getLogger(__name__)

class CryptoCasinoSystem:
    """Advanced cryptocurrency casino with real blockchain integration"""
    
    def __init__(self):
        self.db_path = "casino.db"
        self.init_database()
        
        # Game settings
        self.games = {
            'blackjack': {'min_bet': 0.0001, 'max_bet': 1.0, 'house_edge': 0.005},
            'roulette': {'min_bet': 0.0001, 'max_bet': 0.5, 'house_edge': 0.027},
            'slots': {'min_bet': 0.0001, 'max_bet': 0.2, 'house_edge': 0.05},
            'dice': {'min_bet': 0.0001, 'max_bet': 1.0, 'house_edge': 0.01},
            'coinflip': {'min_bet': 0.0001, 'max_bet': 0.5, 'house_edge': 0.02}
        }
        
        # Cryptocurrency APIs
        self.crypto_apis = {
            'btc': 'https://api.blockchain.info/v2/receive',
            'eth': 'https://api.etherscan.io/api'
        }
        
    def init_database(self):
        """Initialize casino database with all required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # User accounts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS casino_users (
                user_id INTEGER PRIMARY KEY,
                btc_balance REAL DEFAULT 0.0,
                eth_balance REAL DEFAULT 0.0,
                total_wagered REAL DEFAULT 0.0,
                total_won REAL DEFAULT 0.0,
                games_played INTEGER DEFAULT 0,
                vip_level INTEGER DEFAULT 0,
                is_activated BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Crypto wallets table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS crypto_wallets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                currency TEXT,
                address TEXT UNIQUE,
                private_key TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES casino_users (user_id)
            )
        ''')
        
        # Transactions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                transaction_type TEXT,
                currency TEXT,
                amount REAL,
                address TEXT,
                tx_hash TEXT,
                status TEXT DEFAULT 'pending',
                confirmations INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES casino_users (user_id)
            )
        ''')
        
        # Game history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS game_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                game_type TEXT,
                bet_amount REAL,
                currency TEXT,
                result TEXT,
                payout REAL DEFAULT 0.0,
                house_edge REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES casino_users (user_id)
            )
        ''')
        
        # Casino settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS casino_settings (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Authorized users table (for real money mode)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS authorized_users (
                user_id INTEGER PRIMARY KEY,
                authorized_by INTEGER,
                authorized_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notes TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Casino database initialized successfully")
    
    def get_user_account(self, user_id: int) -> Optional[Dict]:
        """Get user casino account or create if doesn't exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM casino_users WHERE user_id = ?', (user_id,))
        account = cursor.fetchone()
        
        if not account:
            # Create new account
            cursor.execute('''
                INSERT INTO casino_users (user_id) VALUES (?)
            ''', (user_id,))
            conn.commit()
            
            cursor.execute('SELECT * FROM casino_users WHERE user_id = ?', (user_id,))
            account = cursor.fetchone()
        
        conn.close()
        
        if account:
            return {
                'user_id': account[0],
                'btc_balance': account[1],
                'eth_balance': account[2],
                'total_wagered': account[3],
                'total_won': account[4],
                'games_played': account[5],
                'vip_level': account[6],
                'is_activated': bool(account[7]),
                'created_at': account[8],
                'last_active': account[9]
            }
        return None
    
    def update_user_balance(self, user_id: int, currency: str, amount: float, operation: str = 'add'):
        """Update user balance for specified currency"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if operation == 'add':
            cursor.execute(f'''
                UPDATE casino_users 
                SET {currency}_balance = {currency}_balance + ?, 
                    last_active = CURRENT_TIMESTAMP 
                WHERE user_id = ?
            ''', (amount, user_id))
        elif operation == 'subtract':
            cursor.execute(f'''
                UPDATE casino_users 
                SET {currency}_balance = {currency}_balance - ?, 
                    last_active = CURRENT_TIMESTAMP 
                WHERE user_id = ? AND {currency}_balance >= ?
            ''', (amount, user_id, amount))
        
        conn.commit()
        conn.close()
    
    def is_user_authorized(self, user_id: int) -> bool:
        """Check if user is authorized for real money gambling"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT user_id FROM authorized_users WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        
        conn.close()
        return result is not None
    
    def authorize_user(self, user_id: int, authorized_by: int, notes: str = ""):
        """Authorize user for real money gambling"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO authorized_users (user_id, authorized_by, notes) 
            VALUES (?, ?, ?)
        ''', (user_id, authorized_by, notes))
        
        # Activate user account
        cursor.execute('''
            UPDATE casino_users SET is_activated = TRUE WHERE user_id = ?
        ''', (user_id,))
        
        conn.commit()
        conn.close()
    
    async def generate_crypto_address(self, user_id: int, currency: str) -> str:
        """Generate new cryptocurrency deposit address"""
        # This is a simplified implementation
        # In production, use proper crypto wallet APIs like BitGo, Coinbase Commerce, etc.
        
        if currency.lower() == 'btc':
            # Generate Bitcoin address (simplified)
            address = f"bc1q{secrets.token_hex(20)}"
        elif currency.lower() == 'eth':
            # Generate Ethereum address (simplified)
            address = f"0x{secrets.token_hex(20)}"
        else:
            raise ValueError("Unsupported currency")
        
        # Store in database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO crypto_wallets (user_id, currency, address) 
            VALUES (?, ?, ?)
        ''', (user_id, currency.upper(), address))
        
        conn.commit()
        conn.close()
        
        return address
    
    async def check_crypto_balance(self, address: str, currency: str) -> float:
        """Check cryptocurrency balance for address"""
        try:
            if currency.lower() == 'btc':
                async with aiohttp.ClientSession() as session:
                    url = f"https://api.blockcypher.com/v1/btc/main/addrs/{address}/balance"
                    async with session.get(url) as response:
                        if response.status == 200:
                            data = await response.json()
                            return data.get('balance', 0) / 100000000  # Convert satoshis to BTC
            
            elif currency.lower() == 'eth':
                async with aiohttp.ClientSession() as session:
                    url = f"https://api.etherscan.io/api?module=account&action=balance&address={address}&tag=latest&apikey=YourApiKeyToken"
                    async with session.get(url) as response:
                        if response.status == 200:
                            data = await response.json()
                            return int(data.get('result', 0)) / 1000000000000000000  # Convert wei to ETH
            
        except Exception as e:
            logger.error(f"Error checking {currency} balance: {e}")
        
        return 0.0
    
    async def process_deposit(self, user_id: int, currency: str, amount: float, tx_hash: str):
        """Process cryptocurrency deposit"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Record transaction
        cursor.execute('''
            INSERT INTO transactions (user_id, transaction_type, currency, amount, tx_hash, status) 
            VALUES (?, 'deposit', ?, ?, ?, 'completed')
        ''', (user_id, currency.upper(), amount, tx_hash))
        
        # Update user balance
        self.update_user_balance(user_id, currency.lower(), amount, 'add')
        
        conn.commit()
        conn.close()
        
        logger.info(f"Processed {currency} deposit of {amount} for user {user_id}")
    
    async def process_withdrawal(self, user_id: int, currency: str, amount: float, address: str) -> str:
        """Process cryptocurrency withdrawal"""
        account = self.get_user_account(user_id)
        balance_key = f"{currency.lower()}_balance"
        
        if not account or account[balance_key] < amount:
            raise ValueError("Insufficient balance")
        
        # Generate transaction hash (simplified)
        tx_hash = f"tx_{secrets.token_hex(16)}"
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Record withdrawal transaction
        cursor.execute('''
            INSERT INTO transactions (user_id, transaction_type, currency, amount, address, tx_hash, status) 
            VALUES (?, 'withdrawal', ?, ?, ?, ?, 'pending')
        ''', (user_id, currency.upper(), amount, address, tx_hash))
        
        # Subtract from user balance
        self.update_user_balance(user_id, currency.lower(), amount, 'subtract')
        
        conn.commit()
        conn.close()
        
        logger.info(f"Processed {currency} withdrawal of {amount} for user {user_id}")
        return tx_hash
    
    def play_blackjack(self, user_id: int, bet_amount: float, currency: str) -> Dict:
        """Play blackjack game"""
        deck = list(range(1, 14)) * 4  # A, 2-10, J, Q, K
        random.shuffle(deck)
        
        # Deal initial cards
        player_cards = [deck.pop(), deck.pop()]
        dealer_cards = [deck.pop(), deck.pop()]
        
        def card_value(cards):
            value = 0
            aces = 0
            for card in cards:
                if card == 1:  # Ace
                    aces += 1
                    value += 11
                elif card > 10:  # Face cards
                    value += 10
                else:
                    value += card
            
            # Adjust for aces
            while value > 21 and aces > 0:
                value -= 10
                aces -= 1
            
            return value
        
        player_value = card_value(player_cards)
        dealer_value = card_value(dealer_cards)
        
        # Simplified game logic
        if player_value == 21:
            result = "blackjack"
            payout = bet_amount * 2.5
        elif player_value > 21:
            result = "bust"
            payout = 0
        else:
            # Dealer plays
            while dealer_value < 17:
                dealer_cards.append(deck.pop())
                dealer_value = card_value(dealer_cards)
            
            if dealer_value > 21 or player_value > dealer_value:
                result = "win"
                payout = bet_amount * 2
            elif player_value == dealer_value:
                result = "push"
                payout = bet_amount
            else:
                result = "lose"
                payout = 0
        
        # Record game
        self.record_game(user_id, 'blackjack', bet_amount, currency, result, payout)
        
        return {
            'result': result,
            'payout': payout,
            'player_cards': player_cards,
            'dealer_cards': dealer_cards,
            'player_value': player_value,
            'dealer_value': dealer_value
        }
    
    def play_dice(self, user_id: int, bet_amount: float, currency: str, target: int, over_under: str) -> Dict:
        """Play dice game"""
        roll = random.randint(1, 100)
        
        if over_under == "over":
            win = roll > target
            multiplier = 99 / (99 - target)
        else:
            win = roll < target
            multiplier = 99 / (target - 1)
        
        if win:
            payout = bet_amount * multiplier * 0.99  # 1% house edge
            result = "win"
        else:
            payout = 0
            result = "lose"
        
        self.record_game(user_id, 'dice', bet_amount, currency, result, payout)
        
        return {
            'result': result,
            'payout': payout,
            'roll': roll,
            'target': target,
            'over_under': over_under,
            'win': win
        }
    
    def play_coinflip(self, user_id: int, bet_amount: float, currency: str, choice: str) -> Dict:
        """Play coinflip game"""
        flip = random.choice(['heads', 'tails'])
        
        if choice.lower() == flip:
            result = "win"
            payout = bet_amount * 1.98  # 2% house edge
        else:
            result = "lose"
            payout = 0
        
        self.record_game(user_id, 'coinflip', bet_amount, currency, result, payout)
        
        return {
            'result': result,
            'payout': payout,
            'flip': flip,
            'choice': choice.lower()
        }
    
    def play_slots(self, user_id: int, bet_amount: float, currency: str) -> Dict:
        """Play slot machine"""
        symbols = ['🍒', '🍋', '🍊', '🍇', '⭐', '💎', '7️⃣']
        weights = [30, 25, 20, 15, 7, 2, 1]  # Higher numbers = more common
        
        reels = []
        for _ in range(3):
            reel = random.choices(symbols, weights=weights)[0]
            reels.append(reel)
        
        # Calculate payout
        if reels[0] == reels[1] == reels[2]:  # Three of a kind
            symbol_multipliers = {
                '🍒': 5, '🍋': 8, '🍊': 10, '🍇': 15,
                '⭐': 25, '💎': 50, '7️⃣': 100
            }
            multiplier = symbol_multipliers.get(reels[0], 5)
            payout = bet_amount * multiplier
            result = "jackpot"
        elif reels[0] == reels[1] or reels[1] == reels[2] or reels[0] == reels[2]:  # Two of a kind
            payout = bet_amount * 2
            result = "win"
        else:
            payout = 0
            result = "lose"
        
        self.record_game(user_id, 'slots', bet_amount, currency, result, payout)
        
        return {
            'result': result,
            'payout': payout,
            'reels': reels
        }
    
    def record_game(self, user_id: int, game_type: str, bet_amount: float, currency: str, result: str, payout: float):
        """Record game in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        house_edge = self.games.get(game_type, {}).get('house_edge', 0.05)
        
        cursor.execute('''
            INSERT INTO game_history (user_id, game_type, bet_amount, currency, result, payout, house_edge) 
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, game_type, bet_amount, currency, result, payout, house_edge))
        
        # Update user stats
        cursor.execute('''
            UPDATE casino_users 
            SET total_wagered = total_wagered + ?, 
                total_won = total_won + ?, 
                games_played = games_played + 1,
                last_active = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (bet_amount, payout, user_id))
        
        # Update balance
        net_change = payout - bet_amount
        if net_change != 0:
            self.update_user_balance(user_id, currency.lower(), abs(net_change), 'add' if net_change > 0 else 'subtract')
        
        conn.commit()
        conn.close()
    
    def get_user_stats(self, user_id: int) -> Dict:
        """Get comprehensive user statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT COUNT(*), SUM(bet_amount), SUM(payout) 
            FROM game_history WHERE user_id = ?
        ''', (user_id,))
        
        stats = cursor.fetchone()
        
        cursor.execute('''
            SELECT game_type, COUNT(*), SUM(bet_amount), SUM(payout) 
            FROM game_history WHERE user_id = ? 
            GROUP BY game_type
        ''', (user_id,))
        
        game_stats = cursor.fetchall()
        
        conn.close()
        
        return {
            'total_games': stats[0] or 0,
            'total_wagered': stats[1] or 0,
            'total_won': stats[2] or 0,
            'net_profit': (stats[2] or 0) - (stats[1] or 0),
            'game_breakdown': {
                row[0]: {
                    'games': row[1],
                    'wagered': row[2],
                    'won': row[3],
                    'profit': row[3] - row[2]
                } for row in game_stats
            }
        }
    
    def get_transaction_history(self, user_id: int, limit: int = 10) -> List[Dict]:
        """Get user transaction history"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT transaction_type, currency, amount, status, created_at, tx_hash 
            FROM transactions WHERE user_id = ? 
            ORDER BY created_at DESC LIMIT ?
        ''', (user_id, limit))
        
        transactions = []
        for row in cursor.fetchall():
            transactions.append({
                'type': row[0],
                'currency': row[1],
                'amount': row[2],
                'status': row[3],
                'created_at': row[4],
                'tx_hash': row[5]
            })
        
        conn.close()
        return transactions

# Global casino system instance
casino_system = CryptoCasinoSystem()