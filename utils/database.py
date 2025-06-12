import sqlite3
import logging
from datetime import datetime
from typing import Optional, Dict, List
import threading
from config import Config

logger = logging.getLogger(__name__)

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
                
                # Create verification attempts table
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS verification_attempts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        discord_id INTEGER NOT NULL,
                        sc_handle TEXT NOT NULL,
                        attempt_type TEXT NOT NULL, -- 'code_generation' or 'verification_complete'
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        success BOOLEAN DEFAULT FALSE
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
                        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        attempts_count INTEGER DEFAULT 0,
                        max_attempts INTEGER DEFAULT 3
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
        Clean up expired verification codes
        
        Returns:
            int: Number of codes cleaned up
        """
        try:
            from datetime import datetime
            
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute(
                    "DELETE FROM verification_codes WHERE expires_at < ? OR is_used = TRUE",
                    (datetime.utcnow(),)
                )
                deleted_count = cursor.rowcount
                conn.commit()
                
                if deleted_count > 0:
                    logger.info(f"Cleaned up {deleted_count} expired/used verification codes")
                
                return deleted_count
                
        except Exception as e:
            logger.error(f"Error cleaning up expired codes: {str(e)}")
            return 0

    def record_verification_attempt(self, discord_id: int, sc_handle: str, attempt_type: str, success: bool = False) -> bool:
        """
        Record a verification attempt
        
        Args:
            discord_id: Discord user ID
            sc_handle: Star Citizen handle
            attempt_type: Type of attempt ('code_generation' or 'verification_complete')
            success: Whether the attempt was successful
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    conn.execute('''
                        INSERT INTO verification_attempts 
                        (discord_id, sc_handle, attempt_type, success)
                        VALUES (?, ?, ?, ?)
                    ''', (discord_id, sc_handle, attempt_type, success))
                    
                    conn.commit()
                    logger.info(f"Recorded {attempt_type} attempt for Discord ID {discord_id}, SC Handle {sc_handle}, Success: {success}")
                    return True
                    
        except Exception as e:
            logger.error(f"Error recording verification attempt: {str(e)}")
            return False

    def get_verification_attempts_count(self, discord_id: int) -> int:
        """
        Get the total number of verification attempts for a user
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            int: Number of verification attempts
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    cursor = conn.execute('''
                        SELECT COUNT(*) FROM verification_attempts 
                        WHERE discord_id = ? AND attempt_type = 'code_generation'
                    ''', (discord_id,))
                    
                    result = cursor.fetchone()
                    return result[0] if result else 0
                    
        except Exception as e:
            logger.error(f"Error getting verification attempts count: {str(e)}")
            return 0

    def get_user_verification_history(self, discord_id: int) -> List[Dict]:
        """
        Get verification attempt history for a user
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            List[Dict]: List of verification attempts
        """
        try:
            with self._lock:
                with sqlite3.connect(self.db_file) as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.execute('''
                        SELECT * FROM verification_attempts 
                        WHERE discord_id = ?
                        ORDER BY created_at DESC
                    ''', (discord_id,))
                    
                    return [dict(row) for row in cursor.fetchall()]
                    
        except Exception as e:
            logger.error(f"Error getting user verification history: {str(e)}")
            return []

    def can_user_attempt_verification(self, discord_id: int) -> tuple[bool, int]:
        """
        Check if a user can attempt verification (has attempts remaining)
        
        Args:
            discord_id: Discord user ID
            
        Returns:
            tuple[bool, int]: (can_attempt, remaining_attempts)
        """
        max_attempts = 3
        current_attempts = self.get_verification_attempts_count(discord_id)
        remaining = max(0, max_attempts - current_attempts)
        can_attempt = remaining > 0
        
        return can_attempt, remaining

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
                        SELECT step_timestamps, attempts_count FROM verification_states 
                        WHERE discord_id = ?
                    ''', (discord_id,))
                    
                    result = cursor.fetchone()
                    
                    if result:
                        # Update existing state
                        timestamps = json.loads(result[0]) if result[0] else {}
                        current_attempts = result[1] if result[1] else 0
                        
                        # Increment attempts if generating new code
                        if step == 'code_generated':
                            current_attempts += 1
                        
                        timestamps[step] = datetime.now().isoformat()
                        
                        conn.execute('''
                            UPDATE verification_states 
                            SET current_step = ?, sc_handle = COALESCE(?, sc_handle), 
                                verification_code = COALESCE(?, verification_code),
                                step_timestamps = ?, last_updated = ?, attempts_count = ?
                            WHERE discord_id = ?
                        ''', (step, sc_handle, verification_code, json.dumps(timestamps), 
                              datetime.now(), current_attempts, discord_id))
                    else:
                        # Create new state
                        timestamps = {step: datetime.now().isoformat()}
                        initial_attempts = 1 if step == 'code_generated' else 0
                        
                        conn.execute('''
                            INSERT INTO verification_states 
                            (discord_id, current_step, sc_handle, verification_code, 
                             step_timestamps, attempts_count)
                            VALUES (?, ?, ?, ?, ?, ?)
                        ''', (discord_id, step, sc_handle, verification_code, 
                              json.dumps(timestamps), initial_attempts))
                    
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
        state = self.get_user_verification_state(discord_id)
        
        if not state:
            return True, "New user"
        
        if state['attempts_count'] >= state['max_attempts']:
            return False, f"Maximum attempts ({state['max_attempts']}) reached"
        
        if state['current_step'] in ['code_generated', 'code_placed']:
            return False, "Active verification code already exists"
        
        if state['current_step'] == 'verification_complete':
            return False, "User already verified"
        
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
