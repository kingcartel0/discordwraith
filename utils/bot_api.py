import json
import os
import logging
from typing import Optional, Dict, Any
import asyncio
import discord
from discord.ext import commands

logger = logging.getLogger(__name__)

class BotConfigAPI:
    """API to communicate with the running Discord bot to get real configuration data"""
    
    def __init__(self, bot_instance=None):
        self.bot = bot_instance
        
    async def get_guild_config_from_bot(self, guild_id: int) -> Dict[str, Any]:
        """Get real guild configuration from the running bot instance"""
        if not self.bot:
            return {"error": "Bot instance not available"}
            
        try:
            guild = self.bot.get_guild(guild_id)
            if not guild:
                return {"error": "Guild not found"}
                
            # Get actual bot configuration from guild
            config = {
                "guild_id": guild_id,
                "guild_name": guild.name,
                "guild_member_count": guild.member_count,
                "bot_permissions": [],
                "channels": [],
                "roles": [],
                "bot_presence": True
            }
            
            # Get bot member in guild
            bot_member = guild.get_member(self.bot.user.id)
            if bot_member:
                config["bot_permissions"] = [perm[0] for perm in bot_member.guild_permissions if perm[1]]
                config["bot_roles"] = [role.name for role in bot_member.roles if role.name != "@everyone"]
                config["bot_highest_role"] = bot_member.top_role.name if bot_member.top_role.name != "@everyone" else None
            
            # Get channels the bot can see
            config["channels"] = [
                {
                    "id": str(channel.id),
                    "name": channel.name,
                    "type": str(channel.type),
                    "bot_can_send": channel.permissions_for(bot_member).send_messages if bot_member else False
                }
                for channel in guild.text_channels
            ]
            
            # Get roles in guild
            config["roles"] = [
                {
                    "id": str(role.id),
                    "name": role.name,
                    "position": role.position,
                    "color": str(role.color),
                    "bot_can_assign": role < bot_member.top_role if bot_member else False
                }
                for role in guild.roles
                if role.name != "@everyone"
            ]
            
            return config
            
        except Exception as e:
            logger.error(f"Error getting guild config from bot: {e}")
            return {"error": str(e)}
    
    async def get_guild_database_config(self, guild_id: int) -> Dict[str, Any]:
        """Get stored configuration from database via bot's guild config system"""
        try:
            from utils.guild_config import GuildConfigDatabase
            
            guild_config_db = GuildConfigDatabase()
            config = guild_config_db.get_guild_config(guild_id)
            
            if config:
                # Convert any None values to appropriate defaults
                return {
                    "guild_id": config.get("guild_id"),
                    "organization": config.get("organization") or "",
                    "verified_role_name": config.get("verified_role_name") or "",
                    "log_channel_id": config.get("log_channel_id"),
                    "updates_channel_id": config.get("updates_channel_id"),
                    "lifecycle_channel_id": config.get("lifecycle_channel_id"),
                    "created_at": str(config.get("created_at")) if config.get("created_at") else None,
                    "updated_at": str(config.get("updated_at")) if config.get("updated_at") else None
                }
            
            return {"guild_id": guild_id}
            
        except Exception as e:
            logger.error(f"Error getting database config: {e}")
            return {"error": str(e)}
    
    async def get_complete_guild_config(self, guild_id: int) -> Dict[str, Any]:
        """Get complete guild configuration combining bot data and database settings"""
        try:
            # Get live bot data
            bot_config = await self.get_guild_config_from_bot(guild_id)
            
            # Get stored database configuration
            db_config = await self.get_guild_database_config(guild_id)
            
            # Merge configurations
            complete_config = {
                **bot_config,
                "stored_config": db_config,
                "has_database_config": bool(db_config.get("organization") or db_config.get("verified_role_name"))
            }
            
            return complete_config
            
        except Exception as e:
            logger.error(f"Error getting complete guild config: {e}")
            return {"error": str(e)}

# Global bot API instance
bot_api = None

def initialize_bot_api(bot_instance):
    """Initialize the bot API with the running bot instance"""
    global bot_api
    bot_api = BotConfigAPI(bot_instance)
    logger.info("Bot API initialized with Discord bot instance")

def get_bot_api():
    """Get the global bot API instance"""
    return bot_api