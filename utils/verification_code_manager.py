#!/usr/bin/env python3
"""
Verification Code Manager for CARTEL Bot
Enhanced verification code handling with improved loading and error recovery
"""

import os
import sqlite3
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import json
import random
import string

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VerificationCodeManager:
    """Enhanced verification code management with improved loading and error handling"""
    
    def __init__(self, db_file: str = "verification.db"):
        self.db_file = db_file
        self._init_database()
    
    def _init_database(self):
        """Initialize verification code database with enhanced schema"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                # Create enhanced verification_codes table
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS verification_codes_enhanced (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        discord_id INTEGER NOT NULL,
                        sc_handle TEXT NOT NULL,
                        verification_code TEXT UNIQUE NOT NULL,
                        guild_id INTEGER,
                        created_at TEXT NOT NULL,
                        expires_at TEXT NOT NULL,
                        is_used BOOLEAN DEFAULT FALSE,
                        used_at TEXT,
                        attempts INTEGER DEFAULT 0,
                        last_accessed TEXT,
                        status TEXT DEFAULT 'active'
                    )
                ''')
                
                # Create index for faster lookups
                conn.execute('''
                    CREATE INDEX IF NOT EXISTS idx_verification_codes_discord_id 
                    ON verification_codes_enhanced(discord_id)
                ''')
                conn.execute('''
                    CREATE INDEX IF NOT EXISTS idx_verification_codes_code 
                    ON verification_codes_enhanced(verification_code)
                ''')
                conn.execute('''
                    CREATE INDEX IF NOT EXISTS idx_verification_codes_status 
                    ON verification_codes_enhanced(status)
                ''')
                
                # Create code_load_history table for debugging
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS code_load_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        discord_id INTEGER NOT NULL,
                        action TEXT NOT NULL,
                        success BOOLEAN NOT NULL,
                        error_message TEXT,
                        timestamp TEXT NOT NULL,
                        additional_data TEXT
                    )
                ''')
                
                conn.commit()
                logger.info("Enhanced verification code database initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing verification code database: {e}")
            raise
    
    def generate_unique_code(self) -> str:
        """Generate a unique verification code"""
        max_attempts = 100
        
        for attempt in range(max_attempts):
            # Generate code in format: CARTEL-XXXXXXXXXX (10 digits)
            digits = ''.join(random.choices(string.digits, k=10))
            code = f"CARTEL-{digits}"
            
            # Check if code already exists
            if not self.code_exists(code):
                return code
            
            logger.warning(f"Code collision detected on attempt {attempt + 1}: {code}")
        
        # If we somehow reach here, add timestamp for uniqueness
        timestamp = str(int(datetime.now().timestamp()))[-6:]
        return f"CARTEL-{timestamp}{random.randint(1000, 9999)}"
    
    def code_exists(self, verification_code: str) -> bool:
        """Check if verification code already exists"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute(
                    "SELECT id FROM verification_codes_enhanced WHERE verification_code = ?",
                    (verification_code,)
                )
                return cursor.fetchone() is not None
        except Exception as e:
            logger.error(f"Error checking code existence: {e}")
            return True  # Assume exists to be safe
    
    def create_verification_code(self, discord_id: int, sc_handle: str, 
                               guild_id: int = None, expires_in_hours: int = 24) -> Optional[str]:
        """Create a new verification code with enhanced error handling"""
        try:
            # Remove existing codes for this user
            self.remove_user_codes(discord_id)
            
            # Generate unique code
            verification_code = self.generate_unique_code()
            
            # Calculate expiry
            created_at = datetime.utcnow()
            expires_at = created_at + timedelta(hours=expires_in_hours)
            
            with sqlite3.connect(self.db_file) as conn:
                conn.execute('''
                    INSERT INTO verification_codes_enhanced 
                    (discord_id, sc_handle, verification_code, guild_id, created_at, expires_at, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    discord_id, sc_handle, verification_code, guild_id,
                    created_at.isoformat() + 'Z', expires_at.isoformat() + 'Z', 'active'
                ))
                conn.commit()
            
            # Log successful creation
            self.log_action(discord_id, "code_created", True, 
                          additional_data={"sc_handle": sc_handle, "code": verification_code})
            
            logger.info(f"Created verification code for user {discord_id}: {verification_code}")
            return verification_code
            
        except Exception as e:
            # Log failed creation
            self.log_action(discord_id, "code_creation_failed", False, str(e))
            logger.error(f"Error creating verification code for user {discord_id}: {e}")
            return None
    
    def get_verification_code(self, discord_id: int) -> Optional[Dict[str, Any]]:
        """Get verification code with enhanced error handling and logging"""
        try:
            # Log access attempt
            self.log_action(discord_id, "code_access_attempted", True)
            
            with sqlite3.connect(self.db_file) as conn:
                conn.row_factory = sqlite3.Row
                
                # First try enhanced table
                cursor = conn.execute('''
                    SELECT * FROM verification_codes_enhanced
                    WHERE discord_id = ? AND is_used = FALSE AND status = 'active'
                    ORDER BY created_at DESC LIMIT 1
                ''', (discord_id,))
                
                row = cursor.fetchone()
                
                # If not found in enhanced table, check original table as fallback
                if not row:
                    try:
                        cursor = conn.execute('''
                            SELECT * FROM verification_codes
                            WHERE discord_id = ? AND is_used = FALSE
                            ORDER BY created_at DESC LIMIT 1
                        ''', (discord_id,))
                        row = cursor.fetchone()
                        
                        # If found in original table, migrate to enhanced table
                        if row:
                            logger.info(f"Migrating verification code for user {discord_id} to enhanced table")
                            self._migrate_code_to_enhanced(dict(row))
                    except sqlite3.OperationalError:
                        # Original table doesn't exist, that's fine
                        pass
                
                if not row:
                    self.log_action(discord_id, "code_not_found", True)
                    return None
                
                # Check if expired
                expires_at = datetime.fromisoformat(row['expires_at'].replace('Z', '+00:00'))
                if datetime.utcnow() > expires_at:
                    # Mark as expired
                    conn.execute('''
                        UPDATE verification_codes_enhanced 
                        SET status = 'expired' 
                        WHERE id = ?
                    ''', (row['id'],))
                    conn.commit()
                    
                    self.log_action(discord_id, "code_expired", True, 
                                  additional_data={"expired_at": expires_at.isoformat()})
                    return None
                
                # Update last accessed time
                conn.execute('''
                    UPDATE verification_codes_enhanced 
                    SET last_accessed = ?, attempts = attempts + 1
                    WHERE id = ?
                ''', (datetime.utcnow().isoformat() + 'Z', row['id']))
                conn.commit()
                
                # Convert to dict and log successful access
                result = dict(row)
                self.log_action(discord_id, "code_loaded_successfully", True,
                              additional_data={"code": result['verification_code']})
                
                return result
                
        except Exception as e:
            # Log failed access
            self.log_action(discord_id, "code_access_failed", False, str(e))
            logger.error(f"Error getting verification code for user {discord_id}: {e}")
            return None
    
    def _migrate_code_to_enhanced(self, code_data: Dict[str, Any]) -> bool:
        """Migrate verification code from original table to enhanced table"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO verification_codes_enhanced 
                    (discord_id, sc_handle, verification_code, created_at, expires_at, is_used, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    code_data['discord_id'], code_data['sc_handle'], 
                    code_data['verification_code'], code_data['created_at'],
                    code_data['expires_at'], code_data.get('is_used', False), 'active'
                ))
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"Error migrating code to enhanced table: {e}")
            return False
    
    def remove_user_codes(self, discord_id: int) -> int:
        """Remove all codes for a user"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute(
                    "DELETE FROM verification_codes_enhanced WHERE discord_id = ?",
                    (discord_id,)
                )
                count = cursor.rowcount
                conn.commit()
                
                # Also try original table
                try:
                    cursor = conn.execute(
                        "DELETE FROM verification_codes WHERE discord_id = ?",
                        (discord_id,)
                    )
                    count += cursor.rowcount
                    conn.commit()
                except sqlite3.OperationalError:
                    pass  # Original table doesn't exist
                
                if count > 0:
                    self.log_action(discord_id, "codes_removed", True,
                                  additional_data={"count": count})
                
                return count
        except Exception as e:
            logger.error(f"Error removing codes for user {discord_id}: {e}")
            return 0
    
    def mark_code_used(self, discord_id: int) -> bool:
        """Mark verification code as used"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                cursor = conn.execute('''
                    UPDATE verification_codes_enhanced 
                    SET is_used = TRUE, used_at = ?, status = 'used'
                    WHERE discord_id = ? AND is_used = FALSE
                ''', (datetime.utcnow().isoformat() + 'Z', discord_id))
                
                success = cursor.rowcount > 0
                conn.commit()
                
                # Also try original table
                if not success:
                    try:
                        cursor = conn.execute('''
                            UPDATE verification_codes 
                            SET is_used = TRUE
                            WHERE discord_id = ? AND is_used = FALSE
                        ''', (discord_id,))
                        success = cursor.rowcount > 0
                        conn.commit()
                    except sqlite3.OperationalError:
                        pass
                
                self.log_action(discord_id, "code_marked_used", success)
                return success
                
        except Exception as e:
            self.log_action(discord_id, "mark_used_failed", False, str(e))
            logger.error(f"Error marking code as used for user {discord_id}: {e}")
            return False
    
    def log_action(self, discord_id: int, action: str, success: bool, 
                   error_message: str = None, additional_data: Dict = None) -> None:
        """Log verification code actions for debugging"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.execute('''
                    INSERT INTO code_load_history 
                    (discord_id, action, success, error_message, timestamp, additional_data)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    discord_id, action, success, error_message,
                    datetime.utcnow().isoformat() + 'Z',
                    json.dumps(additional_data) if additional_data else None
                ))
                conn.commit()
        except Exception as e:
            logger.error(f"Error logging action: {e}")
    
    def get_user_history(self, discord_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """Get user's verification code history for debugging"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute('''
                    SELECT * FROM code_load_history
                    WHERE discord_id = ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (discord_id, limit))
                
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Error getting user history: {e}")
            return []
    
    def cleanup_expired_codes(self) -> int:
        """Clean up expired verification codes"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                # Mark expired codes
                cursor = conn.execute('''
                    UPDATE verification_codes_enhanced 
                    SET status = 'expired'
                    WHERE expires_at < ? AND status = 'active'
                ''', (datetime.utcnow().isoformat() + 'Z',))
                
                updated_count = cursor.rowcount
                
                # Delete old expired codes (older than 7 days)
                week_ago = datetime.utcnow() - timedelta(days=7)
                cursor = conn.execute('''
                    DELETE FROM verification_codes_enhanced
                    WHERE status = 'expired' AND expires_at < ?
                ''', (week_ago.isoformat() + 'Z',))
                
                deleted_count = cursor.rowcount
                conn.commit()
                
                if updated_count > 0 or deleted_count > 0:
                    logger.info(f"Cleanup: marked {updated_count} codes as expired, deleted {deleted_count} old codes")
                
                return updated_count + deleted_count
                
        except Exception as e:
            logger.error(f"Error cleaning up expired codes: {e}")
            return 0
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get verification code statistics"""
        try:
            with sqlite3.connect(self.db_file) as conn:
                conn.row_factory = sqlite3.Row
                
                stats = {}
                
                # Total codes
                cursor = conn.execute("SELECT COUNT(*) as count FROM verification_codes_enhanced")
                stats['total_codes'] = cursor.fetchone()['count']
                
                # Active codes
                cursor = conn.execute("SELECT COUNT(*) as count FROM verification_codes_enhanced WHERE status = 'active'")
                stats['active_codes'] = cursor.fetchone()['count']
                
                # Used codes
                cursor = conn.execute("SELECT COUNT(*) as count FROM verification_codes_enhanced WHERE status = 'used'")
                stats['used_codes'] = cursor.fetchone()['count']
                
                # Expired codes
                cursor = conn.execute("SELECT COUNT(*) as count FROM verification_codes_enhanced WHERE status = 'expired'")
                stats['expired_codes'] = cursor.fetchone()['count']
                
                # Recent activity (last 24 hours)
                yesterday = datetime.utcnow() - timedelta(hours=24)
                cursor = conn.execute('''
                    SELECT COUNT(*) as count FROM code_load_history 
                    WHERE timestamp > ? AND action = 'code_loaded_successfully'
                ''', (yesterday.isoformat() + 'Z',))
                stats['successful_loads_24h'] = cursor.fetchone()['count']
                
                cursor = conn.execute('''
                    SELECT COUNT(*) as count FROM code_load_history 
                    WHERE timestamp > ? AND action = 'code_access_failed'
                ''', (yesterday.isoformat() + 'Z',))
                stats['failed_loads_24h'] = cursor.fetchone()['count']
                
                return stats
                
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {}

# Initialize global verification code manager
try:
    verification_code_manager = VerificationCodeManager()
    logger.info("Enhanced verification code manager initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize verification code manager: {e}")
    verification_code_manager = None