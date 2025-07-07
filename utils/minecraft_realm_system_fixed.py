#!/usr/bin/env python3
"""
Fixed Minecraft Realm System with Prismarine-Realms Automation
"""

import logging
import sqlite3
import aiohttp
from typing import Dict, List, Optional, Tuple
from datetime import datetime

logger = logging.getLogger(__name__)

class MinecraftRealmSystem:
    def __init__(self):
        self.db_path = 'minecraft_realm.db'
        self.initialize_database()
    
    def get_db_connection(self):
        """Get database connection with proper settings"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def initialize_database(self):
        """Initialize the realm management database"""
        conn = self.get_db_connection()
        cursor = conn.cursor()
        
        # Create realm_configs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS realm_configs (
                guild_id INTEGER PRIMARY KEY,
                realm_name TEXT,
                realm_code TEXT,
                realm_id INTEGER,
                max_players INTEGER DEFAULT 10,
                whitelist_enabled INTEGER DEFAULT 1,
                auto_approve INTEGER DEFAULT 0,
                verification_required INTEGER DEFAULT 1,
                auto_invite INTEGER DEFAULT 0,
                invitation_method TEXT DEFAULT 'manual_instructions',
                setup_method TEXT DEFAULT 'manual_instructions',
                api_token TEXT,
                realm_link TEXT,
                updated_at TEXT
            )
        ''')
        
        # Create realm_members table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS realm_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                discord_user_id INTEGER,
                minecraft_username TEXT,
                minecraft_uuid TEXT,
                status TEXT DEFAULT 'pending',
                invited_at TEXT,
                invited_by TEXT,
                approved_at TEXT,
                approved_by INTEGER,
                removed_at TEXT,
                UNIQUE(guild_id, discord_user_id)
            )
        ''')
        
        # Create realm_invitations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS realm_invitations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                discord_user_id INTEGER,
                minecraft_username TEXT,
                request_type TEXT,
                status TEXT DEFAULT 'pending',
                requested_at TEXT DEFAULT CURRENT_TIMESTAMP,
                processed_at TEXT,
                processed_by INTEGER
            )
        ''')
        
        # Create realm_activity table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS realm_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                discord_user_id INTEGER,
                action TEXT,
                minecraft_username TEXT,
                details TEXT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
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
    
    def get_realm_config(self, guild_id: int) -> Optional[Dict]:
        """Get realm configuration for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM realm_configs WHERE guild_id = ?', (guild_id,))
            config = cursor.fetchone()
            
            conn.close()
            
            return dict(config) if config else None
            
        except Exception as e:
            logger.error(f"Error getting realm config: {e}")
            return None
    
    async def auto_invite_player(self, guild_id: int, minecraft_username: str, 
                                discord_user_id: int = None) -> Tuple[bool, str]:
        """Automatically invite a player to the realm using prismarine-realms automation"""
        try:
            import subprocess
            import asyncio
            import json
            import tempfile
            import os
            
            config = self.get_realm_config(guild_id)
            logger.info(f"Auto-invite attempt - Guild: {guild_id}, User: {minecraft_username}")
            logger.info(f"Config found: {bool(config)}")
            
            if not config:
                return False, "No realm configuration found. Use /minecraft-realm configure to set up the realm first."
            
            invitation_method = config.get('invitation_method', 'manual_instructions')
            realm_id = config.get('realm_id')
            
            # Log the invitation attempt
            self.log_activity(guild_id, discord_user_id or 0, 'auto_invite_attempt', 
                            minecraft_username, f"Method: {invitation_method}")
            
            if invitation_method == 'api_integration':
                if not config.get('auto_invite'):
                    return False, "Auto-invite is disabled. Use /minecraft-realm configure to enable automatic invitations."
                
                if not realm_id:
                    return False, "Realm ID not configured. Use /minecraft-realm configure to set your realm ID."
                
                # Create a Node.js script to handle the invitation using prismarine-realms
                invite_script = f'''
const {{ Authflow }} = require('prismarine-auth');
const {{ RealmAPI }} = require('prismarine-realms');

async function invitePlayer() {{
    try {{
        const authflow = new Authflow('minecraft_realm_user', './minecraft_auth_cache');
        const api = RealmAPI.from(authflow, 'java');
        
        await api.invitePlayer({realm_id}, '{minecraft_username}');
        console.log(JSON.stringify({{ success: true, message: 'Player invited successfully' }}));
    }} catch (error) {{
        console.log(JSON.stringify({{ success: false, message: error.message }}));
    }}
}}

invitePlayer();
'''
                
                # Write the script to a temporary file
                with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
                    f.write(invite_script)
                    script_path = f.name
                
                try:
                    # Run the Node.js script with a timeout
                    process = await asyncio.create_subprocess_exec(
                        'node', script_path,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    
                    try:
                        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=30.0)
                    except asyncio.TimeoutError:
                        process.kill()
                        await process.wait()
                        return False, "Invitation request timed out. Please try again or contact an administrator."
                    
                    # Clean up the temporary file
                    os.unlink(script_path)
                    
                    if process.returncode == 0:
                        result = json.loads(stdout.decode().strip())
                        
                        if result.get('success'):
                            # Update database with successful invitation
                            if discord_user_id:
                                conn = self.get_db_connection()
                                cursor = conn.cursor()
                                cursor.execute('''
                                    INSERT OR REPLACE INTO realm_members 
                                    (guild_id, discord_user_id, minecraft_username, minecraft_uuid, 
                                     status, invited_at, invited_by)
                                    VALUES (?, ?, ?, ?, 'approved', datetime('now'), ?)
                                ''', (guild_id, discord_user_id, minecraft_username, '', 'api_system'))
                                conn.commit()
                                conn.close()
                            
                            self.log_activity(guild_id, discord_user_id or 0, 'auto_invite_success', 
                                            minecraft_username, "Prismarine-realms automation")
                            
                            return True, f"✅ **AUTOMATED INVITATION SUCCESSFUL!**\n\n" \
                                        f"**{minecraft_username}** has been automatically invited to the **{config.get('realm_name', 'CASA CARTEL')}** realm!\n\n" \
                                        f"🎮 The invitation should appear in Minecraft under:\n" \
                                        f"**Minecraft Realms** → **Pending Invitations**\n\n" \
                                        f"If the invitation doesn't appear within a few minutes, please contact an administrator."
                        else:
                            error_message = result.get('message', 'Unknown error')
                            self.log_activity(guild_id, discord_user_id or 0, 'auto_invite_failed', 
                                            minecraft_username, f"Error: {error_message}")
                            
                            return False, f"🎮 **INVITATION FAILED**\n\n" \
                                         f"Error: {error_message}\n\n" \
                                         f"Please manually invite **{minecraft_username}** to your realm:\n\n" \
                                         f"1. Open **Minecraft Java Edition**\n" \
                                         f"2. Go to **Minecraft Realms**\n" \
                                         f"3. Find your realm **'{config.get('realm_name', 'CASA CARTEL')}'**\n" \
                                         f"4. Click **Configure** (gear icon)\n" \
                                         f"5. Click **Players** tab\n" \
                                         f"6. Click **Invite player**\n" \
                                         f"7. Enter username: **{minecraft_username}**\n" \
                                         f"8. Click **Invite**"
                    else:
                        error_output = stderr.decode() if stderr else "Unknown error"
                        self.log_activity(guild_id, discord_user_id or 0, 'auto_invite_failed', 
                                        minecraft_username, f"Script error: {error_output}")
                        
                        return False, f"🎮 **MANUAL INVITATION REQUIRED**\n\n" \
                                     f"Automated invitations encountered an error. Please manually invite **{minecraft_username}** to your realm:\n\n" \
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
                    # Clean up the temporary file in case of exception
                    if os.path.exists(script_path):
                        os.unlink(script_path)
                    raise e
            
            elif invitation_method == 'invite_link':
                realm_code = config.get('realm_code')
                if realm_code:
                    # Generate the realm invite link
                    if realm_code.startswith('http'):
                        realm_link = realm_code
                    else:
                        realm_link = f"https://realms.minecraft.net/join/{realm_code}"
                    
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
                            f"4. Enter realm code: **{config.get('realm_code', 'Ask administrator')}**\n" \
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
            return False, f"Error during automated invitation: {str(e)}"