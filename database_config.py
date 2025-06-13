#!/usr/bin/env python3
"""
Database configuration handler for web dashboard
Provides functions to save and retrieve guild configuration settings
"""

import os
import sys
import json
import psycopg2
from psycopg2.extras import RealDictCursor
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv('DATABASE_URL')

def get_db_connection():
    """Get database connection"""
    try:
        return psycopg2.connect(DATABASE_URL)
    except Exception as e:
        logger.error(f"Database connection error: {e}")
        return None

def save_verification_config(guild_id, config):
    """Save verification configuration to database"""
    try:
        conn = get_db_connection()
        if not conn:
            return False
        with conn:
            with conn.cursor() as cursor:
                # Update verification settings
                cursor.execute('''
                    INSERT INTO guild_config (guild_id, organization, verified_role_name, log_channel_id)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT(guild_id) DO UPDATE SET
                    organization = EXCLUDED.organization,
                    verified_role_name = EXCLUDED.verified_role_name,
                    log_channel_id = EXCLUDED.log_channel_id,
                    updated_at = CURRENT_TIMESTAMP
                ''', (
                    int(guild_id),
                    config.get('organization'),
                    config.get('verified_role'),
                    int(config.get('log_channel')) if config.get('log_channel') else None
                ))
                conn.commit()
                logger.info(f"Saved verification config for guild {guild_id}")
                return True
    except Exception as e:
        logger.error(f"Error saving verification config: {e}")
        return False

def save_monitoring_config(guild_id, config):
    """Save monitoring configuration to database"""
    try:
        conn = get_db_connection()
        if not conn:
            return False
        with conn:
            with conn.cursor() as cursor:
                # Update monitoring settings
                cursor.execute('''
                    INSERT INTO guild_config (guild_id, updates_channel_id, lifecycle_channel_id)
                    VALUES (%s, %s, %s)
                    ON CONFLICT(guild_id) DO UPDATE SET
                    updates_channel_id = EXCLUDED.updates_channel_id,
                    lifecycle_channel_id = EXCLUDED.lifecycle_channel_id,
                    updated_at = CURRENT_TIMESTAMP
                ''', (
                    int(guild_id),
                    int(config.get('updates_channel')) if config.get('updates_channel') else None,
                    int(config.get('lifecycle_channel')) if config.get('lifecycle_channel') else None
                ))
                conn.commit()
                logger.info(f"Saved monitoring config for guild {guild_id}")
                return True
    except Exception as e:
        logger.error(f"Error saving monitoring config: {e}")
        return False

def save_logging_config(guild_id, config):
    """Save logging configuration to database"""
    try:
        conn = get_db_connection()
        if not conn:
            return False
        with conn:
            with conn.cursor() as cursor:
                # Update logging settings - extend guild_config table if needed
                cursor.execute('''
                    INSERT INTO guild_config (guild_id, log_channel_id)
                    VALUES (%s, %s)
                    ON CONFLICT(guild_id) DO UPDATE SET
                    log_channel_id = EXCLUDED.log_channel_id,
                    updated_at = CURRENT_TIMESTAMP
                ''', (
                    int(guild_id),
                    int(config.get('mod_log_channel')) if config.get('mod_log_channel') else None
                ))
                conn.commit()
                logger.info(f"Saved logging config for guild {guild_id}")
                return True
    except Exception as e:
        logger.error(f"Error saving logging config: {e}")
        return False

def get_guild_config(guild_id):
    """Get guild configuration from database"""
    try:
        conn = get_db_connection()
        if not conn:
            return {}
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute('''
                    SELECT * FROM guild_config WHERE guild_id = %s
                ''', (int(guild_id),))
                result = cursor.fetchone()
                if result:
                    return dict(result)
                return {}
    except Exception as e:
        logger.error(f"Error getting guild config: {e}")
        return {}

def get_guild_channels(guild_id):
    """Get guild channels - this would typically come from Discord API"""
    # For now, return mock data - in production this should fetch from Discord
    return [
        {"id": "123456789", "name": "general", "type": "text"},
        {"id": "987654321", "name": "announcements", "type": "text"},
        {"id": "456789123", "name": "staff-updates", "type": "text"}
    ]

if __name__ == "__main__":
    # Handle command line operations
    if len(sys.argv) < 3:
        print("Usage: python database_config.py <operation> <guild_id> [config_json]")
        sys.exit(1)
    
    operation = sys.argv[1]
    guild_id = sys.argv[2]
    
    if operation == "save_verification" and len(sys.argv) > 3:
        config = json.loads(sys.argv[3])
        success = save_verification_config(guild_id, config)
        print(json.dumps({"success": success}))
    
    elif operation == "save_monitoring" and len(sys.argv) > 3:
        config = json.loads(sys.argv[3])
        success = save_monitoring_config(guild_id, config)
        print(json.dumps({"success": success}))
    
    elif operation == "save_logging" and len(sys.argv) > 3:
        config = json.loads(sys.argv[3])
        success = save_logging_config(guild_id, config)
        print(json.dumps({"success": success}))
    
    elif operation == "get_config":
        config = get_guild_config(guild_id)
        print(json.dumps(config, default=str))
    
    elif operation == "get_channels":
        channels = get_guild_channels(guild_id)
        print(json.dumps(channels))
    
    else:
        print(json.dumps({"error": "Invalid operation"}))