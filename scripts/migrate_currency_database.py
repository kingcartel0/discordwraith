#!/usr/bin/env python3
"""
Database migration script to convert fake_wallets from dual currency (fake_btc, fake_eth) 
to unified currency system with single 'currency' column.
"""

import sqlite3
import logging
from datetime import datetime, timezone

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate_fake_wallets_database():
    """Migrate fake_wallets table to unified currency system"""
    db_path = "fake_currency.db"
    
    try:
        conn = sqlite3.connect(db_path, timeout=30.0)
        cursor = conn.cursor()
        
        # Check if old columns exist
        cursor.execute("PRAGMA table_info(fake_wallets)")
        columns = [row[1] for row in cursor.fetchall()]
        
        logger.info(f"Current fake_wallets columns: {columns}")
        
        # Check if we need to migrate
        has_old_columns = 'fake_btc' in columns or 'fake_eth' in columns
        has_new_column = 'currency' in columns
        
        if has_old_columns and not has_new_column:
            logger.info("Starting migration from dual currency to unified currency system...")
            
            # Step 1: Add new currency column
            cursor.execute("ALTER TABLE fake_wallets ADD COLUMN currency REAL DEFAULT 0.0")
            logger.info("Added 'currency' column to fake_wallets table")
            
            # Step 2: Migrate data by combining fake_btc and fake_eth into currency
            cursor.execute("""
                UPDATE fake_wallets 
                SET currency = COALESCE(fake_btc, 0.0) + COALESCE(fake_eth, 0.0)
                WHERE currency = 0.0
            """)
            
            # Get migration stats
            cursor.execute("SELECT COUNT(*) FROM fake_wallets WHERE currency > 0")
            migrated_count = cursor.fetchone()[0]
            
            logger.info(f"Migrated {migrated_count} wallet records to unified currency")
            
            # Step 3: Update any zero balances to starting amount
            cursor.execute("""
                UPDATE fake_wallets 
                SET currency = 0.001
                WHERE currency = 0.0
            """)
            
            # Step 4: Drop old columns (SQLite doesn't support DROP COLUMN directly)
            # We'll create a new table and copy data
            cursor.execute("""
                CREATE TABLE fake_wallets_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    currency REAL DEFAULT 0.0,
                    last_daily_bonus TEXT,
                    total_earned REAL DEFAULT 0.0,
                    total_lost REAL DEFAULT 0.0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(user_id, guild_id)
                )
            """)
            
            # Copy data to new table
            cursor.execute("""
                INSERT INTO fake_wallets_new 
                (id, user_id, guild_id, currency, last_daily_bonus, total_earned, total_lost, created_at, updated_at)
                SELECT id, user_id, guild_id, currency, last_daily_bonus, 
                       COALESCE(total_earned, currency), COALESCE(total_lost, 0.0), 
                       created_at, updated_at
                FROM fake_wallets
            """)
            
            # Drop old table and rename new one
            cursor.execute("DROP TABLE fake_wallets")
            cursor.execute("ALTER TABLE fake_wallets_new RENAME TO fake_wallets")
            
            # Recreate indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fake_wallets_user_guild ON fake_wallets(user_id, guild_id)")
            
            logger.info("Successfully migrated fake_wallets to unified currency system")
            
        elif has_new_column and not has_old_columns:
            logger.info("Database already migrated to unified currency system")
            
        elif has_old_columns and has_new_column:
            logger.info("Database has both old and new columns, completing migration...")
            
            # Update currency column with combined values if needed
            cursor.execute("""
                UPDATE fake_wallets 
                SET currency = COALESCE(fake_btc, 0.0) + COALESCE(fake_eth, 0.0)
                WHERE currency = 0.0 AND (fake_btc > 0 OR fake_eth > 0)
            """)
            
            # Create new table without old columns
            cursor.execute("""
                CREATE TABLE fake_wallets_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    guild_id INTEGER NOT NULL,
                    currency REAL DEFAULT 0.0,
                    last_daily_bonus TEXT,
                    total_earned REAL DEFAULT 0.0,
                    total_lost REAL DEFAULT 0.0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(user_id, guild_id)
                )
            """)
            
            # Copy data to new table
            cursor.execute("""
                INSERT INTO fake_wallets_new 
                (id, user_id, guild_id, currency, last_daily_bonus, total_earned, total_lost, created_at, updated_at)
                SELECT id, user_id, guild_id, currency, last_daily_bonus, 
                       COALESCE(total_earned, currency), COALESCE(total_lost, 0.0), 
                       created_at, updated_at
                FROM fake_wallets
            """)
            
            # Drop old table and rename new one
            cursor.execute("DROP TABLE fake_wallets")
            cursor.execute("ALTER TABLE fake_wallets_new RENAME TO fake_wallets")
            
            # Recreate indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_fake_wallets_user_guild ON fake_wallets(user_id, guild_id)")
            
            logger.info("Completed migration cleanup - removed old currency columns")
            
        else:
            logger.info("No migration needed - unified currency system already in place")
        
        # Verify final table structure
        cursor.execute("PRAGMA table_info(fake_wallets)")
        final_columns = [row[1] for row in cursor.fetchall()]
        logger.info(f"Final fake_wallets columns: {final_columns}")
        
        # Get final wallet count
        cursor.execute("SELECT COUNT(*) FROM fake_wallets")
        wallet_count = cursor.fetchone()[0]
        logger.info(f"Total wallets after migration: {wallet_count}")
        
        # Show sample data
        cursor.execute("SELECT user_id, guild_id, currency FROM fake_wallets LIMIT 5")
        sample_data = cursor.fetchall()
        logger.info(f"Sample wallet data: {sample_data}")
        
        conn.commit()
        conn.close()
        
        logger.info("Database migration completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"Error during database migration: {e}")
        return False

if __name__ == "__main__":
    success = migrate_fake_wallets_database()
    if success:
        print("✅ Database migration completed successfully!")
    else:
        print("❌ Database migration failed!")