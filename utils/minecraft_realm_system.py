#!/usr/bin/env python3
"""
Minecraft Realm Management System
Handles user invitations and removals from Minecraft realms
"""

import sqlite3
import logging
import asyncio
import aiohttp
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple
import os
import hashlib
import hmac

logger = logging.getLogger(__name__)

class MinecraftRealmSystem:
    def __init__(self):
        self.db_path = "minecraft_realm.db"
        self.init_database()
        
    def init_database(self):
        """Initialize the Minecraft realm database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Realm configurations table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS realm_configs (
                    guild_id INTEGER PRIMARY KEY,
                    realm_name TEXT NOT NULL,
                    realm_id TEXT,
                    realm_code TEXT,
                    invitation_method TEXT DEFAULT 'invite_link',
                    setup_method TEXT DEFAULT 'invite_link',
                    max_players INTEGER DEFAULT 10,
                    whitelist_enabled BOOLEAN DEFAULT TRUE,
                    auto_approve BOOLEAN DEFAULT FALSE,
                    admin_channel_id INTEGER,
                    log_channel_id INTEGER,
                    verification_required BOOLEAN DEFAULT TRUE,
                    api_token TEXT,
                    auto_invite BOOLEAN DEFAULT FALSE,
                    realm_api_url TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Add columns if they don't exist (for existing databases)
            try:
                cursor.execute('ALTER TABLE realm_configs ADD COLUMN invitation_method TEXT DEFAULT "invite_link"')
            except:
                pass
                
            try:
                cursor.execute('ALTER TABLE realm_configs ADD COLUMN setup_method TEXT DEFAULT "invite_link"')
            except:
                pass
            
            # Realm members table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS realm_members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    discord_user_id INTEGER NOT NULL,
                    minecraft_username TEXT NOT NULL,
                    minecraft_uuid TEXT,
                    status TEXT DEFAULT 'pending',
                    invited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    approved_at TIMESTAMP,
                    removed_at TIMESTAMP,
                    invited_by INTEGER,
                    approved_by INTEGER,
                    removal_reason TEXT,
                    UNIQUE(guild_id, discord_user_id),
                    FOREIGN KEY (guild_id) REFERENCES realm_configs (guild_id)
                )
            ''')
            
            # Realm invitations queue
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS realm_invitations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    discord_user_id INTEGER NOT NULL,
                    minecraft_username TEXT NOT NULL,
                    request_type TEXT DEFAULT 'invite',
                    status TEXT DEFAULT 'pending',
                    requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processed_at TIMESTAMP,
                    processed_by INTEGER,
                    notes TEXT,
                    FOREIGN KEY (guild_id) REFERENCES realm_configs (guild_id)
                )
            ''')
            
            # Realm activity log
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS realm_activity (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    discord_user_id INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    minecraft_username TEXT,
                    details TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (guild_id) REFERENCES realm_configs (guild_id)
                )
            ''')
            
            conn.commit()
            conn.close()
            logger.info("Minecraft realm database initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing realm database: {e}")
            
    def get_db_connection(self):
        """Get database connection with proper configuration"""
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=30000")
        conn.row_factory = sqlite3.Row
        return conn
    
    def configure_realm(self, guild_id: int, realm_name: str, realm_code: str = None, 
                       max_players: int = 10, admin_channel_id: int = None, 
                       log_channel_id: int = None, verification_required: bool = True,
                       api_token: str = None, auto_invite: bool = False) -> bool:
        """Configure realm settings for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO realm_configs 
                (guild_id, realm_name, realm_code, max_players, admin_channel_id, 
                 log_channel_id, verification_required, api_token, auto_invite, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (guild_id, realm_name, realm_code, max_players, admin_channel_id, 
                  log_channel_id, verification_required, api_token, auto_invite))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Error configuring realm: {e}")
            return False
    
    def get_realm_config(self, guild_id: int) -> Optional[Dict]:
        """Get realm configuration for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM realm_configs WHERE guild_id = ?', (guild_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return dict(row)
            return None
            
        except Exception as e:
            logger.error(f"Error getting realm config: {e}")
            return None
    
    def request_realm_invite(self, guild_id: int, discord_user_id: int, 
                           minecraft_username: str) -> Tuple[bool, str]:
        """Request invitation to the realm"""
        try:
            # Validate Minecraft username format
            if not self.validate_minecraft_username(minecraft_username):
                return False, "Invalid Minecraft username format"
            
            # Check if user already has a pending or active request
            existing_status = self.get_user_realm_status(guild_id, discord_user_id)
            if existing_status in ['pending', 'approved', 'active']:
                return False, f"You already have a {existing_status} request/membership"
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Add to invitations queue
            cursor.execute('''
                INSERT OR REPLACE INTO realm_invitations 
                (guild_id, discord_user_id, minecraft_username, request_type, status)
                VALUES (?, ?, ?, 'invite', 'pending')
            ''', (guild_id, discord_user_id, minecraft_username))
            
            # Log activity
            cursor.execute('''
                INSERT INTO realm_activity 
                (guild_id, discord_user_id, action, minecraft_username, details)
                VALUES (?, ?, 'invite_requested', ?, 'User requested realm invitation')
            ''', (guild_id, discord_user_id, minecraft_username))
            
            conn.commit()
            conn.close()
            
            return True, f"Invitation request submitted for **{minecraft_username}**"
            
        except Exception as e:
            logger.error(f"Error requesting realm invite: {e}")
            return False, "Database error occurred"
    
    def request_realm_removal(self, guild_id: int, discord_user_id: int, 
                            reason: str = "User requested removal") -> Tuple[bool, str]:
        """Request removal from the realm"""
        try:
            # Check if user is actually in the realm
            user_status = self.get_user_realm_status(guild_id, discord_user_id)
            if user_status not in ['approved', 'active']:
                return False, "You are not currently a member of this realm"
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Get user's Minecraft username
            cursor.execute('''
                SELECT minecraft_username FROM realm_members 
                WHERE guild_id = ? AND discord_user_id = ?
            ''', (guild_id, discord_user_id))
            
            row = cursor.fetchone()
            if not row:
                return False, "Membership record not found"
            
            minecraft_username = row['minecraft_username']
            
            # Update member status to removed
            cursor.execute('''
                UPDATE realm_members 
                SET status = 'removed', removed_at = CURRENT_TIMESTAMP, removal_reason = ?
                WHERE guild_id = ? AND discord_user_id = ?
            ''', (reason, guild_id, discord_user_id))
            
            # Add to invitations queue for processing
            cursor.execute('''
                INSERT INTO realm_invitations 
                (guild_id, discord_user_id, minecraft_username, request_type, status)
                VALUES (?, ?, ?, 'remove', 'pending')
            ''', (guild_id, discord_user_id, minecraft_username))
            
            # Log activity
            cursor.execute('''
                INSERT INTO realm_activity 
                (guild_id, discord_user_id, action, minecraft_username, details)
                VALUES (?, ?, 'removal_requested', ?, ?)
            ''', (guild_id, discord_user_id, minecraft_username, reason))
            
            conn.commit()
            conn.close()
            
            return True, f"Removal request submitted for **{minecraft_username}**"
            
        except Exception as e:
            logger.error(f"Error requesting realm removal: {e}")
            return False, "Database error occurred"
    
    def get_user_realm_status(self, guild_id: int, discord_user_id: int) -> Optional[str]:
        """Get user's current realm status"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Check member status
            cursor.execute('''
                SELECT status FROM realm_members 
                WHERE guild_id = ? AND discord_user_id = ? AND status != 'removed'
            ''', (guild_id, discord_user_id))
            
            row = cursor.fetchone()
            if row:
                conn.close()
                return row['status']
            
            # Check pending invitations
            cursor.execute('''
                SELECT status FROM realm_invitations 
                WHERE guild_id = ? AND discord_user_id = ? AND status = 'pending'
                ORDER BY requested_at DESC LIMIT 1
            ''', (guild_id, discord_user_id))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return 'pending'
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting user realm status: {e}")
            return None
    
    def get_pending_invitations(self, guild_id: int) -> List[Dict]:
        """Get all pending invitations for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM realm_invitations 
                WHERE guild_id = ? AND status = 'pending'
                ORDER BY requested_at ASC
            ''', (guild_id,))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"Error getting pending invitations: {e}")
            return []
    
    def approve_invitation(self, guild_id: int, invitation_id: int, 
                          approved_by: int) -> Tuple[bool, str]:
        """Approve a pending invitation"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Get invitation details
            cursor.execute('''
                SELECT * FROM realm_invitations 
                WHERE id = ? AND guild_id = ? AND status = 'pending'
            ''', (invitation_id, guild_id))
            
            invitation = cursor.fetchone()
            if not invitation:
                return False, "Invitation not found or already processed"
            
            discord_user_id = invitation['discord_user_id']
            minecraft_username = invitation['minecraft_username']
            request_type = invitation['request_type']
            
            if request_type == 'invite':
                # Add to realm members
                cursor.execute('''
                    INSERT OR REPLACE INTO realm_members 
                    (guild_id, discord_user_id, minecraft_username, status, 
                     approved_at, approved_by)
                    VALUES (?, ?, ?, 'approved', CURRENT_TIMESTAMP, ?)
                ''', (guild_id, discord_user_id, minecraft_username, approved_by))
                
                action = 'invite_approved'
                message = f"Invitation approved for **{minecraft_username}**"
                
            elif request_type == 'remove':
                # Update existing member to removed
                cursor.execute('''
                    UPDATE realm_members 
                    SET status = 'removed', removed_at = CURRENT_TIMESTAMP
                    WHERE guild_id = ? AND discord_user_id = ?
                ''', (guild_id, discord_user_id))
                
                action = 'removal_approved'
                message = f"Removal approved for **{minecraft_username}**"
            
            # Update invitation status
            cursor.execute('''
                UPDATE realm_invitations 
                SET status = 'approved', processed_at = CURRENT_TIMESTAMP, processed_by = ?
                WHERE id = ?
            ''', (approved_by, invitation_id))
            
            # Log activity
            cursor.execute('''
                INSERT INTO realm_activity 
                (guild_id, discord_user_id, action, minecraft_username, details)
                VALUES (?, ?, ?, ?, ?)
            ''', (guild_id, discord_user_id, action, minecraft_username, 
                  f"Processed by admin {approved_by}"))
            
            conn.commit()
            conn.close()
            
            return True, message
            
        except Exception as e:
            logger.error(f"Error approving invitation: {e}")
            return False, "Database error occurred"
    
    def reject_invitation(self, guild_id: int, invitation_id: int, 
                         rejected_by: int, reason: str = None) -> Tuple[bool, str]:
        """Reject a pending invitation"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Get invitation details
            cursor.execute('''
                SELECT * FROM realm_invitations 
                WHERE id = ? AND guild_id = ? AND status = 'pending'
            ''', (invitation_id, guild_id))
            
            invitation = cursor.fetchone()
            if not invitation:
                return False, "Invitation not found or already processed"
            
            minecraft_username = invitation['minecraft_username']
            
            # Update invitation status
            cursor.execute('''
                UPDATE realm_invitations 
                SET status = 'rejected', processed_at = CURRENT_TIMESTAMP, 
                    processed_by = ?, notes = ?
                WHERE id = ?
            ''', (rejected_by, reason, invitation_id))
            
            # Log activity
            cursor.execute('''
                INSERT INTO realm_activity 
                (guild_id, discord_user_id, action, minecraft_username, details)
                VALUES (?, ?, 'invitation_rejected', ?, ?)
            ''', (guild_id, invitation['discord_user_id'], minecraft_username, 
                  f"Rejected by admin {rejected_by}: {reason or 'No reason provided'}"))
            
            conn.commit()
            conn.close()
            
            return True, f"Invitation rejected for **{minecraft_username}**"
            
        except Exception as e:
            logger.error(f"Error rejecting invitation: {e}")
            return False, "Database error occurred"
    
    def get_realm_members(self, guild_id: int) -> List[Dict]:
        """Get all realm members for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM realm_members 
                WHERE guild_id = ? AND status IN ('approved', 'active')
                ORDER BY approved_at DESC
            ''', (guild_id,))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
            
        except Exception as e:
            logger.error(f"Error getting realm members: {e}")
            return []
    
    def get_invitation_details(self, invitation_id: int) -> Dict:
        """Get invitation details by invitation ID"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM realm_invitations 
                WHERE id = ?
            ''', (invitation_id,))
            
            invitation = cursor.fetchone()
            conn.close()
            
            if invitation:
                return {
                    'invitation_id': invitation['id'],
                    'guild_id': invitation['guild_id'],
                    'discord_user_id': invitation['discord_user_id'],
                    'minecraft_username': invitation['minecraft_username'],
                    'request_type': invitation['request_type'],
                    'status': invitation['status'],
                    'requested_at': invitation['requested_at'],
                    'processed_at': invitation['processed_at'],
                    'processed_by': invitation['processed_by'],
                    'notes': invitation['notes']
                }
            else:
                return {}
                
        except Exception as e:
            logger.error(f"Error getting invitation details: {e}")
            return {}

    def get_realm_stats(self, guild_id: int) -> Dict:
        """Get realm statistics"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Get member counts
            cursor.execute('''
                SELECT 
                    COUNT(CASE WHEN status = 'approved' THEN 1 END) as active_members,
                    COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending_members,
                    COUNT(CASE WHEN status = 'removed' THEN 1 END) as removed_members
                FROM realm_members WHERE guild_id = ?
            ''', (guild_id,))
            
            member_stats = cursor.fetchone()
            
            # Get pending invitations
            cursor.execute('''
                SELECT COUNT(*) as pending_invitations 
                FROM realm_invitations 
                WHERE guild_id = ? AND status = 'pending'
            ''', (guild_id,))
            
            invitation_stats = cursor.fetchone()
            
            # Get recent activity count
            cursor.execute('''
                SELECT COUNT(*) as recent_activity 
                FROM realm_activity 
                WHERE guild_id = ? AND timestamp > datetime('now', '-7 days')
            ''', (guild_id,))
            
            activity_stats = cursor.fetchone()
            
            conn.close()
            
            return {
                'active_members': member_stats['active_members'] or 0,
                'pending_members': member_stats['pending_members'] or 0,
                'removed_members': member_stats['removed_members'] or 0,
                'pending_invitations': invitation_stats['pending_invitations'] or 0,
                'recent_activity': activity_stats['recent_activity'] or 0
            }
            
        except Exception as e:
            logger.error(f"Error getting realm stats: {e}")
            return {}
    
    def validate_minecraft_username(self, username: str) -> bool:
        """Validate Minecraft username format"""
        if not username:
            return False
        
        # Minecraft usernames: 3-16 characters, alphanumeric and underscore only
        if len(username) < 3 or len(username) > 16:
            return False
        
        import re
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return False
        
        return True
    
    async def get_minecraft_uuid(self, username: str) -> Optional[str]:
        """Get Minecraft UUID from username using Mojang API"""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"https://api.mojang.com/users/profiles/minecraft/{username}"
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('id')
                    return None
        except Exception as e:
            logger.error(f"Error getting Minecraft UUID: {e}")
            return None
    
    def configure_invite_link(self, guild_id: int, realm_name: str, realm_code: str) -> bool:
        """Configure realm using invite link method"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Insert or update realm configuration
            cursor.execute('''
                INSERT OR REPLACE INTO realm_configs 
                (guild_id, realm_name, realm_code, max_players, whitelist_enabled, 
                 auto_approve, verification_required, auto_invite, invitation_method, updated_at)
                VALUES (?, ?, ?, 10, 1, 0, 1, 0, 'invite_link', ?)
            ''', (guild_id, realm_name, realm_code, datetime.now().isoformat()))
            
            conn.commit()
            conn.close()
            
            # Log the configuration
            self.log_activity(guild_id, 0, 'realm_configured', None, 
                            f"Invite link method configured for realm: {realm_name}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error configuring invite link: {e}")
            return False
    
    def configure_api_integration(self, guild_id: int, realm_name: str, api_token: str) -> bool:
        """Configure realm using API integration method"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Insert or update realm configuration
            cursor.execute('''
                INSERT OR REPLACE INTO realm_configs 
                (guild_id, realm_name, api_token, max_players, whitelist_enabled, 
                 auto_approve, verification_required, auto_invite, invitation_method, updated_at)
                VALUES (?, ?, ?, 10, 1, 0, 1, 1, 'api_integration', ?)
            ''', (guild_id, realm_name, api_token, datetime.now().isoformat()))
            
            conn.commit()
            conn.close()
            
            # Log the configuration
            self.log_activity(guild_id, 0, 'realm_configured', None, 
                            f"API integration method configured for realm: {realm_name}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error configuring API integration: {e}")
            return False

    def log_activity(self, guild_id: int, discord_user_id: int, action: str, 
                    minecraft_username: str = None, details: str = None):
        """Log realm activity"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO realm_activity 
                (guild_id, discord_user_id, action, minecraft_username, details)
                VALUES (?, ?, ?, ?, ?)
            ''', (guild_id, discord_user_id, action, minecraft_username, details))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error logging activity: {e}")
    
    async def auto_invite_player(self, guild_id: int, minecraft_username: str, 
                                discord_user_id: int = None) -> Tuple[bool, str]:
        """Automatically invite a player to the realm using API"""
        try:
            import aiohttp
            import json
            
            config = self.get_realm_config(guild_id)
            logger.info(f"Auto-invite attempt - Guild: {guild_id}, User: {minecraft_username}")
            logger.info(f"Config found: {bool(config)}")
            
            if not config:
                return False, "No realm configuration found. Use /minecraft-realm configure to set up the realm first."
                
            if not config.get('api_token'):
                return False, "No API token configured. Use /minecraft-realm configure to add your bearer token."
                
            if not config.get('auto_invite'):
                return False, "Auto-invite is disabled. Use /minecraft-realm configure to enable automatic invitations."
            
            api_token = config['api_token']
            realm_id = config.get('realm_id') or config.get('realm_code')
            
            if not realm_id:
                return False, "Realm ID not configured. Use /minecraft-realm configure to set your realm ID."
            
            # Get Minecraft UUID first
            uuid = await self.get_minecraft_uuid(minecraft_username)
            if not uuid:
                return False, f"Could not find Minecraft account for {minecraft_username}"
            
            # Use the correct Minecraft Realms API endpoint for Java Edition
            # The realm_id is the numeric ID of the realm from the realms list
            api_endpoint = f"https://pc.realms.minecraft.net/worlds/{realm_id}/invite/{uuid}"
            
            headers = {
                'Authorization': f'Bearer {api_token}',
                'Content-Type': 'application/json',
                'User-Agent': 'Minecraft/1.20.4',
                'X-Requested-With': 'XMLHttpRequest'
            }
            
            payload = {
                'uuid': uuid,
                'name': minecraft_username,
                'xuid': None,
                'permission': 'MEMBER'
            }
            
            # Define potential API endpoints for Minecraft Realms
            potential_endpoints = [
                f"https://pc.realms.minecraft.net/worlds/{realm_id}/invite/{uuid}",
                f"https://pc.realms.minecraft.net/invites/{realm_id}/{uuid}",
                f"https://pc.realms.minecraft.net/worlds/{realm_id}/players/{uuid}"
            ]
            
            async with aiohttp.ClientSession() as session:
                # Try each potential endpoint
                for endpoint in potential_endpoints:
                    logger.info(f"Trying API endpoint: {endpoint}")
                    
                    try:
                        async with session.put(endpoint, headers=headers, json=payload) as response:
                            response_text = await response.text()
                            logger.info(f"API Response Status: {response.status}")
                            logger.info(f"API Response: {response_text}")
                            
                            if response.status in [200, 201, 204]:
                                # Update database with successful invitation
                                if discord_user_id:
                                    conn = self.get_db_connection()
                                    cursor = conn.cursor()
                                    cursor.execute('''
                                        INSERT OR REPLACE INTO realm_members 
                                        (guild_id, discord_user_id, minecraft_username, minecraft_uuid, 
                                         status, invited_at, invited_by)
                                        VALUES (?, ?, ?, ?, 'active', CURRENT_TIMESTAMP, 0)
                                    ''', (guild_id, discord_user_id, minecraft_username, uuid))
                                    conn.commit()
                                    conn.close()
                                
                                self.log_activity(guild_id, discord_user_id or 0, 'auto_invited', 
                                                minecraft_username, f"API invitation successful via {endpoint}")
                                
                                return True, f"Successfully invited {minecraft_username} to the realm via API"
                            elif response.status == 404:
                                logger.info(f"Endpoint {endpoint} returned 404, trying next...")
                                continue
                            else:
                                logger.warning(f"Endpoint {endpoint} failed with status {response.status}")
                                continue
                    except Exception as e:
                        logger.warning(f"Failed to connect to {endpoint}: {e}")
                        continue
                
                # If all endpoints failed, provide manual invitation instructions
                self.log_activity(guild_id, discord_user_id or 0, 'auto_invite_failed', 
                                minecraft_username, "All API endpoints failed - manual invitation required")
                
                # Check invitation method and provide appropriate response
                invitation_method = config.get('invitation_method', 'manual_instructions')
                
                if invitation_method == 'invite_link':
                    realm_link = config.get('realm_link')
                    if realm_link:
                        return True, f"🎮 **REALM ACCESS APPROVED!**\n\n" \
                                   f"Click this link to join the **{config.get('realm_name', 'CASA CARTEL')}** realm instantly:\n\n" \
                                   f"**{realm_link}**\n\n" \
                                   f"The link will open Minecraft and add you to the realm automatically. " \
                                   f"Make sure you're logged into the correct Minecraft account: **{minecraft_username}**"
                    else:
                        return False, f"Realm invite link not configured properly"
                
                elif invitation_method == 'manual_instructions':
                    realm_name = config.get('realm_name', 'CASA CARTEL')
                    return True, f"🎮 **MINECRAFT REALM ACCESS APPROVED**\n\n" \
                                f"To join the **{realm_name}** realm:\n\n" \
                                f"1. Open **Minecraft Java Edition**\n" \
                                f"2. Click **Minecraft Realms**\n" \
                                f"3. Click **Join Realm**\n" \
                                f"4. Enter realm code: **{realm_code}**\n" \
                                f"5. Click **Join**\n\n" \
                                f"Your Minecraft username: **{minecraft_username}**\n\n" \
                                f"If you need help, contact server administrators."
                
                else:
                    # Fallback to manual invitation instructions
                    return False, f"🎮 **MANUAL INVITATION REQUIRED**\n\n" \
                                 f"Automated invitations are not available. Please manually invite **{minecraft_username}** to your realm:\n\n" \
                                 f"1. Open **Minecraft Java Edition**\n" \
                                 f"2. Go to **Minecraft Realms**\n" \
                                 f"3. Find your realm **'{config.get('realm_name', 'CASA CARTEL')}'**\n" \
                                 f"4. Click **Configure** (gear icon)\n" \
                                 f"5. Click **Players** tab\n" \
                                 f"6. Click **Invite player**\n" \
                                 f"7. Enter username: **{minecraft_username}**\n" \
                                 f"8. Click **Invite**\n\n" \
                                 f"The player will see the invitation in their Minecraft client under **Minecraft Realms** → **Pending Invitations**"
                        
        except Exception as e:
            logger.error(f"Error in auto invite: {e}")
            self.log_activity(guild_id, discord_user_id or 0, 'auto_invite_error', 
                            minecraft_username, f"Exception: {str(e)}")
            return False, f"Error during API invitation: {str(e)}"
    
    async def auto_remove_player(self, guild_id: int, minecraft_username: str,
                                discord_user_id: int = None) -> Tuple[bool, str]:
        """Automatically remove a player from the realm using API"""
        try:
            import aiohttp
            import json
            
            config = self.get_realm_config(guild_id)
            if not config or not config.get('api_token') or not config.get('auto_invite'):
                return False, "API integration not configured for this realm"
            
            api_token = config['api_token']
            realm_id = config.get('realm_id') or config.get('realm_code')
            
            if not realm_id:
                return False, "Realm ID not configured. Use /minecraft-realm configure to set your realm ID."
            
            # Get Minecraft UUID
            uuid = await self.get_minecraft_uuid(minecraft_username)
            if not uuid:
                return False, f"Could not find Minecraft account for {minecraft_username}"
            
            # Minecraft Realms API endpoint for removal
            api_url = f"https://pc.realms.minecraft.net/worlds/{realm_id}/invite/{uuid}"
            
            headers = {
                'Authorization': f'Bearer {api_token}',
                'User-Agent': 'MCPE/Android'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.delete(api_url, headers=headers) as response:
                    if response.status == 200:
                        # Update database
                        if discord_user_id:
                            conn = self.get_db_connection()
                            cursor = conn.cursor()
                            cursor.execute('''
                                UPDATE realm_members 
                                SET status = 'removed', removed_at = CURRENT_TIMESTAMP,
                                    removal_reason = 'API removal'
                                WHERE guild_id = ? AND discord_user_id = ?
                            ''', (guild_id, discord_user_id))
                            conn.commit()
                            conn.close()
                        
                        self.log_activity(guild_id, discord_user_id or 0, 'auto_removed', 
                                        minecraft_username, "API removal successful")
                        
                        return True, f"Successfully removed {minecraft_username} from the realm"
                    else:
                        error_text = await response.text()
                        self.log_activity(guild_id, discord_user_id or 0, 'auto_remove_failed', 
                                        minecraft_username, f"API error: {response.status}")
                        return False, f"API removal failed: {response.status} - {error_text}"
                        
        except Exception as e:
            logger.error(f"Error in auto remove: {e}")
            self.log_activity(guild_id, discord_user_id or 0, 'auto_remove_error', 
                            minecraft_username, f"Exception: {str(e)}")
            return False, f"Error during API removal: {str(e)}"
    
    def set_api_credentials(self, guild_id: int, api_token: str, auto_invite: bool = True) -> bool:
        """Set API credentials for automated realm management"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE realm_configs 
                SET api_token = ?, auto_invite = ?, updated_at = CURRENT_TIMESTAMP
                WHERE guild_id = ?
            ''', (api_token, auto_invite, guild_id))
            
            conn.commit()
            conn.close()
            
            return cursor.rowcount > 0
            
        except Exception as e:
            logger.error(f"Error setting API credentials: {e}")
            return False

    def configure_manual_instructions(self, guild_id: int, realm_name: str) -> bool:
        """Configure manual instructions method for realm setup"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO realm_configs 
                (guild_id, realm_name, setup_method, invitation_method, created_at, updated_at)
                VALUES (?, ?, 'manual_instructions', 'manual_instructions', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ''', (guild_id, realm_name))
            
            conn.commit()
            conn.close()
            
            return cursor.rowcount > 0
            
        except Exception as e:
            logger.error(f"Error configuring manual instructions: {e}")
            return False

    def get_guild_config(self, guild_id: int) -> dict:
        """Get realm configuration for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM realm_configs WHERE guild_id = ?
            ''', (guild_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                # Convert row to dictionary
                columns = [description[0] for description in cursor.description]
                return dict(zip(columns, row))
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting guild config: {e}")
            return None

    def reset_realm_system(self, guild_id: int) -> bool:
        """Reset the entire realm system for a guild - removes all users, invitations, and configuration"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Get count of existing data for logging
            cursor.execute('SELECT COUNT(*) FROM realm_members WHERE guild_id = ?', (guild_id,))
            member_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM realm_invitations WHERE guild_id = ?', (guild_id,))
            invitation_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM realm_activity WHERE guild_id = ?', (guild_id,))
            activity_count = cursor.fetchone()[0]
            
            # Clear all realm data for this guild
            cursor.execute('DELETE FROM realm_members WHERE guild_id = ?', (guild_id,))
            cursor.execute('DELETE FROM realm_invitations WHERE guild_id = ?', (guild_id,))
            cursor.execute('DELETE FROM realm_activity WHERE guild_id = ?', (guild_id,))
            cursor.execute('DELETE FROM realm_configs WHERE guild_id = ?', (guild_id,))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Reset realm system for guild {guild_id}: "
                       f"Removed {member_count} members, {invitation_count} invitations, "
                       f"{activity_count} activity records, and configuration")
            
            return True
            
        except Exception as e:
            logger.error(f"Error resetting realm system: {e}")
            return False

    def get_realm_stats(self, guild_id: int) -> dict:
        """Get comprehensive statistics for the realm system"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            stats = {}
            
            # Member counts by status
            cursor.execute('''
                SELECT status, COUNT(*) FROM realm_members 
                WHERE guild_id = ? 
                GROUP BY status
            ''', (guild_id,))
            
            member_stats = dict(cursor.fetchall())
            stats['members'] = member_stats
            stats['total_members'] = sum(member_stats.values())
            
            # Invitation counts
            cursor.execute('''
                SELECT status, COUNT(*) FROM realm_invitations 
                WHERE guild_id = ? 
                GROUP BY status
            ''', (guild_id,))
            
            invitation_stats = dict(cursor.fetchall())
            stats['invitations'] = invitation_stats
            stats['total_invitations'] = sum(invitation_stats.values())
            
            # Configuration status
            cursor.execute('SELECT * FROM realm_configs WHERE guild_id = ?', (guild_id,))
            config = cursor.fetchone()
            stats['configured'] = config is not None
            
            if config:
                columns = [description[0] for description in cursor.description]
                config_dict = dict(zip(columns, config))
                stats['config'] = config_dict
            
            conn.close()
            return stats
            
        except Exception as e:
            logger.error(f"Error getting realm stats: {e}")
            return {"error": str(e)}