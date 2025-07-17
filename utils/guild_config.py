import psycopg2
import psycopg2.extras
import logging
from typing import Optional, Dict, List
import os

logger = logging.getLogger(__name__)

def get_db_connection():
    """Get database connection with fallback to SQLite"""
    database_url = os.getenv('DATABASE_URL')

    # Check for common invalid configurations
    invalid_urls = [
        "postgresql://username:password@host:port/database",
        "${REPLIT_DB_URL}",
        None,
        ""
    ]

    if database_url in invalid_urls:
        logger.warning("DATABASE_URL not properly configured, using fallback")
        # Try to use a simple SQLite fallback for now
        import sqlite3
        try:
            return sqlite3.connect('fallback.db')
        except Exception as e:
            logger.error(f"SQLite fallback failed: {e}")
            return None

    try:
        return psycopg2.connect(database_url)
    except Exception as e:
        logger.error(f"PostgreSQL connection failed: {e}")
        # Fallback to SQLite
        import sqlite3
        try:
            return sqlite3.connect('fallback.db')
        except Exception as e2:
            logger.error(f"SQLite fallback also failed: {e2}")
            return None

class GuildConfigDatabase:
    """Handles database operations for guild configuration settings"""

    def __init__(self):
        self.database_url = os.environ.get('DATABASE_URL')
        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable is required")
        self._init_database()

    def _init_database(self):
        """Initialize the database and create tables if they don't exist"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Create guild_config table with all required fields
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS guild_config (
                            guild_id BIGINT PRIMARY KEY,
                            organization TEXT,
                            verified_role_name TEXT,
                            log_channel_id BIGINT,
                            updates_channel_id BIGINT,
                            lifecycle_channel_id BIGINT,
                            command_prefix TEXT DEFAULT '!',
                            enable_verification BOOLEAN DEFAULT true,
                            enable_monitoring BOOLEAN DEFAULT true,
                            enable_logging BOOLEAN DEFAULT true,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    ''')

                    # Create server name management tables
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS server_names (
                            id SERIAL PRIMARY KEY,
                            guild_id BIGINT NOT NULL,
                            name_text TEXT NOT NULL,
                            name_order INTEGER DEFAULT 0,
                            is_active BOOLEAN DEFAULT TRUE,
                            usage_count INTEGER DEFAULT 0,
                            last_used TIMESTAMP,
                            created_by BIGINT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            FOREIGN KEY (guild_id) REFERENCES guild_config(guild_id)
                        )
                    ''')

                    # Create server name configuration table
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS server_name_config (
                            guild_id BIGINT PRIMARY KEY,
                            rotation_enabled BOOLEAN DEFAULT FALSE,
                            rotation_interval_hours INTEGER DEFAULT 1,
                            current_name_index INTEGER DEFAULT 0,
                            last_rotation TIMESTAMP,
                            rotation_mode TEXT DEFAULT 'sequential',
                            backup_original_name TEXT,
                            price_refresh_enabled BOOLEAN DEFAULT FALSE,
                            price_refresh_interval_minutes INTEGER DEFAULT 15,
                            last_price_refresh TIMESTAMP,
                            created_by BIGINT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            FOREIGN KEY (guild_id) REFERENCES guild_config(guild_id)
                        )
                    ''')

                    # Create rotation history table
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS name_rotation_history (
                            id SERIAL PRIMARY KEY,
                            guild_id BIGINT NOT NULL,
                            old_name TEXT,
                            new_name TEXT,
                            rotation_type TEXT,
                            success BOOLEAN DEFAULT FALSE,
                            error_message TEXT,
                            triggered_by BIGINT,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            FOREIGN KEY (guild_id) REFERENCES guild_config(guild_id)
                        )
                    ''')

                    # Add missing columns if they don't exist (for existing databases)
                    cursor.execute('''
                        ALTER TABLE guild_config 
                        ADD COLUMN IF NOT EXISTS log_channel_id BIGINT,
                        ADD COLUMN IF NOT EXISTS updates_channel_id BIGINT,
                        ADD COLUMN IF NOT EXISTS lifecycle_channel_id BIGINT,
                        ADD COLUMN IF NOT EXISTS command_prefix TEXT DEFAULT '!',
                        ADD COLUMN IF NOT EXISTS enable_verification BOOLEAN DEFAULT true,
                        ADD COLUMN IF NOT EXISTS enable_monitoring BOOLEAN DEFAULT true,
                        ADD COLUMN IF NOT EXISTS enable_logging BOOLEAN DEFAULT true
                    ''')

                    # Add price refresh columns to server_name_config table
                    cursor.execute('''
                        ALTER TABLE server_name_config 
                        ADD COLUMN IF NOT EXISTS price_refresh_enabled BOOLEAN DEFAULT FALSE,
                        ADD COLUMN IF NOT EXISTS price_refresh_interval_minutes INTEGER DEFAULT 15,
                        ADD COLUMN IF NOT EXISTS last_price_refresh TIMESTAMP
                    ''')

                    # Create trigger function to update the updated_at timestamp
                    cursor.execute('''
                        CREATE OR REPLACE FUNCTION update_guild_config_timestamp()
                        RETURNS TRIGGER AS $$
                        BEGIN
                            NEW.updated_at = CURRENT_TIMESTAMP;
                            RETURN NEW;
                        END;
                        $$ LANGUAGE plpgsql;
                    ''')

                    # Create trigger to call the function
                    cursor.execute('''
                        DROP TRIGGER IF EXISTS update_guild_config_timestamp ON guild_config;
                        CREATE TRIGGER update_guild_config_timestamp
                        BEFORE UPDATE ON guild_config
                        FOR EACH ROW EXECUTE FUNCTION update_guild_config_timestamp();
                    ''')

                    # Adding confirmation channel column
                    cursor.execute('''
                        ALTER TABLE guild_config
                        ADD COLUMN IF NOT EXISTS confirmation_channel_id BIGINT
                    ''')

                    conn.commit()
                    logger.info("Guild configuration database initialized successfully")

        except psycopg2.Error as e:
            logger.error(f"Error initializing guild configuration database: {e}")
            raise

    def add_server_name(self, guild_id: int, name_text: str, created_by: int) -> bool:
        """Add a server name to the rotation list"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Check for duplicates
                    cursor.execute('''
                        SELECT COUNT(*) FROM server_names 
                        WHERE guild_id = %s AND name_text = %s AND is_active = TRUE
                    ''', (guild_id, name_text))

                    if cursor.fetchone()[0] > 0:
                        return False  # Duplicate

                    # Get next order number
                    cursor.execute('''
                        SELECT COALESCE(MAX(name_order), -1) + 1 FROM server_names 
                        WHERE guild_id = %s AND is_active = TRUE
                    ''', (guild_id,))

                    order_num = cursor.fetchone()[0]

                    # Insert the new name
                    cursor.execute('''
                        INSERT INTO server_names (guild_id, name_text, name_order, created_by)
                        VALUES (%s, %s, %s, %s)
                    ''', (guild_id, name_text, order_num, created_by))

                    conn.commit()
                    logger.info(f"Added server name '{name_text}' for guild {guild_id}")
                    return True

        except psycopg2.Error as e:
            logger.error(f"Error adding server name: {e}")
            return False

    def get_server_names(self, guild_id: int) -> List[str]:
        """Get list of server names for a guild"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        SELECT name_text FROM server_names 
                        WHERE guild_id = %s AND is_active = TRUE 
                        ORDER BY name_order ASC
                    ''', (guild_id,))

                    return [row[0] for row in cursor.fetchall()]

        except psycopg2.Error as e:
            logger.error(f"Error getting server names: {e}")
            return []

    def get_server_name_config(self, guild_id: int) -> Dict:
        """Get server name rotation configuration"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        SELECT rotation_enabled, rotation_interval_hours, current_name_index,
                               last_rotation, rotation_mode, backup_original_name
                        FROM server_name_config 
                        WHERE guild_id = %s
                    ''', (guild_id,))

                    row = cursor.fetchone()
                    if row:
                        return {
                            'rotation_enabled': row[0],
                            'rotation_interval_hours': row[1],
                            'current_name_index': row[2],
                            'last_rotation': row[3],
                            'rotation_mode': row[4],
                            'backup_original_name': row[5]
                        }
                    else:
                        return {
                            'rotation_enabled': False,
                            'rotation_interval_hours': 1,
                            'current_name_index': 0,
                            'last_rotation': None,
                            'rotation_mode': 'sequential',
                            'backup_original_name': None
                        }

        except psycopg2.Error as e:
            logger.error(f"Error getting server name config: {e}")
            return {}

    def update_server_name_config(self, guild_id: int, **kwargs) -> bool:
        """Update server name rotation configuration"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Build update query dynamically
                    update_fields = []
                    values = []

                    for key, value in kwargs.items():
                        if key in ['rotation_enabled', 'rotation_interval_hours', 'current_name_index',
                                  'last_rotation', 'rotation_mode', 'backup_original_name',
                                  'price_refresh_enabled', 'price_refresh_interval_minutes', 'last_price_refresh']:
                            update_fields.append(f"{key} = %s")
                            values.append(value)

                    if not update_fields:
                        return False

                    values.append(guild_id)

                    # Upsert configuration
                    cursor.execute(f'''
                        INSERT INTO server_name_config (guild_id, {', '.join(kwargs.keys())})
                        VALUES (%s, {', '.join(['%s'] * len(kwargs))})
                        ON CONFLICT(guild_id) DO UPDATE SET
                        {', '.join(update_fields)},
                        updated_at = CURRENT_TIMESTAMP
                    ''', [guild_id] + list(kwargs.values()) + values[:-1])

                    conn.commit()
                    return True

        except psycopg2.Error as e:
            logger.error(f"Error updating server name config: {e}")
            return False

    def reset_server_names(self, guild_id: int) -> bool:
        """Reset all server names for a guild"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Delete all server names
                    cursor.execute('''
                        DELETE FROM server_names WHERE guild_id = %s
                    ''', (guild_id,))

                    # Reset configuration
                    cursor.execute('''
                        DELETE FROM server_name_config WHERE guild_id = %s
                    ''', (guild_id,))

                    # Clear rotation history
                    cursor.execute('''
                        DELETE FROM name_rotation_history WHERE guild_id = %s
                    ''', (guild_id,))

                    conn.commit()
                    logger.info(f"Reset all server names for guild {guild_id}")
                    return True

        except psycopg2.Error as e:
            logger.error(f"Error resetting server names: {e}")
            return False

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
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Insert or update guild configuration
                    cursor.execute('''
                        INSERT INTO guild_config (guild_id, organization)
                        VALUES (%s, %s)
                        ON CONFLICT(guild_id) DO UPDATE SET
                        organization = EXCLUDED.organization,
                        updated_at = CURRENT_TIMESTAMP
                    ''', (guild_id, organization))

                    conn.commit()
                    logger.info(f"Set organization '{organization}' for guild {guild_id}")
                    return True

        except psycopg2.Error as e:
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
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Insert or update guild configuration
                    cursor.execute('''
                        INSERT INTO guild_config (guild_id, verified_role_name)
                        VALUES (%s, %s)
                        ON CONFLICT(guild_id) DO UPDATE SET
                        verified_role_name = EXCLUDED.verified_role_name,
                        updated_at = CURRENT_TIMESTAMP
                    ''', (guild_id, role_name))

                    conn.commit()
                    logger.info(f"Set verified role '{role_name}' for guild {guild_id}")
                    return True

        except psycopg2.Error as e:
            logger.error(f"Error setting verified role for guild {guild_id}: {e}")
            return False

    def set_log_channel(self, guild_id: int, channel_id: int) -> bool:
        """
        Set the verification log channel for a guild

        Args:
            guild_id: Discord guild ID
            channel_id: Channel ID for verification logs

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Insert or update guild configuration
                    cursor.execute('''
                        INSERT INTO guild_config (guild_id, log_channel_id)
                        VALUES (%s, %s)
                        ON CONFLICT(guild_id) DO UPDATE SET
                        log_channel_id = EXCLUDED.log_channel_id,
                        updated_at = CURRENT_TIMESTAMP
                    ''', (guild_id, channel_id))

                    conn.commit()
                    logger.info(f"Set log channel {channel_id} for guild {guild_id}")
                    return True

        except psycopg2.Error as e:
            logger.error(f"Error setting log channel for guild {guild_id}: {e}")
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
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                    cursor.execute('''
                        SELECT guild_id, organization, verified_role_name, log_channel_id, 
                               updates_channel_id, lifecycle_channel_id, command_prefix,
                               enable_verification, enable_monitoring, enable_logging,
                               created_at, updated_at, confirmation_channel_id
                        FROM guild_config
                        WHERE guild_id = %s
                    ''', (guild_id,))

                    row = cursor.fetchone()
                    if row:
                        return {
                            'guild_id': row['guild_id'],
                            'organization': row['organization'],
                            'verified_role_name': row['verified_role_name'],
                            'log_channel_id': row['log_channel_id'],
                            'updates_channel_id': row['updates_channel_id'],
                            'lifecycle_channel_id': row['lifecycle_channel_id'],
                            'command_prefix': row['command_prefix'],
                            'enable_verification': row['enable_verification'],
                            'enable_monitoring': row['enable_monitoring'],
                            'enable_logging': row['enable_logging'],
                            'created_at': row['created_at'],
                            'updated_at': row['updated_at'],
                            'confirmation_channel_id': row['confirmation_channel_id']
                        }
                    return None

        except psycopg2.Error as e:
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

    def get_log_channel_id(self, guild_id: int) -> Optional[int]:
        """
        Get log channel ID for a guild

        Args:
            guild_id: Discord guild ID

        Returns:
            Optional[int]: Log channel ID if found, None otherwise
        """
        config = self.get_guild_config(guild_id)
        return config['log_channel_id'] if config else None

    def save_verification_config(self, guild_id: int, config: Dict) -> bool:
        """Save verification configuration for a guild"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Handle log channel conversion to int
                    log_channel_id = None
                    if config.get('log_channel'):
                        try:
                            log_channel_id = int(config.get('log_channel'))
                        except (ValueError, TypeError):
                            log_channel_id = None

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
                        guild_id,
                        config.get('organization'),
                        config.get('verified_role_name'),
                        log_channel_id,
                        config.get('enable_verification', True)
                    ))
                    conn.commit()
                    logger.info(f"Saved verification config for guild {guild_id} with log channel {log_channel_id}")
                    return True
        except psycopg2.Error as e:
            logger.error(f"Error saving verification config for guild {guild_id}: {e}")
            return False

    def save_monitoring_config(self, guild_id: int, config: Dict) -> bool:
        """Save monitoring configuration for a guild"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        INSERT INTO guild_config (guild_id, updates_channel_id, lifecycle_channel_id, enable_monitoring)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT(guild_id) DO UPDATE SET
                        updates_channel_id = EXCLUDED.updates_channel_id,
                        lifecycle_channel_id = EXCLUDED.lifecycle_channel_id,
                        enable_monitoring = EXCLUDED.enable_monitoring,
                        updated_at = CURRENT_TIMESTAMP
                    ''', (
                        guild_id,
                        config.get('updates_channel'),
                        config.get('lifecycle_channel'),
                        config.get('enable_monitoring', True)
                    ))
                    conn.commit()
                    logger.info(f"Saved monitoring config for guild {guild_id}")
                    return True
        except psycopg2.Error as e:
            logger.error(f"Error saving monitoring config for guild {guild_id}: {e}")
            return False

    def save_logging_config(self, guild_id: int, config: Dict) -> bool:
        """Save logging configuration for a guild"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    # Handle log channel conversion to int (same as verification config)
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
                        guild_id,
                        log_channel_id,
                        config.get('command_prefix', '!'),
                        config.get('enable_logging', True)
                    ))
                    conn.commit()
                    logger.info(f"Saved logging config for guild {guild_id} with log channel {log_channel_id}")
                    return True
        except psycopg2.Error as e:
            logger.error(f"Error saving logging config for guild {guild_id}: {e}")
            return False

    def save_guild_config(self, guild_id: int, config: Dict) -> bool:
        """
        Save complete guild configuration with all settings

        Args:
            guild_id: Discord guild ID
            config: Dictionary containing all configuration settings

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with psycopg2.connect(self.database_url) as conn:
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

                    confirmation_channel_id = None
                    if config.get('confirmation_channel_id'):
                        try:
                            confirmation_channel_id = int(config.get('confirmation_channel_id'))
                        except (ValueError, TypeError):
                            confirmation_channel_id = None

                    # Ensure organization is uppercase and clean
                    organization = config.get('organization', '').upper().strip() if config.get('organization') else None

                    cursor.execute('''
                        INSERT INTO guild_config (
                            guild_id, organization, verified_role_name, log_channel_id,
                            updates_channel_id, lifecycle_channel_id, command_prefix,
                            enable_verification, enable_monitoring, enable_logging, confirmation_channel_id
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                        confirmation_channel_id = EXCLUDED.confirmation_channel_id,
                        updated_at = CURRENT_TIMESTAMP
                    ''', (
                        guild_id,
                        organization,
                        config.get('verified_role_name'),
                        log_channel_id,
                        updates_channel_id,
                        lifecycle_channel_id,
                        config.get('command_prefix', '!'),
                        config.get('enable_verification', True),
                        config.get('enable_monitoring', True),
                        config.get('enable_logging', True),
                        confirmation_channel_id
                    ))
                    conn.commit()
                    logger.info(f"Saved complete guild config for guild {guild_id}: org={organization}, role={config.get('verified_role_name')}, log_ch={log_channel_id}, updates_ch={updates_channel_id}, confirmation_ch={confirmation_channel_id}")
                    return True
        except psycopg2.Error as e:
            logger.error(f"Error saving guild config for guild {guild_id}: {e}")
            return False

    def set_updates_channel(self, guild_id: int, channel_id: int) -> bool:
        """
        Set the updates channel for a guild

        Args:
            guild_id: Discord guild ID
            channel_id: Discord channel ID for updates

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        INSERT INTO guild_config (guild_id, updates_channel_id)
                        VALUES (%s, %s)
                        ON CONFLICT (guild_id)
                        DO UPDATE SET updates_channel_id = %s
                    ''', (guild_id, channel_id, channel_id))
                    conn.commit()
                    logger.info(f"Set updates channel {channel_id} for guild {guild_id}")
                    return True

        except psycopg2.Error as e:
            logger.error(f"Error setting updates channel for guild {guild_id}: {e}")
            return False

    def get_updates_channel_id(self, guild_id: int) -> Optional[int]:
        """
        Get updates channel ID for a guild

        Args:
            guild_id: Discord guild ID

        Returns:
            Optional[int]: Updates channel ID if found, None otherwise
        """
        config = self.get_guild_config(guild_id)
        return config['updates_channel_id'] if config else None

    def set_lifecycle_channel(self, guild_id: int, channel_id: int) -> bool:
        """
        Set the lifecycle channel for a guild

        Args:
            guild_id: Discord guild ID
            channel_id: Discord channel ID

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        INSERT INTO guild_config (guild_id, lifecycle_channel_id)
                        VALUES (%s, %s)
                        ON CONFLICT (guild_id)
                        DO UPDATE SET lifecycle_channel_id = %s
                    ''', (guild_id, channel_id, channel_id))

                    conn.commit()
                    logger.info(f"Set lifecycle channel {channel_id} for guild {guild_id}")
                    return True

        except psycopg2.Error as e:
            logger.error(f"Error setting lifecycle channel for guild {guild_id}: {e}")
            return False

    def get_lifecycle_channel_id(self, guild_id: int) -> Optional[int]:
        """
        Get lifecycle channel ID for a guild

        Args:
            guild_id: Discord guild ID

        Returns:
            Optional[int]: Lifecycle channel ID if found, None otherwise
        """
        try:
            config = self.get_guild_config(guild_id)
            return config['lifecycle_channel_id'] if config and 'lifecycle_channel_id' in config else None
        except Exception as e:
            logger.error(f"Error getting lifecycle channel ID for guild {guild_id}: {e}")
            return None

    def set_confirmation_channel(self, guild_id: int, channel_id: int) -> bool:
        """
        Set the confirmation channel for a guild

        Args:
            guild_id: Discord guild ID
            channel_id: Discord channel ID for prize confirmations

        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        INSERT INTO guild_config (guild_id, confirmation_channel_id)
                        VALUES (%s, %s)
                        ON CONFLICT (guild_id)
                        DO UPDATE SET confirmation_channel_id = %s
                    ''', (guild_id, channel_id, channel_id))

                    conn.commit()
                    logger.info(f"Set confirmation channel {channel_id} for guild {guild_id}")
                    return True

        except psycopg2.Error as e:
            logger.error(f"Error setting confirmation channel for guild {guild_id}: {e}")
            return False

    def get_confirmation_channel_id(self, guild_id: int) -> Optional[int]:
        """
        Get confirmation channel ID for a guild

        Args:
            guild_id: Discord guild ID

        Returns:
            Optional[int]: Confirmation channel ID if found, None otherwise
        """
        try:
            config = self.get_guild_config(guild_id)
            return config['confirmation_channel_id'] if config and 'confirmation_channel_id' in config else None
        except Exception as e:
            logger.error(f"Error getting confirmation channel ID for guild {guild_id}: {e}")
            return None

    def get_all_lifecycle_channels(self) -> list:
        """
        Get all guilds with lifecycle channels configured

        Returns:
            list: List of dictionaries with guild_id and lifecycle_channel_id keys
        """
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                    cursor.execute('''
                        SELECT guild_id, lifecycle_channel_id
                        FROM guild_config
                        WHERE lifecycle_channel_id IS NOT NULL
                    ''')

                    rows = cursor.fetchall()
                    return [
                        {
                            'guild_id': row['guild_id'],
                            'lifecycle_channel_id': row['lifecycle_channel_id']
                        }
                        for row in rows
                    ]

        except psycopg2.Error as e:
            logger.error(f"Error getting lifecycle channels: {e}")
            return []

    def get_all_guild_configs(self) -> list:
        """
        Get all guild configurations

        Returns:
            list: List of all guild configurations
        """
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                    cursor.execute('''
                        SELECT guild_id, organization, verified_role_name, log_channel_id, updates_channel_id, lifecycle_channel_id, created_at, updated_at
                        FROM guild_config
                        ORDER BY updated_at DESC
                    ''')

                    rows = cursor.fetchall()
                    return [
                        {
                            'guild_id': row['guild_id'],
                            'organization': row['organization'],
                            'verified_role_name': row['verified_role_name'],
                            'log_channel_id': row['log_channel_id'],
                            'updates_channel_id': row['updates_channel_id'],
                            'lifecycle_channel_id': row['lifecycle_channel_id'],
                            'created_at': row['created_at'],
                            'updated_at': row['updated_at']
                        }
                        for row in rows
                    ]

        except psycopg2.Error as e:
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
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('DELETE FROM guild_config WHERE guild_id = %s', (guild_id,))
                    conn.commit()

                    if cursor.rowcount > 0:
                        logger.info(f"Deleted guild config for guild {guild_id}")
                        return True
                    else:
                        logger.warning(f"No guild config found to delete for guild {guild_id}")
                        return False

        except psycopg2.Error as e:
            logger.error(f"Error deleting guild config for guild {guild_id}: {e}")
            return False
 psycopg2.connect(self.database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('DELETE FROM guild_config WHERE guild_id = %s', (guild_id,))
                    conn.commit()

                    if cursor.rowcount > 0:
                        logger.info(f"Deleted guild config for guild {guild_id}")
                        return True
                    else:
                        logger.warning(f"No guild config found to delete for guild {guild_id}")
                        return False

        except psycopg2.Error as e:
            logger.error(f"Error deleting guild config for guild {guild_id}: {e}")
            return False