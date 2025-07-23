"""
Bot-wide Currency Configuration System
Allows customization of all currency names, symbols, and display formatting
"""

import sqlite3
import json
import logging
import os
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
        """Initialize currency configuration database with PostgreSQL"""
        try:
            # Use PostgreSQL instead of SQLite
            database_url = os.environ.get('DATABASE_URL')
            if not database_url:
                logger.warning("DATABASE_URL not found, falling back to SQLite")
                self._init_sqlite_fallback()
                return
            
            import psycopg2
            conn = psycopg2.connect(database_url)
            cursor = conn.cursor()

            # Currency configuration table (PostgreSQL already created via SQL)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS currency_config (
                    id SERIAL PRIMARY KEY,
                    config_key TEXT UNIQUE NOT NULL,
                    config_value TEXT NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Insert default currency configuration (SINGLE CURRENCY SYSTEM)
            default_config = [
                ('currency_name', 'CARTEL Dollars', 'Currency display name'),
                ('currency_symbol', '₿', 'Currency symbol'),
                ('currency_precision', '8', 'Number of decimal places to show'),
                ('currency_emoji', '$', 'Default currency emoji for embeds'),
                ('custom_currency_emoji', '', 'Custom server emoji for currency (e.g., <:custom:123456789>)'),
                ('currency_theme', 'CARTEL', 'Currency theme name'),
                ('show_currency_icons', 'true', 'Whether to show currency icons in displays')
            ]

            for key, value, description in default_config:
                cursor.execute('''
                    INSERT INTO currency_config (config_key, config_value, description)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (config_key) DO NOTHING
                ''', (key, value, description))

            conn.commit()
            conn.close()
            logger.info("Currency configuration database initialized successfully")

        except Exception as e:
            logger.error(f"Error initializing PostgreSQL currency config: {e}")
            # Fallback to SQLite
            self._init_sqlite_fallback()

    def _init_sqlite_fallback(self):
        """Initialize SQLite fallback for currency configuration"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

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

            default_config = [
                ('currency_name', 'CARTEL Dollars', 'Currency display name'),
                ('currency_symbol', '₿', 'Currency symbol'),
                ('currency_precision', '8', 'Number of decimal places to show'),
                ('currency_emoji', '$', 'Default currency emoji for embeds'),
                ('custom_currency_emoji', '', 'Custom server emoji for currency'),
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
            logger.info("Currency configuration SQLite fallback initialized")

        except Exception as e:
            logger.error(f"Error initializing SQLite currency config: {e}")
            raise

    def load_cache(self):
        """Load configuration into cache from PostgreSQL or SQLite"""
        try:
            # Try PostgreSQL first
            database_url = os.environ.get('DATABASE_URL')
            if database_url:
                import psycopg2
                conn = psycopg2.connect(database_url)
                cursor = conn.cursor()
                cursor.execute('SELECT config_key, config_value FROM currency_config')
                results = cursor.fetchall()
                conn.close()
                
                for key, value in results:
                    self.cache[key] = value
                logger.info(f"Loaded {len(results)} currency configuration items")
                return
                
        except Exception as e:
            logger.warning(f"PostgreSQL currency config load failed: {e}, trying SQLite")
        
        # Fallback to SQLite
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('SELECT config_key, config_value FROM currency_config')
            results = cursor.fetchall()
            conn.close()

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

    def get_currency_name(self, guild_id: int = 0) -> str:
        """Get THE currency display name"""
        return self.get_config('currency_name', 'CARTEL Dollars')

    def get_currency_symbol(self) -> str:
        """Get THE currency symbol"""
        return self.get_config('currency_symbol', '₿')

    # Legacy compatibility methods - all return the same single currency
    def get_primary_currency_name(self) -> str:
        """Get THE currency display name (legacy)"""
        return self.get_currency_name()

    def get_primary_currency_symbol(self) -> str:
        """Get THE currency symbol (legacy)"""
        return self.get_currency_symbol()

    def get_primary_currency_code(self) -> str:
        """Get THE currency database code (legacy)"""
        return 'currency'

    def get_secondary_currency_name(self) -> str:
        """Get THE currency display name (legacy)"""
        return self.get_currency_name()

    def get_secondary_currency_symbol(self) -> str:
        """Get THE currency symbol (legacy)"""
        return self.get_currency_symbol()

    def get_secondary_currency_code(self) -> str:
        """Get THE currency database code (legacy)"""
        return 'currency'

    def get_currency_precision(self) -> int:
        """Get number of decimal places to show"""
        return int(self.get_config('currency_precision', '8'))

    def get_currency_emoji(self) -> str:
        """Get currency symbol (NO EMOJIS - returns text symbol only)"""
        return '$'  # Always return text symbol, no emojis

    def get_currency_theme(self) -> str:
        """Get currency theme name"""
        return self.get_config('currency_theme', 'CARTEL')

    def should_show_currency_icons(self) -> bool:
        """Check if currency icons should be shown"""
        return self.get_config('show_currency_icons', 'true').lower() == 'true'

    def format_currency(self, amount: float, currency_code: str = None, show_symbol: bool = True) -> str:
        """Format currency amount with proper symbol and precision"""
        precision = self.get_currency_precision()
        symbol = self.get_currency_symbol()

        # Format amount with THE currency
        if show_symbol:
            return f"{symbol}{amount:.{precision}f}"
        else:
            return f"{amount:.{precision}f}"

    def format_currency_name(self, currency_code: str = None) -> str:
        """Get THE currency name"""
        return self.get_currency_name()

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

            # Re-insert defaults (SINGLE CURRENCY SYSTEM)
            default_config = [
                ('currency_name', 'CARTEL Dollars', 'Currency display name'),
                ('currency_symbol', '₿', 'Currency symbol'),
                ('currency_precision', '8', 'Number of decimal places to show'),
                ('currency_emoji', '$', 'Default currency emoji for embeds'),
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