"""
Centralized database connection manager for PostgreSQL.
This module provides a unified interface for all database operations.
"""

import os
import logging
import psycopg2
from psycopg2.extras import RealDictCursor, Json
from typing import Optional, Any, Dict, List, Union
import sqlite3
from contextlib import contextmanager

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv('DATABASE_URL')

class DatabaseManager:
    """Centralized database connection manager"""
    
    def __init__(self):
        self.database_url = DATABASE_URL
        self.use_postgresql = bool(self.database_url)
        
        if not self.use_postgresql:
            logger.warning("DATABASE_URL not found - PostgreSQL unavailable")
        else:
            # Test connection on initialization
            try:
                with self.get_connection() as conn:
                    logger.info("PostgreSQL connection verified successfully")
            except Exception as e:
                logger.error(f"PostgreSQL connection test failed: {e}")
                # Don't raise here, let individual operations handle failures
    
    @contextmanager
    def get_connection(self):
        """Get database connection with automatic cleanup"""
        if self.use_postgresql:
            conn = None
            try:
                conn = psycopg2.connect(self.database_url)
                yield conn
            except Exception as e:
                if conn:
                    conn.rollback()
                logger.error(f"PostgreSQL connection error: {e}")
                raise
            finally:
                if conn:
                    conn.close()
        else:
            # This should not happen since we have DATABASE_URL
            logger.error("PostgreSQL connection required but DATABASE_URL not available")
            raise Exception("Database connection unavailable")
    
    @contextmanager 
    def get_cursor(self, dict_cursor=True):
        """Get database cursor with automatic cleanup"""
        with self.get_connection() as conn:
            cursor = None
            try:
                if dict_cursor:
                    cursor = conn.cursor(cursor_factory=RealDictCursor)
                else:
                    cursor = conn.cursor()
                yield cursor, conn
                conn.commit()
            except Exception as e:
                conn.rollback()
                logger.error(f"Database operation error: {e}")
                raise
            finally:
                if cursor:
                    cursor.close()
    
    def execute_query(self, query: str, params: tuple = None, fetch_one=False, fetch_all=False):
        """Execute a query and return results"""
        try:
            with self.get_cursor() as (cursor, conn):
                cursor.execute(query, params or ())
                
                if fetch_one:
                    result = cursor.fetchone()
                    return dict(result) if result else None
                elif fetch_all:
                    results = cursor.fetchall()
                    return [dict(row) for row in results] if results else []
                else:
                    return cursor.rowcount
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            logger.error(f"Query: {query}")
            logger.error(f"Params: {params}")
            raise
    
    def execute_many(self, query: str, params_list: List[tuple]):
        """Execute a query with multiple parameter sets"""
        try:
            with self.get_cursor() as (cursor, conn):
                cursor.executemany(query, params_list)
                return cursor.rowcount
        except Exception as e:
            logger.error(f"Batch query execution failed: {e}")
            raise
    
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists"""
        try:
            query = """
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = %s
                );
            """
            result = self.execute_query(query, (table_name,), fetch_one=True)
            return result['exists'] if result else False
        except Exception as e:
            logger.error(f"Error checking table existence: {e}")
            return False
    
    def get_table_info(self, table_name: str) -> List[Dict]:
        """Get information about table columns"""
        try:
            query = """
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = %s
                ORDER BY ordinal_position;
            """
            return self.execute_query(query, (table_name,), fetch_all=True)
        except Exception as e:
            logger.error(f"Error getting table info: {e}")
            return []

# Global database manager instance
db_manager = DatabaseManager()

def get_db_connection():
    """Compatibility function for existing code"""
    return db_manager.get_connection()

def execute_sql(query: str, params: tuple = None, fetch_one=False, fetch_all=False):
    """Compatibility function for existing code"""
    return db_manager.execute_query(query, params, fetch_one, fetch_all)

# Validation functions
def ensure_required_tables():
    """Ensure all required tables exist"""
    required_tables = [
        'verified_users', 'currency_configs', 'user_currencies', 
        'casino_games', 'casino_authorization', 'crypto_wallets',
        'crypto_transactions', 'crypto_gift_drops', 'persistent_views',
        'bot_licenses', 'lootbox_items', 'lootbox_openings',
        'sc_ship_tracking', 'sc_update_tracking', 'system_logs',
        'error_tracking'
    ]
    
    missing_tables = []
    for table in required_tables:
        if not db_manager.table_exists(table):
            missing_tables.append(table)
    
    if missing_tables:
        logger.warning(f"Missing tables: {missing_tables}")
        logger.info("Run fix_database_connections.py to create missing tables")
        return False
    
    logger.info("All required database tables are present")
    return True

# Initialize on import
if DATABASE_URL:
    logger.info("Database connection manager initialized with PostgreSQL")
    # Run table check
    try:
        ensure_required_tables()
    except Exception as e:
        logger.error(f"Error checking database tables: {e}")
else:
    logger.error("DATABASE_URL environment variable required")