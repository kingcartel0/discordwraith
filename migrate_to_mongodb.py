
#!/usr/bin/env python3
"""
Migration script to move data from PostgreSQL/SQLite to MongoDB
"""

import os
import sys
import sqlite3
import psycopg2
import logging
from datetime import datetime
from utils.mongodb_handler import mongodb_handler, mongo_verified_users, mongo_guild_config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate_sqlite_verified_users():
    """Migrate verified users from SQLite to MongoDB"""
    try:
        # Connect to SQLite database
        sqlite_db = "verified_users.db"
        if not os.path.exists(sqlite_db):
            logger.warning(f"SQLite database {sqlite_db} not found, skipping migration")
            return
        
        conn = sqlite3.connect(sqlite_db)
        cursor = conn.cursor()
        
        # Get all verified users
        cursor.execute('''
            SELECT discord_id, sc_handle, organization, verified_at, updated_at
            FROM verified_users
        ''')
        
        users = cursor.fetchall()
        migrated_count = 0
        
        for user in users:
            discord_id, sc_handle, organization, verified_at, updated_at = user
            
            success = mongo_verified_users.add_verified_user(
                discord_id=discord_id,
                sc_handle=sc_handle,
                organization=organization
            )
            
            if success:
                migrated_count += 1
        
        conn.close()
        logger.info(f"✅ Migrated {migrated_count} verified users from SQLite to MongoDB")
        
    except Exception as e:
        logger.error(f"❌ Error migrating SQLite verified users: {e}")

def migrate_postgresql_guild_configs():
    """Migrate guild configurations from PostgreSQL to MongoDB"""
    try:
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            logger.warning("No DATABASE_URL found, skipping PostgreSQL migration")
            return
        
        conn = psycopg2.connect(database_url)
        cursor = conn.cursor()
        
        # Get all guild configurations
        cursor.execute('''
            SELECT guild_id, organization, verified_role_name, log_channel_id,
                   updates_channel_id, lifecycle_channel_id, command_prefix,
                   enable_verification, enable_monitoring, enable_logging,
                   created_at, updated_at
            FROM guild_config
        ''')
        
        configs = cursor.fetchall()
        migrated_count = 0
        
        for config in configs:
            (guild_id, organization, verified_role_name, log_channel_id,
             updates_channel_id, lifecycle_channel_id, command_prefix,
             enable_verification, enable_monitoring, enable_logging,
             created_at, updated_at) = config
            
            config_data = {
                "organization": organization,
                "verified_role_name": verified_role_name,
                "log_channel_id": log_channel_id,
                "updates_channel_id": updates_channel_id,
                "lifecycle_channel_id": lifecycle_channel_id,
                "command_prefix": command_prefix,
                "enable_verification": enable_verification,
                "enable_monitoring": enable_monitoring,
                "enable_logging": enable_logging,
                "created_at": created_at,
                "migrated_from_postgresql": True
            }
            
            success = mongo_guild_config.save_guild_config(guild_id, config_data)
            
            if success:
                migrated_count += 1
        
        conn.close()
        logger.info(f"✅ Migrated {migrated_count} guild configurations from PostgreSQL to MongoDB")
        
    except Exception as e:
        logger.error(f"❌ Error migrating PostgreSQL guild configs: {e}")

def migrate_lootbox_data():
    """Migrate lootbox data from SQLite to MongoDB"""
    try:
        lootbox_db = "utils/lootbox_system.db"
        if not os.path.exists(lootbox_db):
            logger.warning(f"Lootbox database {lootbox_db} not found, skipping migration")
            return
        
        conn = sqlite3.connect(lootbox_db)
        cursor = conn.cursor()
        
        # Check if lootbox_daily_limits table exists
        cursor.execute('''
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='lootbox_daily_limits'
        ''')
        
        if cursor.fetchone():
            cursor.execute('''
                SELECT user_id, guild_id, lootbox_id, opens_today, last_reset_date
                FROM lootbox_daily_limits
            ''')
            
            limits = cursor.fetchall()
            migrated_count = 0
            
            for limit in limits:
                user_id, guild_id, lootbox_id, opens_today, last_reset_date = limit
                
                # Insert into MongoDB
                try:
                    mongodb_handler.db.lootbox_daily_limits.replace_one(
                        {
                            "user_id": user_id,
                            "guild_id": guild_id,
                            "lootbox_id": lootbox_id
                        },
                        {
                            "user_id": user_id,
                            "guild_id": guild_id,
                            "lootbox_id": lootbox_id,
                            "opens_today": opens_today,
                            "last_reset_date": datetime.fromisoformat(last_reset_date) if last_reset_date else datetime.utcnow().date(),
                            "migrated_from_sqlite": True
                        },
                        upsert=True
                    )
                    migrated_count += 1
                except Exception as e:
                    logger.error(f"Error migrating lootbox limit for user {user_id}: {e}")
            
            logger.info(f"✅ Migrated {migrated_count} lootbox daily limits to MongoDB")
        
        conn.close()
        
    except Exception as e:
        logger.error(f"❌ Error migrating lootbox data: {e}")

def main():
    """Main migration function"""
    print("🔄 Starting migration to MongoDB...")
    
    if not mongodb_handler.is_connected():
        print("❌ MongoDB is not connected. Please check your connection and try again.")
        sys.exit(1)
    
    print("✅ MongoDB connection verified")
    
    # Run migrations
    migrate_sqlite_verified_users()
    migrate_postgresql_guild_configs()
    migrate_lootbox_data()
    
    print("🎉 Migration to MongoDB completed!")
    print("\n📋 Migration Summary:")
    
    # Show counts
    if mongodb_handler.is_connected():
        verified_count = mongodb_handler.db.verified_users.count_documents({})
        guild_count = mongodb_handler.db.guild_configs.count_documents({})
        lootbox_count = mongodb_handler.db.lootbox_daily_limits.count_documents({})
        
        print(f"   • Verified Users: {verified_count}")
        print(f"   • Guild Configs: {guild_count}")
        print(f"   • Lootbox Limits: {lootbox_count}")

if __name__ == "__main__":
    main()
