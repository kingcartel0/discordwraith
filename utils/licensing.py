import psycopg2
import psycopg2.extras
import logging
import os
import secrets
import string
from datetime import datetime, timezone
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

class LicensingSystem:
    """Manages bot licensing system with unique serial codes"""
    
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        self._init_database()
    
    def _init_database(self):
        """Initialize licensing database tables"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Create licenses table
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS licenses (
                            id SERIAL PRIMARY KEY,
                            serial_code VARCHAR(23) UNIQUE NOT NULL,  -- CARTEL- + 15 digits
                            transaction_id TEXT,  -- Transaction ID from Discord monetization
                            guild_id BIGINT UNIQUE,  -- Only one license per guild
                            activated_at TIMESTAMP WITH TIME ZONE,
                            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                            created_by BIGINT,  -- Discord user ID who generated it
                            is_active BOOLEAN DEFAULT FALSE
                        )
                    ''')
                    
                    # Add transaction_id column if it doesn't exist (for existing databases)
                    cursor.execute('''
                        ALTER TABLE licenses 
                        ADD COLUMN IF NOT EXISTS transaction_id TEXT
                    ''')
                    
                    # Create index for faster lookups
                    cursor.execute('''
                        CREATE INDEX IF NOT EXISTS idx_licenses_serial_code 
                        ON licenses(serial_code)
                    ''')
                    cursor.execute('''
                        CREATE INDEX IF NOT EXISTS idx_licenses_guild_id 
                        ON licenses(guild_id)
                    ''')
                    cursor.execute('''
                        CREATE INDEX IF NOT EXISTS idx_licenses_transaction_id 
                        ON licenses(transaction_id)
                    ''')
                    
                    conn.commit()
                    logger.info("Licensing database initialized successfully")
                    
        except psycopg2.Error as e:
            logger.error(f"Error initializing licensing database: {e}")
    
    def generate_serial_code(self, created_by: int) -> Optional[str]:
        """Generate a unique 15-digit serial code with CARTEL- prefix"""
        try:
            # Generate unique 15-digit code
            for _ in range(100):  # Try up to 100 times to avoid collisions
                # Generate 15 random digits
                digits = ''.join(secrets.choice(string.digits) for _ in range(15))
                serial_code = f"CARTEL-{digits}"
                
                # Check if serial already exists
                with psycopg2.connect(self.database_url) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute(
                            'SELECT COUNT(*) FROM licenses WHERE serial_code = %s',
                            (serial_code,)
                        )
                        if cursor.fetchone()[0] == 0:
                            # Serial is unique, insert it
                            cursor.execute('''
                                INSERT INTO licenses (serial_code, created_by, is_active)
                                VALUES (%s, %s, FALSE)
                            ''', (serial_code, created_by))
                            conn.commit()
                            logger.info(f"Generated new license serial: {serial_code}")
                            return serial_code
            
            logger.error("Failed to generate unique serial code after 100 attempts")
            return None
            
        except psycopg2.Error as e:
            logger.error(f"Error generating serial code: {e}")
            return None

    def create_unactivated_license(self, serial_code: str, purchased_by: int, transaction_id: str = None) -> bool:
        """Create a license code that hasn't been activated yet (for Discord purchases)"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Insert new unactivated license with transaction ID
                    cursor.execute('''
                        INSERT INTO licenses (serial_code, created_by, transaction_id, is_active)
                        VALUES (%s, %s, %s, FALSE)
                    ''', (serial_code, purchased_by, transaction_id))
                    conn.commit()
                    
            logger.info(f"Created unactivated license: {serial_code} for user {purchased_by} with transaction ID: {transaction_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating unactivated license: {e}")
            return False
    
    def activate_license(self, serial_code: str, guild_id: int) -> Dict[str, Any]:
        """
        Activate a license for a guild
        Returns dict with success status and message
        """
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    # Check if serial code exists and is valid
                    cursor.execute(
                        'SELECT * FROM licenses WHERE serial_code = %s',
                        (serial_code,)
                    )
                    license_record = cursor.fetchone()
                    
                    if not license_record:
                        return {
                            'success': False,
                            'message': 'Invalid license code. Please check your serial number.',
                            'error_type': 'invalid_code'
                        }
                    
                    if license_record['is_active']:
                        return {
                            'success': False,
                            'message': 'This license has already been activated on another server.',
                            'error_type': 'already_activated'
                        }
                    
                    # Check if guild already has a license
                    cursor.execute(
                        'SELECT serial_code FROM licenses WHERE guild_id = %s AND is_active = TRUE',
                        (guild_id,)
                    )
                    existing_license = cursor.fetchone()
                    
                    if existing_license:
                        return {
                            'success': False,
                            'message': f'This server already has an active license: {existing_license["serial_code"]}',
                            'error_type': 'guild_already_licensed'
                        }
                    
                    # Activate the license
                    cursor.execute('''
                        UPDATE licenses 
                        SET guild_id = %s, activated_at = %s, is_active = TRUE
                        WHERE serial_code = %s
                    ''', (guild_id, datetime.now(timezone.utc), serial_code))
                    
                    conn.commit()
                    logger.info(f"License {serial_code} activated for guild {guild_id}")
                    
                    return {
                        'success': True,
                        'message': 'License activated successfully! All bot features are now available.',
                        'serial_code': serial_code
                    }
                    
        except psycopg2.Error as e:
            logger.error(f"Error activating license: {e}")
            return {
                'success': False,
                'message': 'Database error occurred. Please try again later.',
                'error_type': 'database_error'
            }
    
    def check_guild_license(self, guild_id: int) -> bool:
        """Check if a guild has an active license"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        'SELECT COUNT(*) FROM licenses WHERE guild_id = %s AND is_active = TRUE',
                        (guild_id,)
                    )
                    count = cursor.fetchone()[0]
                    logger.info(f"License check for guild {guild_id}: found {count} active licenses")
                    return count > 0
                    
        except psycopg2.Error as e:
            logger.error(f"Error checking guild license for {guild_id}: {e}")
            return False
    
    def get_guild_license_info(self, guild_id: int) -> Optional[Dict[str, Any]]:
        """Get license information for a guild"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute('''
                        SELECT serial_code, transaction_id, activated_at, created_at
                        FROM licenses 
                        WHERE guild_id = %s AND is_active = TRUE
                    ''', (guild_id,))
                    return cursor.fetchone()
                    
        except psycopg2.Error as e:
            logger.error(f"Error getting guild license info: {e}")
            return None
    
    def search_license_by_transaction_id(self, transaction_id: str) -> Optional[Dict[str, Any]]:
        """Search for a license using transaction ID"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute('''
                        SELECT serial_code, transaction_id, guild_id, activated_at, created_at, created_by, is_active
                        FROM licenses 
                        WHERE transaction_id = %s
                    ''', (transaction_id,))
                    result = cursor.fetchone()
                    return dict(result) if result else None
                    
        except psycopg2.Error as e:
            logger.error(f"Database error searching license by transaction ID '{transaction_id}': {e}")
            return None
    
    def search_license_by_serial(self, serial_code: str) -> Optional[Dict[str, Any]]:
        """Search for a license using serial code"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute('''
                        SELECT serial_code, transaction_id, guild_id, activated_at, created_at, created_by, is_active
                        FROM licenses 
                        WHERE serial_code = %s
                    ''', (serial_code,))
                    result = cursor.fetchone()
                    return dict(result) if result else None
                    
        except psycopg2.Error as e:
            logger.error(f"Database error searching license by serial code '{serial_code}': {e}")
            return None
    
    def get_purchase_history(self, user_id: int) -> list:
        """Get all licenses purchased by a user"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute('''
                        SELECT serial_code, transaction_id, guild_id, activated_at, created_at, is_active
                        FROM licenses 
                        WHERE created_by = %s
                        ORDER BY created_at DESC
                    ''', (user_id,))
                    return cursor.fetchall() or []
                    
        except psycopg2.Error as e:
            logger.error(f"Error getting purchase history for user {user_id}: {e}")
            return []
    
    def list_all_licenses(self, created_by: int = None) -> list:
        """List all licenses, optionally filtered by creator"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    if created_by:
                        cursor.execute('''
                            SELECT serial_code, guild_id, is_active, activated_at, created_at
                            FROM licenses 
                            WHERE created_by = %s
                            ORDER BY created_at DESC
                        ''', (created_by,))
                    else:
                        cursor.execute('''
                            SELECT serial_code, guild_id, is_active, activated_at, created_at, created_by
                            FROM licenses 
                            ORDER BY created_at DESC
                        ''')
                    return cursor.fetchall()
                    
        except psycopg2.Error as e:
            logger.error(f"Error listing licenses: {e}")
            return []
    


    def revoke_license(self, serial_code: str) -> bool:
        """Revoke an active license"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        UPDATE licenses 
                        SET guild_id = NULL, is_active = FALSE, activated_at = NULL
                        WHERE serial_code = %s
                    ''', (serial_code,))
                    
                    rows_affected = cursor.rowcount
                    conn.commit()
                    
                    if rows_affected > 0:
                        logger.info(f"License {serial_code} revoked successfully")
                        return True
                    else:
                        logger.warning(f"No license found with serial: {serial_code}")
                        return False
                    
        except psycopg2.Error as e:
            logger.error(f"Error revoking license: {e}")
            return False

# Global licensing system instance
licensing_system = LicensingSystem()