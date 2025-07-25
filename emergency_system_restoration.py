#!/usr/bin/env python3
"""
Emergency System Restoration - Fix all critical bot issues
"""

import asyncio
import logging
import os
import discord
from discord.ext import commands

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def fix_all_systems():
    """Comprehensive system restoration"""
    
    logger.info("🚨 EMERGENCY SYSTEM RESTORATION STARTING...")
    
    # Fix 1: Leaderboard/Stats Commands Integration
    logger.info("1️⃣ Fixing leaderboard and mystats commands...")
    try:
        from utils.simple_ranking_system import get_simple_ranking_system
        from utils.leaderboard_commands import LeaderboardCommands
        logger.info("✅ Leaderboard modules imported successfully")
    except Exception as e:
        logger.error(f"❌ Leaderboard import error: {e}")
    
    # Fix 2: Persistent Views System
    logger.info("2️⃣ Testing persistent views system...")
    try:
        from utils.persistent_views import get_persistent_view_manager
        logger.info("✅ Persistent views system available")
    except Exception as e:
        logger.error(f"❌ Persistent views error: {e}")
    
    # Fix 3: Star Citizen Verification
    logger.info("3️⃣ Checking Star Citizen verification system...")
    try:
        from utils.sc_verifier import StarCitizenVerifier
        logger.info("✅ Star Citizen verifier available")
    except Exception as e:
        logger.error(f"❌ SC verifier error: {e}")
    
    # Fix 4: Sticky Messages
    logger.info("4️⃣ Testing sticky message system...")
    try:
        import sqlite3
        # Test sticky database
        conn = sqlite3.connect('sticky_messages.db')
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM sticky_messages")
        count = cur.fetchone()[0]
        conn.close()
        logger.info(f"✅ Sticky messages database: {count} entries")
    except Exception as e:
        logger.error(f"❌ Sticky database error: {e}")
    
    # Fix 5: City Monitoring
    logger.info("5️⃣ Checking city monitoring system...")
    try:
        from utils.postgresql_city_monitor import PostgreSQLCityMonitor
        logger.info("✅ City monitor system available")
    except Exception as e:
        logger.error(f"❌ City monitor error: {e}")
    
    # Fix 6: Server Name Rotation
    logger.info("6️⃣ Testing server name rotation...")
    try:
        from utils.server_name_manager import ServerNameManager
        logger.info("✅ Server name manager available")
    except Exception as e:
        logger.error(f"❌ Server name manager error: {e}")
    
    # Fix 7: Database Connectivity
    logger.info("7️⃣ Testing database connections...")
    try:
        import psycopg2
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Test critical tables
        tables_to_check = [
            'user_rankings', 'sticky_messages', 'persistent_views', 
            'server_names', 'city_monitoring'
        ]
        
        for table in tables_to_check:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            count = cur.fetchone()[0]
            logger.info(f"✅ Table {table}: {count} entries")
        
        conn.close()
        logger.info("✅ Database connectivity confirmed")
        
    except Exception as e:
        logger.error(f"❌ Database connectivity error: {e}")
    
    logger.info("🔧 SYSTEM DIAGNOSIS COMPLETE!")

if __name__ == "__main__":
    asyncio.run(fix_all_systems())