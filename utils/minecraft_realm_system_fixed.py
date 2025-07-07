import sqlite3
import logging
import aiohttp
import asyncio
from typing import Dict, List, Tuple, Optional

logger = logging.getLogger(__name__)

class MinecraftRealmSystemFixed:
    """Fixed Minecraft Realm System with API-based invitations"""
    
    def __init__(self):
        self.db_path = "minecraft_realm.db"
    
    def get_db_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_realm_config(self, guild_id: int) -> Optional[Dict]:
        """Get realm configuration for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM realm_configs WHERE guild_id = ?
            ''', (guild_id,))
            
            config = cursor.fetchone()
            conn.close()
            
            if config:
                return dict(config)
            return None
            
        except Exception as e:
            logger.error(f"Error getting realm config: {e}")
            return None
    
    async def get_minecraft_uuid(self, username: str) -> Optional[Dict]:
        """Get Minecraft UUID from username using Mojang API"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f'https://api.mojang.com/users/profiles/minecraft/{username}') as response:
                    if response.status == 200:
                        return await response.json()
                    return None
        except Exception as e:
            logger.error(f"Error getting Minecraft UUID: {e}")
            return None
    
    async def auto_invite_player(self, guild_id: int, minecraft_username: str, 
                                discord_user_id: int = None) -> Tuple[bool, str]:
        """Automatically invite a player to the realm using Microsoft API"""
        try:
            config = self.get_realm_config(guild_id)
            logger.info(f"Auto-invite attempt - Guild: {guild_id}, User: {minecraft_username}")
            logger.info(f"Config found: {bool(config)}")
            
            if not config:
                return False, "No realm configuration found. Use /minecraft-realm configure to set up the realm first."
                
            if not config.get('auto_invite'):
                return False, "Auto-invite is disabled. Use /minecraft-realm configure to enable automatic invitations."
            
            realm_id = config.get('realm_id') or config.get('realm_code')
            api_token = config.get('api_token')
            
            if not realm_id:
                return False, "Realm ID not configured. Use /minecraft-realm configure to set your realm ID."
                
            if not api_token:
                return False, "API token not configured. Use /generate-microsoft-token to get a fresh token, then configure it with /minecraft-realm configure."
            
            # Get Minecraft UUID from username
            uuid_response = await self.get_minecraft_uuid(minecraft_username)
            if not uuid_response:
                return False, f"Could not find Minecraft UUID for username: {minecraft_username}"
            
            minecraft_uuid = uuid_response.get('id')
            if not minecraft_uuid:
                return False, f"Invalid Minecraft username: {minecraft_username}"
            
            # Make API call to invite player using Microsoft token
            headers = {
                'Authorization': f'Bearer {api_token}',
                'Content-Type': 'application/json',
                'User-Agent': 'Minecraft/1.20'
            }
            
            invite_url = f'https://pc.realms.minecraft.net/worlds/{realm_id}/invite/{minecraft_uuid}'
            
            logger.info(f"Sending invitation API request for {minecraft_username} ({minecraft_uuid}) to realm {realm_id}")
            
            async with aiohttp.ClientSession() as session:
                async with session.post(invite_url, headers=headers) as response:
                    if response.status == 200:
                        logger.info(f"Successfully invited {minecraft_username} ({minecraft_uuid}) to realm {realm_id}")
                        
                        # Update database with successful invitation
                        if discord_user_id:
                            conn = self.get_db_connection()
                            cursor = conn.cursor()
                            cursor.execute('''
                                INSERT OR REPLACE INTO realm_members 
                                (guild_id, discord_user_id, minecraft_username, minecraft_uuid, 
                                 status, invited_at, invited_by)
                                VALUES (?, ?, ?, ?, 'active', CURRENT_TIMESTAMP, 0)
                            ''', (guild_id, discord_user_id, minecraft_username, minecraft_uuid))
                            conn.commit()
                            conn.close()
                        
                        return True, f"Successfully invited {minecraft_username} to the realm!"
                    
                    elif response.status == 401:
                        return False, "Authentication token expired. Please run /generate-microsoft-token to refresh authentication."
                    
                    elif response.status == 403:
                        return False, "Access denied. Make sure you have permission to invite players to this realm."
                    
                    elif response.status == 404:
                        return False, f"Realm not found or player {minecraft_username} not found."
                    
                    else:
                        error_text = await response.text()
                        logger.error(f"API invitation failed with status {response.status}: {error_text}")
                        return False, f"Invitation failed: HTTP {response.status}"
                        
        except Exception as e:
            logger.error(f"Error in auto_invite_player: {e}")
            return False, f"Error inviting player: {str(e)}"