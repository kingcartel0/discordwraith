import sqlite3
import logging
from datetime import datetime
from typing import Optional, Dict, List
import threading
from config import Config

logger = logging.getLogger(__name__)

def get_database_connection():
    """Get a database connection for external modules"""
    config = Config()
    return sqlite3.connect(config.DB_FILE)

class UserDatabase:
    """Handles database operations for verified users"""
    
    def __init__(self):
        self.config = Config()
        self.db_file = self.config.DB_FILE
        self.db_path = self.db_file  # Add db_path property for compatibility
        self._lock = threading.Lock()
        self._init_database()
    
    def _init_database(self):
        """Initialize the database and create tables if they don't exist"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS verified_users (
                        discord_id INTEGER PRIMARY KEY,
                        sc_handle TEXT NOT NULL,
                        organization TEXT NOT NULL,
                        verified_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create verification codes table
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS verification_codes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        discord_id INTEGER UNIQUE NOT NULL,
                        sc_handle TEXT NOT NULL,
                        verification_code TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        expires_at TIMESTAMP NOT NULL,
                        is_used BOOLEAN DEFAULT FALSE
                    )
                ''')
                

                
                # Create verification states table to track user progress
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS verification_states (
                        discord_id INTEGER PRIMARY KEY,
                        current_step TEXT NOT NULL DEFAULT 'not_started', -- 'not_started', 'code_generated', 'code_placed', 'verification_complete'
                        sc_handle TEXT,
                        verification_code TEXT,
                        step_timestamps TEXT, -- JSON string of step completion times
                        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create index for faster lookups
                conn.execute('''
                    CREATE INDEX IF NOT EXISTS idx_sc_handle 
                    ON verified_users(sc_handle)
                ''')
                
                conn.execute('''
                    CREATE INDEX IF NOT EXISTS idx_organization 
                    ON verified_users(organization)
                ''')
                
                # Create admin notes table
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS admin_notes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        sc_handle TEXT NOT NULL,
                        guild_id INTEGER NOT NULL,
                        admin_id INTEGER NOT NULL,
                        note_content TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(sc_handle, guild_id)
                    )
                ''')
                
                # Create bot managers table
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS bot_managers (
                        user_id INTEGER PRIMARY KEY,
                        added_by INTEGER NOT NULL,
                        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create bot configuration table for persistent settings
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS bot_config (
                        config_key TEXT PRIMARY KEY,
                        config_value TEXT NOT NULL,
                        updated_by INTEGER,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        description TEXT
                    )
                ''')
                
                # Insert default SKU ID if not exists
                conn.execute('''
                    INSERT OR IGNORE INTO bot_config (config_key, config_value, description) 
                    VALUES ('license_sku_id', '1383613739408035933', 'Discord monetization SKU ID for bot licensing')
                ''')
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing database: {str(e)}")
            raise
    
    def add_verified_user(self, discord_id: int, sc_handle: str, organization: str) -> bool:
        """
        Add a verified user to the database
        
        Args:
            discord_id: Discord user ID
            sc_handle: Star Citizen handle
            organization: Organization name
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    # Use INSERT OR REPLACE to handle existing users
                    conn.execute('''
                        INSERT OR REPLACE INTO verified_users 
                        (discord_id, sc_handle, organization, verified_at, updated_at)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (discord_id, sc_handle, organization, datetime.now(), datetime.now()))
                    
                    conn.commit()
                    logger.info(f"Added verified user: Discord ID {discord_id}, SC Handle {sc_handle}")
                    return True
                    
        except Exception as e:
            logger.error(f"Error adding verified user {discord_id}: {str(e)}")
            return False
    
    def get_verified_user(self, discord_id: int) -> Optional[Dict]:
        """
        Get verified user information by Discord ID
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            Optional[Dict]: User information if found, None otherwise
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute('''
                    SELECT discord_id, sc_handle, organization, verified_at, updated_at
                    FROM verified_users
                    WHERE discord_id = ?
                ''', (discord_id,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'discord_id': row['discord_id'],
                        'sc_handle': row['sc_handle'],
                        'organization': row['organization'],
                        'verified_at': datetime.fromisoformat(row['verified_at']),
                        'updated_at': datetime.fromisoformat(row['updated_at'])
                    }
                
                return None
                
        except Exception as e:
            logger.error(f"Error getting verified user {discord_id}: {str(e)}")
            return None
    
    def get_verified_user_by_handle(self, sc_handle: str) -> Optional[Dict]:
        """
        Get verified user information by Star Citizen handle
        
        Args:
            sc_handle: Star Citizen handle
            
        Returns:
            Optional[Dict]: User information if found, None otherwise
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute('''
                    SELECT discord_id, sc_handle, organization, verified_at, updated_at
                    FROM verified_users
                    WHERE LOWER(sc_handle) = LOWER(?)
                ''', (sc_handle,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'discord_id': row['discord_id'],
                        'sc_handle': row['sc_handle'],
                        'organization': row['organization'],
                        'verified_at': datetime.fromisoformat(row['verified_at']),
                        'updated_at': datetime.fromisoformat(row['updated_at'])
                    }
                
                return None
                
        except Exception as e:
            logger.error(f"Error getting verified user by handle {sc_handle}: {str(e)}")
            return None
    
    def remove_verified_user(self, discord_id: int) -> bool:
        """
        Remove a verified user from the database
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    cursor = conn.execute('''
                        DELETE FROM verified_users
                        WHERE discord_id = ?
                    ''', (discord_id,))
                    
                    conn.commit()
                    
                    if cursor.rowcount > 0:
                        logger.info(f"Removed verified user: Discord ID {discord_id}")
                        return True
                    else:
                        logger.warning(f"No verified user found to remove: Discord ID {discord_id}")
                        return False
                    
        except Exception as e:
            logger.error(f"Error removing verified user {discord_id}: {str(e)}")
            return False

    def complete_user_removal(self, discord_id: int) -> bool:
        """
        Completely remove all user data from all tables
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    # Remove from all tables
                    tables_to_clean = [
                        'verified_users',
                        'verification_codes', 
                        'verification_states',
                        'verification_attempts'
                    ]
                    
                    total_removed = 0
                    for table in tables_to_clean:
                        # Validate table name to prevent SQL injection
                        if table not in ['verified_users', 'verification_codes', 'verification_states', 'verification_attempts']:
                            logger.error(f"Invalid table name: {table}")
                            continue
                        
                        cursor = conn.execute(f'''
                            DELETE FROM {table}
                            WHERE discord_id = ?
                        ''', (discord_id,))
                        total_removed += cursor.rowcount
                    
                    conn.commit()
                    
                    if total_removed > 0:
                        logger.info(f"Completely removed user data: Discord ID {discord_id} - {total_removed} records deleted")
                        return True
                    else:
                        logger.warning(f"No user data found to remove: Discord ID {discord_id}")
                        return False
                    
        except Exception as e:
            logger.error(f"Error during complete user removal {discord_id}: {str(e)}")
            return False
    
    def get_all_verified_users(self) -> List[Dict]:
        """
        Get all verified users
        
        Returns:
            List[Dict]: List of all verified users
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute('''
                    SELECT discord_id, sc_handle, organization, verified_at, updated_at
                    FROM verified_users
                    ORDER BY verified_at DESC
                ''')
                
                rows = cursor.fetchall()
                users = []
                
                for row in rows:
                    users.append({
                        'discord_id': row['discord_id'],
                        'sc_handle': row['sc_handle'],
                        'organization': row['organization'],
                        'verified_at': datetime.fromisoformat(row['verified_at']),
                        'updated_at': datetime.fromisoformat(row['updated_at'])
                    })
                
                return users
                
        except Exception as e:
            logger.error(f"Error getting all verified users: {str(e)}")
            return []
    
    def get_verification_count(self) -> int:
        """
        Get total count of verified users
        
        Returns:
            int: Total number of verified users
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute('SELECT COUNT(*) FROM verified_users')
                count = cursor.fetchone()[0]
                return count
                
        except Exception as e:
            logger.error(f"Error getting verification count: {str(e)}")
            return 0
    
    def get_users_by_organization(self, organization: str) -> List[Dict]:
        """
        Get all verified users for a specific organization
        
        Args:
            organization: Organization name
            
        Returns:
            List[Dict]: List of verified users in the organization
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute('''
                    SELECT discord_id, sc_handle, organization, verified_at, updated_at
                    FROM verified_users
                    WHERE LOWER(organization) = LOWER(?)
                    ORDER BY verified_at DESC
                ''', (organization,))
                
                rows = cursor.fetchall()
                users = []
                
                for row in rows:
                    users.append({
                        'discord_id': row['discord_id'],
                        'sc_handle': row['sc_handle'],
                        'organization': row['organization'],
                        'verified_at': datetime.fromisoformat(row['verified_at']),
                        'updated_at': datetime.fromisoformat(row['updated_at'])
                    })
                
                return users
                
        except Exception as e:
            logger.error(f"Error getting users by organization {organization}: {str(e)}")
            return []
    
    def update_user_handle(self, discord_id: int, new_sc_handle: str) -> bool:
        """
        Update a user's Star Citizen handle
        
        Args:
            discord_id: Discord user ID
            new_sc_handle: New Star Citizen handle
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    cursor = conn.execute('''
                        UPDATE verified_users
                        SET sc_handle = ?, updated_at = ?
                        WHERE discord_id = ?
                    ''', (new_sc_handle, datetime.now(), discord_id))
                    
                    conn.commit()
                    
                    if cursor.rowcount > 0:
                        logger.info(f"Updated SC handle for Discord ID {discord_id} to {new_sc_handle}")
                        return True
                    else:
                        logger.warning(f"No verified user found to update: Discord ID {discord_id}")
                        return False
                    
        except Exception as e:
            logger.error(f"Error updating user handle for {discord_id}: {str(e)}")
            return False
    
    def cleanup_old_verifications(self, days: int = 30) -> int:
        """
        Clean up old verifications (optional maintenance function)
        
        Args:
            days: Number of days after which to consider verifications old
            
        Returns:
            int: Number of records cleaned up
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    cursor = conn.execute('''
                        DELETE FROM verified_users
                        WHERE verified_at < datetime('now', '-' || ? || ' days')
                    ''', (days,))
                    
                    conn.commit()
                    cleaned_count = cursor.rowcount
                    
                    if cleaned_count > 0:
                        logger.info(f"Cleaned up {cleaned_count} old verifications")
                    
                    return cleaned_count
                    
        except Exception as e:
            logger.error(f"Error cleaning up old verifications: {str(e)}")
            return 0
    
    def create_verification_code(self, discord_id: int, sc_handle: str, verification_code: str, expires_in_hours: int = 24) -> bool:
        """
        Create a new verification code for a specific user (ensures uniqueness globally and per user)
        
        Args:
            discord_id: Discord user ID
            sc_handle: Star Citizen handle
            verification_code: The generated verification code
            expires_in_hours: Hours until code expires (default 24)
            
        Returns:
            bool: True if successful, False if code already exists globally
        """
        try:
            from datetime import datetime, timedelta
            
            with sqlite3.connect(self.db_file) as conn:
                # Remove any existing codes for this specific user FIRST to ensure one code per user
                removed_cursor = conn.execute(
                    "DELETE FROM verification_codes WHERE discord_id = ?",
                    (discord_id,)
                )
                removed_count = removed_cursor.rowcount
                
                if removed_count > 0:
                    logger.info(f"Removed {removed_count} existing verification codes for user {discord_id}")
                
                # Now check if this verification code already exists for any OTHER user (global uniqueness)
                cursor = conn.execute(
                    "SELECT discord_id FROM verification_codes WHERE verification_code = ? AND is_used = FALSE",
                    (verification_code,)
                )
                existing = cursor.fetchone()
                
                if existing:
                    logger.warning(f"Verification code {verification_code} already exists for another user {existing[0]}")
                    return False
                
                expires_at = datetime.utcnow() + timedelta(hours=expires_in_hours)
                
                conn.execute('''
                    INSERT INTO verification_codes (discord_id, sc_handle, verification_code, expires_at)
                    VALUES (?, ?, ?, ?)
                ''', (discord_id, sc_handle, verification_code, expires_at))
                
                conn.commit()
                logger.info(f"Created unique verification code {verification_code} for Discord ID {discord_id} with handle {sc_handle}")
                return True
                
        except Exception as e:
            logger.error(f"Error creating verification code for user {discord_id}: {str(e)}")
            return False
    
    def get_verification_code(self, discord_id: int) -> Optional[Dict]:
        """
        Get verification code for a user
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            Optional[Dict]: Verification code data if found and valid, None otherwise
        """
        try:
            from datetime import datetime
            
            with sqlite3.connect(self.db_file) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute('''
                    SELECT * FROM verification_codes 
                    WHERE discord_id = ? AND is_used = FALSE
                    ORDER BY created_at DESC LIMIT 1
                ''', (discord_id,))
                
                row = cursor.fetchone()
                if not row:
                    return None
                
                # Check if expired
                expires_at = datetime.fromisoformat(row['expires_at'].replace('Z', '+00:00'))
                if datetime.utcnow() > expires_at:
                    # Mark as expired and remove
                    conn.execute(
                        "DELETE FROM verification_codes WHERE id = ?",
                        (row['id'],)
                    )
                    conn.commit()
                    return None
                
                return dict(row)
                
        except Exception as e:
            logger.error(f"Error getting verification code: {str(e)}")
            return None
    
    def mark_verification_code_used(self, discord_id: int) -> bool:
        """
        Mark a verification code as used
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.execute(
                    "UPDATE verification_codes SET is_used = TRUE WHERE discord_id = ?",
                    (discord_id,)
                )
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error marking verification code as used: {str(e)}")
            return False
    
    def cleanup_expired_codes(self) -> int:
        """
        Clean up expired verification codes and associated user data
        
        Returns:
            int: Number of codes cleaned up
        """
        try:
            from datetime import datetime
            
            with sqlite3.connect(self.db_file) as conn:
                # First, get expired codes to clean up associated data
                cursor = conn.execute('''
                    SELECT discord_id FROM verification_codes 
                    WHERE expires_at < ? AND is_used = FALSE
                ''', (datetime.utcnow(),))
                
                expired_users = [row[0] for row in cursor.fetchall()]
                
                # Clean up verification states for expired codes
                if expired_users:
                    placeholders = ','.join('?' * len(expired_users))
                    conn.execute(f'''
                        DELETE FROM verification_states 
                        WHERE discord_id IN ({placeholders}) 
                        AND current_step IN ('code_generated', 'code_placed')
                    ''', expired_users)
                    

                
                # Delete expired and used verification codes
                cursor = conn.execute(
                    "DELETE FROM verification_codes WHERE expires_at < ? OR is_used = TRUE",
                    (datetime.utcnow(),)
                )
                deleted_count = cursor.rowcount
                conn.commit()
                
                if deleted_count > 0:
                    logger.info(f"Cleaned up {deleted_count} expired/used verification codes and associated data for {len(expired_users)} users")
                
                return deleted_count
                
        except Exception as e:
            logger.error(f"Error cleaning up expired codes: {str(e)}")
            return 0







    def get_user_verification_state(self, discord_id: int) -> Optional[Dict]:
        """
        Get current verification state for a user
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            Optional[Dict]: User verification state if found, None otherwise
        """
        try:
            import json
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.execute('''
                        SELECT * FROM verification_states 
                        WHERE discord_id = ?
                    ''', (discord_id,))
                    
                    result = cursor.fetchone()
                    if result:
                        state = dict(result)
                        # Parse JSON timestamps
                        if state['step_timestamps']:
                            state['step_timestamps'] = json.loads(state['step_timestamps'])
                        else:
                            state['step_timestamps'] = {}
                        return state
                    return None
                    
        except Exception as e:
            logger.error(f"Error getting user verification state: {str(e)}")
            return None

    def update_verification_state(self, discord_id: int, step: str, sc_handle: str = None, verification_code: str = None) -> bool:
        """
        Update user's verification state
        
        Args:
            discord_id: Discord user ID
            step: Current verification step
            sc_handle: Star Citizen handle (optional)
            verification_code: Verification code (optional)
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            import json
            from datetime import datetime
            
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    # Get current state
                    cursor = conn.execute('''
                        SELECT step_timestamps FROM verification_states 
                        WHERE discord_id = ?
                    ''', (discord_id,))
                    
                    result = cursor.fetchone()
                    
                    if result:
                        # Update existing state
                        timestamps = json.loads(result[0]) if result[0] else {}
                        timestamps[step] = datetime.now().isoformat()
                        
                        conn.execute('''
                            UPDATE verification_states 
                            SET current_step = ?, sc_handle = COALESCE(?, sc_handle), 
                                verification_code = COALESCE(?, verification_code),
                                step_timestamps = ?, last_updated = ?
                            WHERE discord_id = ?
                        ''', (step, sc_handle, verification_code, json.dumps(timestamps), 
                              datetime.now(), discord_id))
                    else:
                        # Create new state
                        timestamps = {step: datetime.now().isoformat()}
                        
                        conn.execute('''
                            INSERT INTO verification_states 
                            (discord_id, current_step, sc_handle, verification_code, 
                             step_timestamps)
                            VALUES (?, ?, ?, ?, ?)
                        ''', (discord_id, step, sc_handle, verification_code, 
                              json.dumps(timestamps)))
                    
                    conn.commit()
                    logger.info(f"Updated verification state for Discord ID {discord_id}: {step}")
                    return True
                    
        except Exception as e:
            logger.error(f"Error updating verification state: {str(e)}")
            return False

    def reset_user_verification_state(self, discord_id: int) -> bool:
        """
        Reset user's verification state (for unverify or failed attempts)
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    conn.execute('''
                        UPDATE verification_states 
                        SET current_step = 'not_started', sc_handle = NULL, 
                            verification_code = NULL, step_timestamps = '{}',
                            last_updated = ?
                        WHERE discord_id = ?
                    ''', (datetime.now(), discord_id))
                    
                    conn.commit()
                    logger.info(f"Reset verification state for Discord ID {discord_id}")
                    return True
                    
        except Exception as e:
            logger.error(f"Error resetting verification state: {str(e)}")
            return False

    def can_generate_new_code(self, discord_id: int) -> tuple[bool, str]:
        """
        Check if user can generate a new verification code
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            tuple[bool, str]: (can_generate, reason)
        """
        # Check if user is already verified
        verified_user = self.get_verified_user(discord_id)
        if verified_user:
            return False, "User already verified"
        
        # Users can always generate new codes (replacing existing ones)
        # This allows users to restart verification process at any time
        return True, "Can generate new code"

    def has_active_verification_code(self, discord_id: int) -> bool:
        """
        Check if user has an active verification code
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            bool: True if user has active code, False otherwise
        """
        try:
            from datetime import datetime
            
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute('''
                    SELECT COUNT(*) FROM verification_codes 
                    WHERE discord_id = ? AND is_used = FALSE AND expires_at > datetime('now')
                ''', (discord_id,))
                
                count = cursor.fetchone()[0]
                return count > 0
                
        except Exception as e:
            logger.error(f"Error checking active verification code: {str(e)}")
            return False
    
    def validate_user_code(self, discord_id: int, verification_code: str) -> bool:
        """
        Validate that a verification code belongs to a specific user and is valid
        
        Args:
            discord_id: Discord user ID
            verification_code: Code to validate
            
        Returns:
            bool: True if code belongs to user and is valid, False otherwise
        """
        try:
            from datetime import datetime
            
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute('''
                    SELECT COUNT(*) FROM verification_codes 
                    WHERE discord_id = ? AND verification_code = ? AND is_used = FALSE AND expires_at > datetime('now')
                ''', (discord_id, verification_code))
                
                count = cursor.fetchone()[0]
                result = count > 0
                
                if result:
                    logger.info(f"Validated verification code {verification_code} for user {discord_id}")
                else:
                    logger.warning(f"Failed to validate verification code {verification_code} for user {discord_id}")
                
                return result
                
        except Exception as e:
            logger.error(f"Error validating user verification code: {str(e)}")
            return False
    
    def add_admin_note(self, sc_handle: str, guild_id: int, admin_id: int, note_content: str) -> bool:
        """
        Add or update an admin note for a Star Citizen handle in a specific guild
        
        Args:
            sc_handle: Star Citizen handle
            guild_id: Discord guild ID
            admin_id: Discord admin user ID
            note_content: Content of the note
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO admin_notes 
                    (sc_handle, guild_id, admin_id, note_content, updated_at)
                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ''', (sc_handle.lower(), guild_id, admin_id, note_content))
                
                conn.commit()
                logger.info(f"Added/updated admin note for {sc_handle} in guild {guild_id} by admin {admin_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error adding admin note for {sc_handle}: {str(e)}")
            return False
    
    def get_admin_note(self, sc_handle: str, guild_id: int) -> Optional[Dict]:
        """
        Get admin note for a Star Citizen handle in a specific guild
        
        Args:
            sc_handle: Star Citizen handle
            guild_id: Discord guild ID
            
        Returns:
            Optional[Dict]: Note information if found, None otherwise
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute('''
                    SELECT note_content, admin_id, created_at, updated_at
                    FROM admin_notes
                    WHERE sc_handle = ? AND guild_id = ?
                ''', (sc_handle.lower(), guild_id))
                
                result = cursor.fetchone()
                if result:
                    return {
                        'note_content': result[0],
                        'admin_id': result[1],
                        'created_at': result[2],
                        'updated_at': result[3]
                    }
                return None
                
        except Exception as e:
            logger.error(f"Error getting admin note for {sc_handle}: {str(e)}")
            return None
    
    def delete_admin_note(self, sc_handle: str, guild_id: int) -> bool:
        """
        Delete admin note for a Star Citizen handle in a specific guild
        
        Args:
            sc_handle: Star Citizen handle
            guild_id: Discord guild ID
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute('''
                    DELETE FROM admin_notes
                    WHERE sc_handle = ? AND guild_id = ?
                ''', (sc_handle.lower(), guild_id))
                
                conn.commit()
                if cursor.rowcount > 0:
                    logger.info(f"Deleted admin note for {sc_handle} in guild {guild_id}")
                    return True
                return False
                
        except Exception as e:
            logger.error(f"Error deleting admin note for {sc_handle}: {str(e)}")
            return False
    
    def add_bot_manager(self, user_id: int, added_by: int) -> bool:
        """
        Add a bot manager to the database
        
        Args:
            user_id: Discord user ID to add as manager
            added_by: Discord user ID of who added them
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    conn.execute('''
                        INSERT OR REPLACE INTO bot_managers (user_id, added_by)
                        VALUES (?, ?)
                    ''', (user_id, added_by))
                    
                    conn.commit()
                    logger.info(f"Added bot manager: {user_id} (added by {added_by})")
                    return True
                    
        except Exception as e:
            logger.error(f"Error adding bot manager {user_id}: {e}")
            return False
    
    def remove_bot_manager(self, user_id: int) -> bool:
        """
        Remove a bot manager from the database
        
        Args:
            user_id: Discord user ID to remove as manager
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    cursor = conn.execute('''
                        DELETE FROM bot_managers WHERE user_id = ?
                    ''', (user_id,))
                    
                    conn.commit()
                    
                    if cursor.rowcount > 0:
                        logger.info(f"Removed bot manager: {user_id}")
                        return True
                    else:
                        return False
                    
        except Exception as e:
            logger.error(f"Error removing bot manager {user_id}: {e}")
            return False
    
    def is_bot_manager(self, user_id: int) -> bool:
        """
        Check if a user is a bot manager
        
        Args:
            user_id: Discord user ID to check
            
        Returns:
            bool: True if user is a bot manager, False otherwise
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    cursor = conn.execute('''
                        SELECT 1 FROM bot_managers WHERE user_id = ?
                    ''', (user_id,))
                    
                    result = cursor.fetchone()
                    return result is not None
                    
        except Exception as e:
            logger.error(f"Error checking bot manager status for {user_id}: {e}")
            return False
    
    def get_all_bot_managers(self) -> List[Dict]:
        """
        Get all bot managers
        
        Returns:
            List[Dict]: List of bot manager information
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    cursor = conn.execute('''
                        SELECT user_id, added_by, added_at 
                        FROM bot_managers 
                        ORDER BY added_at DESC
                    ''')
                    
                    managers = []
                    for row in cursor.fetchall():
                        managers.append({
                            'user_id': row[0],
                            'added_by': row[1],
                            'added_at': row[2]
                        })
                    
                    return managers
                    
        except Exception as e:
            logger.error(f"Error getting bot managers: {e}")
            return []
    
    def get_config_value(self, config_key: str) -> Optional[str]:
        """
        Get a configuration value from the database
        
        Args:
            config_key: Configuration key to retrieve
            
        Returns:
            Optional[str]: Configuration value if found, None otherwise
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute('''
                    SELECT config_value FROM bot_config WHERE config_key = ?
                ''', (config_key,))
                
                result = cursor.fetchone()
                return result[0] if result else None
                
        except Exception as e:
            logger.error(f"Error getting config value for {config_key}: {e}")
            return None
    
    def set_config_value(self, config_key: str, config_value: str, updated_by: int = None, description: str = None) -> bool:
        """
        Set a configuration value in the database
        
        Args:
            config_key: Configuration key to set
            config_value: Configuration value to store
            updated_by: User ID who updated the config (optional)
            description: Description of the configuration (optional)
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    # Use INSERT OR REPLACE to handle existing keys
                    conn.execute('''
                        INSERT OR REPLACE INTO bot_config 
                        (config_key, config_value, updated_by, updated_at, description)
                        VALUES (?, ?, ?, ?, COALESCE(?, (SELECT description FROM bot_config WHERE config_key = ?)))
                    ''', (config_key, config_value, updated_by, datetime.now(), description, config_key))
                    
                    conn.commit()
                    logger.info(f"Updated bot config: {config_key} = {config_value}")
                    return True
                    
        except Exception as e:
            logger.error(f"Error setting config value {config_key}: {e}")
            return False
    
    def get_sku_id(self) -> str:
        """
        Get the current SKU ID from database
        
        Returns:
            str: Current SKU ID or default if not found
        """
        sku_id = self.get_config_value('license_sku_id')
        return sku_id if sku_id else '1383613739408035933'  # Default fallback
    
    def set_sku_id(self, new_sku_id: str, updated_by: int = None) -> bool:
        """
        Set the SKU ID in database
        
        Args:
            new_sku_id: New SKU ID to store
            updated_by: User ID who updated the SKU ID (optional)
            
        Returns:
            bool: True if successful, False otherwise
        """
        return self.set_config_value(
            'license_sku_id', 
            new_sku_id, 
            updated_by, 
            'Discord monetization SKU ID for bot licensing'
        )
    
    def get_all_config(self) -> List[Dict]:
        """
        Get all bot configuration values
        
        Returns:
            List[Dict]: List of configuration entries
        """
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute('''
                    SELECT config_key, config_value, updated_by, updated_at, description
                    FROM bot_config 
                    ORDER BY config_key
                ''')
                
                configs = []
                for row in cursor.fetchall():
                    configs.append({
                        'config_key': row['config_key'],
                        'config_value': row['config_value'],
                        'updated_by': row['updated_by'],
                        'updated_at': row['updated_at'],
                        'description': row['description']
                    })
                
                return configs
                
        except Exception as e:
            logger.error(f"Error getting all config values: {e}")
            return []
