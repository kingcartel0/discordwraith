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
                        WHERE verified_at < datetime('now', '-{} days')
                    '''.format(days))
                    
                    conn.commit()
                    cleaned_count = cursor.rowcount
                    
                    if cleaned_count > 0:
                        logger.info(f"Cleaned up {cleaned_count} old verifications")
                    
                    return cleaned_count
                    
        except Exception as e:
            logger.error(f"Error cleaning up old verifications: {str(e)}")
            return 0
