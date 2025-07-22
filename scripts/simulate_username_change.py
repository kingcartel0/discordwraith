#!/usr/bin/env python3

import sqlite3
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def simulate_username_change(username="somberwraith", new_status="available"):
    """Simulate a username status change in the database"""
    
    db_path = "telegram_username_monitor.db"
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # First, check current status
        cursor.execute('''
            SELECT username, status, guild_id FROM username_tracking 
            WHERE username = ?
        ''', (username,))
        
        result = cursor.fetchone()
        if not result:
            logger.error(f"Username {username} not found in tracking database")
            return False
        
        current_status = result[1]
        guild_id = result[2]
        
        logger.info(f"Current status for {username}: {current_status}")
        
        # If current status is the same as new status, change it first
        if current_status == new_status:
            opposite_status = "taken" if new_status == "available" else "available"
            logger.info(f"Changing {username} from {current_status} to {opposite_status} first...")
            
            cursor.execute('''
                UPDATE username_tracking 
                SET status = ?, last_checked = CURRENT_TIMESTAMP
                WHERE username = ?
            ''', (opposite_status, username))
            
            conn.commit()
            logger.info(f"Status changed to {opposite_status}")
        
        # Now change it to the desired status
        logger.info(f"Changing {username} from {current_status} to {new_status}...")
        
        cursor.execute('''
            UPDATE username_tracking 
            SET status = ?, last_checked = CURRENT_TIMESTAMP
            WHERE username = ?
        ''', (new_status, username))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Successfully changed {username} status to {new_status}")
        logger.info(f"The monitoring system should detect this change and send a notification")
        
        return True
        
    except Exception as e:
        logger.error(f"Error simulating username change: {e}")
        return False

def check_monitoring_config():
    """Check if monitoring is properly configured"""
    
    db_path = "telegram_username_monitor.db"
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check tracked usernames
        cursor.execute('SELECT * FROM username_tracking')
        tracked = cursor.fetchall()
        logger.info(f"Tracked usernames: {len(tracked)}")
        for row in tracked:
            logger.info(f"  - {row}")
        
        # Check guild configurations
        cursor.execute('SELECT * FROM guild_monitor_config')
        configs = cursor.fetchall()
        logger.info(f"Guild configurations: {len(configs)}")
        for row in configs:
            logger.info(f"  - {row}")
        
        conn.close()
        
    except Exception as e:
        logger.error(f"Error checking monitoring config: {e}")

if __name__ == "__main__":
    logger.info("Checking current monitoring configuration...")
    check_monitoring_config()
    
    logger.info("\nSimulating username change...")
    simulate_username_change("somberwraith", "available")
    
    logger.info("\nThe monitoring system should detect this change within 5 minutes and send a notification.")
    logger.info("Check the Discord channel for the notification.")