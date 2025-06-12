import sqlite3
import logging
from typing import Optional, Dict
import os

logger = logging.getLogger(__name__)

class GuildConfigDatabase:
    """Handles database operations for guild configuration settings"""
    
    def __init__(self):
        self.db_path = "guild_config.db"
        self._init_database()
    
    def _init_database(self):
        """Initialize the database and create tables if they don't exist"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create guild_config table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS guild_config (
                        guild_id INTEGER PRIMARY KEY,
                        organization TEXT,
                        verified_role_name TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create trigger to update the updated_at timestamp
                cursor.execute('''
                    CREATE TRIGGER IF NOT EXISTS update_guild_config_timestamp 
                    AFTER UPDATE ON guild_config
                    BEGIN
                        UPDATE guild_config SET updated_at = CURRENT_TIMESTAMP WHERE guild_id = NEW.guild_id;
                    END
                ''')
                
                conn.commit()
                logger.info("Guild configuration database initialized successfully")
                
        except sqlite3.Error as e:
            logger.error(f"Error initializing guild configuration database: {e}")
            raise
    
    def set_organization(self, guild_id: int, organization: str) -> bool:
        """
        Set the organization for a guild
        
        Args:
            guild_id: Discord guild ID
            organization: Organization name
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Insert or update guild configuration
                cursor.execute('''
                    INSERT INTO guild_config (guild_id, organization)
                    VALUES (?, ?)
                    ON CONFLICT(guild_id) DO UPDATE SET
                    organization = excluded.organization,
                    updated_at = CURRENT_TIMESTAMP
                ''', (guild_id, organization))
                
                conn.commit()
                logger.info(f"Set organization '{organization}' for guild {guild_id}")
                return True
                
        except sqlite3.Error as e:
            logger.error(f"Error setting organization for guild {guild_id}: {e}")
            return False
    
    def set_verified_role(self, guild_id: int, role_name: str) -> bool:
        """
        Set the verified role name for a guild
        
        Args:
            guild_id: Discord guild ID
            role_name: Verified role name
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Insert or update guild configuration
                cursor.execute('''
                    INSERT INTO guild_config (guild_id, verified_role_name)
                    VALUES (?, ?)
                    ON CONFLICT(guild_id) DO UPDATE SET
                    verified_role_name = excluded.verified_role_name,
                    updated_at = CURRENT_TIMESTAMP
                ''', (guild_id, role_name))
                
                conn.commit()
                logger.info(f"Set verified role '{role_name}' for guild {guild_id}")
                return True
                
        except sqlite3.Error as e:
            logger.error(f"Error setting verified role for guild {guild_id}: {e}")
            return False
    
    def get_guild_config(self, guild_id: int) -> Optional[Dict]:
        """
        Get guild configuration
        
        Args:
            guild_id: Discord guild ID
            
        Returns:
            Optional[Dict]: Guild configuration if found, None otherwise
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT guild_id, organization, verified_role_name, created_at, updated_at
                    FROM guild_config
                    WHERE guild_id = ?
                ''', (guild_id,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'guild_id': row[0],
                        'organization': row[1],
                        'verified_role_name': row[2],
                        'created_at': row[3],
                        'updated_at': row[4]
                    }
                return None
                
        except sqlite3.Error as e:
            logger.error(f"Error getting guild config for guild {guild_id}: {e}")
            return None
    
    def get_organization(self, guild_id: int) -> Optional[str]:
        """
        Get organization for a guild
        
        Args:
            guild_id: Discord guild ID
            
        Returns:
            Optional[str]: Organization name if found, None otherwise
        """
        config = self.get_guild_config(guild_id)
        return config['organization'] if config else None
    
    def get_verified_role_name(self, guild_id: int) -> Optional[str]:
        """
        Get verified role name for a guild
        
        Args:
            guild_id: Discord guild ID
            
        Returns:
            Optional[str]: Verified role name if found, None otherwise
        """
        config = self.get_guild_config(guild_id)
        return config['verified_role_name'] if config else None
    
    def get_all_guild_configs(self) -> list:
        """
        Get all guild configurations
        
        Returns:
            list: List of all guild configurations
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT guild_id, organization, verified_role_name, created_at, updated_at
                    FROM guild_config
                    ORDER BY updated_at DESC
                ''')
                
                rows = cursor.fetchall()
                return [
                    {
                        'guild_id': row[0],
                        'organization': row[1],
                        'verified_role_name': row[2],
                        'created_at': row[3],
                        'updated_at': row[4]
                    }
                    for row in rows
                ]
                
        except sqlite3.Error as e:
            logger.error(f"Error getting all guild configs: {e}")
            return []
    
    def delete_guild_config(self, guild_id: int) -> bool:
        """
        Delete guild configuration
        
        Args:
            guild_id: Discord guild ID
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('DELETE FROM guild_config WHERE guild_id = ?', (guild_id,))
                conn.commit()
                
                if cursor.rowcount > 0:
                    logger.info(f"Deleted guild config for guild {guild_id}")
                    return True
                else:
                    logger.warning(f"No guild config found to delete for guild {guild_id}")
                    return False
                    
        except sqlite3.Error as e:
            logger.error(f"Error deleting guild config for guild {guild_id}: {e}")
            return False