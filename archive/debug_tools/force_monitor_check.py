#!/usr/bin/env python3

import asyncio
import sys
import os
import discord
from discord.ext import commands
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def trigger_monitoring_check():
    """Force trigger the monitoring check for the running bot"""
    
    # Connect to Discord bot (since we can't directly access the running instance)
    # We'll use the /telegram-monitor command to force a check
    
    logger.info("This script will help debug the monitoring system.")
    logger.info("The monitoring system runs every 5 minutes automatically.")
    logger.info("You can also use the Discord command '/telegram-monitor check somberwraith' to manually trigger a check.")
    
    # Check the current database state
    import sqlite3
    
    db_path = "telegram_username_monitor.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check current tracking status
    cursor.execute('SELECT username, status, last_checked FROM username_tracking WHERE username = "somberwraith"')
    result = cursor.fetchone()
    
    if result:
        logger.info(f"Current tracking status: {result[0]} - {result[1]} (last checked: {result[2]})")
    else:
        logger.info("No tracking record found for somberwraith")
    
    # Check recent changes
    cursor.execute('SELECT * FROM username_changes ORDER BY change_timestamp DESC LIMIT 5')
    changes = cursor.fetchall()
    
    logger.info(f"Recent changes: {len(changes)}")
    for change in changes:
        logger.info(f"  - {change}")
    
    conn.close()
    
    logger.info("\nTo test the notification system:")
    logger.info("1. Wait for the next 5-minute monitoring cycle")
    logger.info("2. Or use the Discord command: /telegram-monitor check somberwraith")
    logger.info("3. Check the #telegram-monitor channel for notifications")

if __name__ == "__main__":
    asyncio.run(trigger_monitoring_check())