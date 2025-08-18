#!/usr/bin/env python3
"""
Database Connection Utility for RSI Ship Database
Provides PostgreSQL connection management for ship data
"""

import asyncpg
import os
import logging
from contextlib import asynccontextmanager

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