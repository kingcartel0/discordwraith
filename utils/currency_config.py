"""
Bot-wide Currency Configuration System
Allows customization of all currency names, symbols, and display formatting
"""

import sqlite3
import json
import logging
from typing import Dict, Optional, Tuple

logger = logging.getLogger(__name__)

class CurrencyConfig:
    """Centralized currency configuration system"""
    
    def __init__(self):
        self.db_path = "currency_config.db"
        self.init_database()
        self.cache = {}
        self.load_cache()
    
    def init_database(self):
        """Initialize currency configuration database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Currency configuration table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS currency_config (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    config_key TEXT UNIQUE NOT NULL,
                    config_value TEXT NOT NULL,
                    description TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            ''')
            
            # Insert default currency configuration
            default_config = [
                ('primary_currency_name', 'CARTEL Dollars', 'Primary currency display name'),
                ('primary_currency_symbol', '₿', 'Primary currency symbol'),
                ('primary_currency_code', 'primary_currency', 'Primary currency database code'),
                ('secondary_currency_name', 'CARTEL Tokens', 'Secondary currency display name'),
                ('secondary_currency_symbol', '🔹', 'Secondary currency symbol'),
                ('secondary_currency_code', 'secondary_currency', 'Secondary currency database code'),
                ('currency_precision', '8', 'Number of decimal places to show'),
                ('currency_emoji', '💰', 'Default currency emoji for embeds'),
                ('custom_currency_emoji', '', 'Custom server emoji for currency (e.g., <:custom:123456789>)'),
                ('currency_theme', 'CARTEL', 'Currency theme name'),
                ('show_currency_icons', 'true', 'Whether to show currency icons in displays')
            ]
            
            for key, value, description in default_config:
                cursor.execute('''
                    INSERT OR IGNORE INTO currency_config (config_key, config_value, description, created_at, updated_at)
                    VALUES (?, ?, ?, datetime('now'), datetime('now'))
                ''', (key, value, description))
            
            conn.commit()
            conn.close()
            logger.info("Currency configuration database initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing currency config database: {e}")
            raise
    
    def load_cache(self):
        """Load configuration into cache"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT config_key, config_value FROM currency_config')
            results = cursor.fetchall()
            
            for key, value in results:
                self.cache[key] = value
            
            conn.close()
            logger.info(f"Loaded {len(self.cache)} currency configuration items")
            
        except Exception as e:
            logger.error(f"Error loading currency config cache: {e}")
            self.cache = {}
    
    def get_config(self, key: str, default: str = None) -> str:
        """Get configuration value"""
        return self.cache.get(key, default)
    
    def set_config(self, key: str, value: str, description: str = None):
        """Set configuration value"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO currency_config (config_key, config_value, description, created_at, updated_at)
                VALUES (?, ?, ?, 
                    COALESCE((SELECT created_at FROM currency_config WHERE config_key = ?), datetime('now')),
                    datetime('now'))
            ''', (key, value, description, key))
            
            conn.commit()
            conn.close()
            
            # Update cache
            self.cache[key] = value
            logger.info(f"Updated currency config: {key} = {value}")
            
        except Exception as e:
            logger.error(f"Error setting currency config: {e}")
            raise
    
    def get_primary_currency_name(self) -> str:
        """Get primary currency display name"""
        return self.get_config('primary_currency_name', 'CARTEL Dollars')
    
    def get_primary_currency_symbol(self) -> str:
        """Get primary currency symbol"""
        return self.get_config('primary_currency_symbol', '₿')
    
    def get_primary_currency_code(self) -> str:
        """Get primary currency database code"""
        return self.get_config('primary_currency_code', 'fake_btc')
    
    def get_secondary_currency_name(self) -> str:
        """Get secondary currency display name"""
        return self.get_config('secondary_currency_name', 'CARTEL Ethereum')
    
    def get_secondary_currency_symbol(self) -> str:
        """Get secondary currency symbol"""
        return self.get_config('secondary_currency_symbol', 'Ξ')
    
    def get_secondary_currency_code(self) -> str:
        """Get secondary currency database code"""
        return self.get_config('secondary_currency_code', 'fake_eth')
    
    def get_currency_precision(self) -> int:
        """Get number of decimal places to show"""
        return int(self.get_config('currency_precision', '8'))
    
    def get_currency_emoji(self) -> str:
        """Get currency emoji (custom server emoji or default)"""
        custom_emoji = self.get_config('custom_currency_emoji', '')
        if custom_emoji.strip():
            return custom_emoji
        return self.get_config('currency_emoji', '💰')
    
    def get_currency_theme(self) -> str:
        """Get currency theme name"""
        return self.get_config('currency_theme', 'CARTEL')
    
    def should_show_currency_icons(self) -> bool:
        """Check if currency icons should be shown"""
        return self.get_config('show_currency_icons', 'true').lower() == 'true'
    
    def format_currency(self, amount: float, currency_code: str, show_symbol: bool = True) -> str:
        """Format currency amount with proper symbol and precision"""
        precision = self.get_currency_precision()
        
        # Map currency code to symbol
        if currency_code in ['fake_btc', 'btc']:
            symbol = self.get_primary_currency_symbol()
        elif currency_code in ['fake_eth', 'eth']:
            symbol = self.get_secondary_currency_symbol()
        else:
            symbol = self.get_primary_currency_symbol()
        
        # Format amount
        if show_symbol:
            return f"{symbol}{amount:.{precision}f}"
        else:
            return f"{amount:.{precision}f}"
    
    def format_currency_name(self, currency_code: str) -> str:
        """Get formatted currency name"""
        if currency_code in ['fake_btc', 'btc']:
            return self.get_primary_currency_name()
        elif currency_code in ['fake_eth', 'eth']:
            return self.get_secondary_currency_name()
        else:
            return self.get_primary_currency_name()
    
    def get_combined_balance_display(self, balances: Dict[str, float]) -> str:
        """Format combined balance display"""
        primary_code = self.get_primary_currency_code()
        secondary_code = self.get_secondary_currency_code()
        
        primary_balance = balances.get(primary_code, 0.0)
        secondary_balance = balances.get(secondary_code, 0.0)
        
        # Calculate total in primary currency (assuming 1:1 ratio for display)
        total = primary_balance + secondary_balance
        
        lines = []
        lines.append(f"**Total {self.get_primary_currency_name()}:** {self.format_currency(total, primary_code)}")
        
        if primary_balance > 0:
            lines.append(f"└ {self.get_primary_currency_name()}: {self.format_currency(primary_balance, primary_code)}")
        
        if secondary_balance > 0:
            lines.append(f"└ {self.get_secondary_currency_name()}: {self.format_currency(secondary_balance, secondary_code)}")
        
        return '\n'.join(lines)
    
    def get_all_config(self) -> Dict[str, str]:
        """Get all configuration values"""
        return self.cache.copy()
    
    def reset_to_defaults(self):
        """Reset configuration to default values"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Delete all configuration
            cursor.execute('DELETE FROM currency_config')
            
            # Re-insert defaults
            default_config = [
                ('primary_currency_name', 'CARTEL Dollars', 'Primary currency display name'),
                ('primary_currency_symbol', '₿', 'Primary currency symbol'),
                ('primary_currency_code', 'fake_btc', 'Primary currency database code'),
                ('secondary_currency_name', 'CARTEL Ethereum', 'Secondary currency display name'),
                ('secondary_currency_symbol', 'Ξ', 'Secondary currency symbol'),
                ('secondary_currency_code', 'fake_eth', 'Secondary currency database code'),
                ('currency_precision', '8', 'Number of decimal places to show'),
                ('currency_emoji', '💰', 'Default currency emoji for embeds'),
                ('currency_theme', 'CARTEL', 'Currency theme name'),
                ('show_currency_icons', 'true', 'Whether to show currency icons in displays')
            ]
            
            for key, value, description in default_config:
                cursor.execute('''
                    INSERT INTO currency_config (config_key, config_value, description, created_at, updated_at)
                    VALUES (?, ?, ?, datetime('now'), datetime('now'))
                ''', (key, value, description))
            
            conn.commit()
            conn.close()
            
            # Reload cache
            self.load_cache()
            logger.info("Currency configuration reset to defaults")
            
        except Exception as e:
            logger.error(f"Error resetting currency config: {e}")
            raise

# Global instance
currency_config = CurrencyConfig()