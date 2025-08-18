#!/usr/bin/env python3
"""
Database Connection Utility for Discord Bot
Provides PostgreSQL connection management for all bot operations
"""

import asyncpg
import psycopg2
import os
import logging
from contextlib import asynccontextmanager
from typing import Optional

logger = logging.getLogger(__name__)

@asynccontextmanager
async def get_db_connection():
    """Get a database connection"""
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        raise ValueError("DATABASE_URL environment variable not set")
    
    conn = None
    try:
        conn = await asyncpg.connect(database_url)
        yield conn
    finally:
        if conn:
            await conn.close()

class DatabaseManager:
    """Database manager for Discord bot operations"""
    
    def __init__(self):
        self.use_postgresql = True
        self.database_url = os.getenv('DATABASE_URL')
        if not self.database_url:
            logger.warning("DATABASE_URL not found, using SQLite fallback")
            self.use_postgresql = False
    
    def execute_query(self, query: str, params: tuple = None, fetch: bool = False):
        """Execute a query with optional parameters"""
        if not self.use_postgresql:
            logger.warning("PostgreSQL not available, skipping query")
            return None
            
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    if params:
                        cursor.execute(query, params)
                    else:
                        cursor.execute(query)
                    
                    if fetch:
                        return cursor.fetchall()
                    conn.commit()
                    return cursor.rowcount
        except Exception as e:
            logger.error(f"Database query failed: {e}")
            return None
    
    def fetchone(self, query: str, params: tuple = None):
        """Fetch a single row"""
        if not self.use_postgresql:
            return None
            
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    if params:
                        cursor.execute(query, params)
                    else:
                        cursor.execute(query)
                    return cursor.fetchone()
        except Exception as e:
            logger.error(f"Database fetchone failed: {e}")
            return None
    
    def fetchall(self, query: str, params: tuple = None):
        """Fetch all rows"""
        if not self.use_postgresql:
            return []
            
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    if params:
                        cursor.execute(query, params)
                    else:
                        cursor.execute(query)
                    return cursor.fetchall()
        except Exception as e:
            logger.error(f"Database fetchall failed: {e}")
            return []

# Create global instance
db_manager = DatabaseManager()