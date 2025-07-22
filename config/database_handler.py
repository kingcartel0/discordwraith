#!/usr/bin/env python3
"""
Clean database configuration handler for web dashboard
Outputs only valid JSON responses for proper web interface integration
"""

import os
import sys
import json
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

def json_serial(obj):
    """JSON serializer for objects not serializable by default json code"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")

DATABASE_URL = os.getenv('DATABASE_URL')

def get_db_connection():
    """Get database connection"""
    try:
        return psycopg2.connect(DATABASE_URL)
    except Exception as e:
        return None

def execute_operation():
    """Main function to handle command line operations"""
    try:
        if len(sys.argv) < 3:
            print(json.dumps({"success": False, "error": "Invalid arguments"}))
            return
        
        operation = sys.argv[1]
        guild_id = sys.argv[2]
        config_data = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
        
        if operation == 'save_verification':
            result = save_verification_config(guild_id, config_data)
            print(json.dumps({"success": result}))
        elif operation == 'save_logging':
            result = save_logging_config(guild_id, config_data)
            print(json.dumps({"success": result}))
        elif operation == 'save_monitoring':
            result = save_monitoring_config(guild_id, config_data)
            print(json.dumps({"success": result}))
        elif operation == 'save_config':
            result = save_complete_config(guild_id, config_data)
            print(json.dumps({"success": result}))
        elif operation == 'get_config':
            conn = get_db_connection()
            if not conn:
                print(json.dumps({"success": False, "error": "Database connection failed"}))
                return
            with conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute('SELECT * FROM guild_config WHERE guild_id = %s', (int(guild_id),))
                    result = cursor.fetchone()
                    if result:
                        config = dict(result)
                        # Convert timestamps to strings for JSON
                        if config.get('created_at'):
                            config['created_at'] = str(config['created_at'])
                        if config.get('updated_at'):
                            config['updated_at'] = str(config['updated_at'])
                        print(json.dumps({"success": True, "config": config}, default=json_serial))
                    else:
                        print(json.dumps({"success": False, "error": "No configuration found"}))
        else:
            print(json.dumps({"success": False, "error": f"Unknown operation: {operation}"}))
    except Exception as e:
        print(json.dumps({"success": False, "error": str(e)}))

def save_verification_config(guild_id, config):
    """Save verification configuration to database"""
    try:
        conn = get_db_connection()
        if not conn:
            return False
        with conn:
            with conn.cursor() as cursor:
                # Handle log channel conversion to int
                log_channel_id = None
                if config.get('log_channel'):
                    try:
                        log_channel_id = int(config.get('log_channel'))
                    except (ValueError, TypeError):
                        log_channel_id = None
                
                # Normalize field names for consistency with web interface
                organization = config.get('organization') or config.get('requiredOrg')
                verified_role_name = (config.get('verified_role_name') or 
                                    config.get('verified_role') or 
                                    config.get('verificationRole'))
                
                # Update verification settings
                cursor.execute('''
                    INSERT INTO guild_config (guild_id, organization, verified_role_name, log_channel_id, enable_verification)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT(guild_id) DO UPDATE SET
                    organization = EXCLUDED.organization,
                    verified_role_name = EXCLUDED.verified_role_name,
                    log_channel_id = EXCLUDED.log_channel_id,
                    enable_verification = EXCLUDED.enable_verification,
                    updated_at = CURRENT_TIMESTAMP
                ''', (
                    int(guild_id),
                    organization,
                    verified_role_name,
                    log_channel_id,
                    config.get('enable_verification', True)
                ))
                conn.commit()
                return True
    except Exception as e:
        return False

def save_logging_config(guild_id, config):
    """Save logging configuration to database"""
    try:
        conn = get_db_connection()
        if not conn:
            return False
        with conn:
            with conn.cursor() as cursor:
                # Handle log channel conversion to int
                log_channel_id = None
                if config.get('log_channel'):
                    try:
                        log_channel_id = int(config.get('log_channel'))
                    except (ValueError, TypeError):
                        log_channel_id = None
                
                cursor.execute('''
                    INSERT INTO guild_config (guild_id, log_channel_id, command_prefix, enable_logging)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT(guild_id) DO UPDATE SET
                    log_channel_id = EXCLUDED.log_channel_id,
                    command_prefix = EXCLUDED.command_prefix,
                    enable_logging = EXCLUDED.enable_logging,
                    updated_at = CURRENT_TIMESTAMP
                ''', (
                    int(guild_id),
                    log_channel_id,
                    config.get('command_prefix', '!'),
                    config.get('enable_logging', True)
                ))
                conn.commit()
                return True
    except Exception as e:
        return False

def save_monitoring_config(guild_id, config):
    """Save monitoring configuration to database"""
    try:
        conn = get_db_connection()
        if not conn:
            return False
        with conn:
            with conn.cursor() as cursor:
                # Handle channel conversions to int
                updates_channel_id = None
                lifecycle_channel_id = None
                
                if config.get('updates_channel'):
                    try:
                        updates_channel_id = int(config.get('updates_channel'))
                    except (ValueError, TypeError):
                        updates_channel_id = None
                        
                if config.get('lifecycle_channel'):
                    try:
                        lifecycle_channel_id = int(config.get('lifecycle_channel'))
                    except (ValueError, TypeError):
                        lifecycle_channel_id = None
                
                cursor.execute('''
                    INSERT INTO guild_config (guild_id, updates_channel_id, lifecycle_channel_id, enable_monitoring)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT(guild_id) DO UPDATE SET
                    updates_channel_id = EXCLUDED.updates_channel_id,
                    lifecycle_channel_id = EXCLUDED.lifecycle_channel_id,
                    enable_monitoring = EXCLUDED.enable_monitoring,
                    updated_at = CURRENT_TIMESTAMP
                ''', (
                    int(guild_id),
                    updates_channel_id,
                    lifecycle_channel_id,
                    config.get('enable_monitoring', True)
                ))
                conn.commit()
                return True
    except Exception as e:
        return False

def save_complete_config(guild_id, config):
    """Save complete guild configuration with all settings"""
    try:
        conn = get_db_connection()
        if not conn:
            return False
        with conn:
            with conn.cursor() as cursor:
                # Handle channel ID conversions properly
                log_channel_id = None
                if config.get('log_channel_id'):
                    try:
                        log_channel_id = int(config.get('log_channel_id'))
                    except (ValueError, TypeError):
                        log_channel_id = None
                
                updates_channel_id = None
                if config.get('updates_channel_id'):
                    try:
                        updates_channel_id = int(config.get('updates_channel_id'))
                    except (ValueError, TypeError):
                        updates_channel_id = None
                
                lifecycle_channel_id = None
                if config.get('lifecycle_channel_id'):
                    try:
                        lifecycle_channel_id = int(config.get('lifecycle_channel_id'))
                    except (ValueError, TypeError):
                        lifecycle_channel_id = None
                
                # Ensure organization is uppercase and clean
                organization = config.get('organization', '').upper().strip() if config.get('organization') else None
                
                cursor.execute('''
                    INSERT INTO guild_config (
                        guild_id, organization, verified_role_name, log_channel_id,
                        updates_channel_id, lifecycle_channel_id, command_prefix,
                        enable_verification, enable_monitoring, enable_logging
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT(guild_id) DO UPDATE SET
                    organization = EXCLUDED.organization,
                    verified_role_name = EXCLUDED.verified_role_name,
                    log_channel_id = EXCLUDED.log_channel_id,
                    updates_channel_id = EXCLUDED.updates_channel_id,
                    lifecycle_channel_id = EXCLUDED.lifecycle_channel_id,
                    command_prefix = EXCLUDED.command_prefix,
                    enable_verification = EXCLUDED.enable_verification,
                    enable_monitoring = EXCLUDED.enable_monitoring,
                    enable_logging = EXCLUDED.enable_logging,
                    updated_at = CURRENT_TIMESTAMP
                ''', (
                    int(guild_id),
                    organization,
                    config.get('verified_role_name'),
                    log_channel_id,
                    updates_channel_id,
                    lifecycle_channel_id,
                    config.get('command_prefix', '!'),
                    config.get('enable_verification', True),
                    config.get('enable_monitoring', True),
                    config.get('enable_logging', True)
                ))
                conn.commit()
                return True
    except Exception as e:
        return False

if __name__ == "__main__":
    execute_operation()