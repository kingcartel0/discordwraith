#!/usr/bin/env python3
"""
Bot API handlers for server configuration operations
Handles database operations called from Node.js server endpoints
"""

import sys
import json
import logging
from typing import Dict, Any
from utils.guild_config import GuildConfigDatabase
import discord
from discord.ext import commands
import asyncio
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BotAPIHandler:
    """Handles API operations for bot configuration"""
    
    def __init__(self):
        self.guild_config_db = GuildConfigDatabase()
        self.bot_token = os.environ.get('DISCORD_TOKEN')
        
    async def create_verified_role(self, guild_id: int, config: Dict) -> Dict[str, Any]:
        """Create a verified role in a Discord guild"""
        try:
            intents = discord.Intents.default()
            intents.guilds = True
            bot = commands.Bot(command_prefix='!', intents=intents)
            
            @bot.event
            async def on_ready():
                try:
                    guild = bot.get_guild(guild_id)
                    if not guild:
                        return {"success": False, "error": "Guild not found"}
                    
                    # Create the verified role
                    role_name = config.get('name', 'Verified')
                    role = await guild.create_role(
                        name=role_name,
                        reason="Created by Star Citizen Bot for verification system",
                        mentionable=False,
                        hoist=False
                    )
                    
                    logger.info(f"Created role '{role_name}' in guild {guild_id}")
                    result = {"success": True, "role_name": role.name, "role_id": role.id}
                    
                    # Save result and close bot
                    with open('/tmp/role_result.json', 'w') as f:
                        json.dump(result, f)
                    
                    await bot.close()
                    
                except Exception as e:
                    logger.error(f"Error creating role: {e}")
                    result = {"success": False, "error": str(e)}
                    with open('/tmp/role_result.json', 'w') as f:
                        json.dump(result, f)
                    await bot.close()
            
            # Run bot temporarily to create role
            if self.bot_token:
                await bot.start(self.bot_token)
            
            # Read result
            try:
                with open('/tmp/role_result.json', 'r') as f:
                    return json.load(f)
            except:
                return {"success": False, "error": "Failed to create role"}
                
        except Exception as e:
            logger.error(f"Error in create_verified_role: {e}")
            return {"success": False, "error": str(e)}
    
    def save_verification_config(self, guild_id: int, config: Dict) -> Dict[str, Any]:
        """Save verification configuration to database"""
        try:
            success = self.guild_config_db.save_verification_config(guild_id, config)
            if success:
                return {"success": True, "message": "Verification config saved"}
            else:
                return {"success": False, "error": "Failed to save verification config"}
        except Exception as e:
            logger.error(f"Error saving verification config: {e}")
            return {"success": False, "error": str(e)}
    
    def save_monitoring_config(self, guild_id: int, config: Dict) -> Dict[str, Any]:
        """Save monitoring configuration to database"""
        try:
            success = self.guild_config_db.save_monitoring_config(guild_id, config)
            if success:
                return {"success": True, "message": "Monitoring config saved"}
            else:
                return {"success": False, "error": "Failed to save monitoring config"}
        except Exception as e:
            logger.error(f"Error saving monitoring config: {e}")
            return {"success": False, "error": str(e)}
    
    def save_logging_config(self, guild_id: int, config: Dict) -> Dict[str, Any]:
        """Save logging configuration to database"""
        try:
            success = self.guild_config_db.save_logging_config(guild_id, config)
            if success:
                return {"success": True, "message": "Logging config saved"}
            else:
                return {"success": False, "error": "Failed to save logging config"}
        except Exception as e:
            logger.error(f"Error saving logging config: {e}")
            return {"success": False, "error": str(e)}
    
    def save_complete_config(self, guild_id: int, config: Dict) -> Dict[str, Any]:
        """Save complete guild configuration to database"""
        try:
            success = self.guild_config_db.save_guild_config(guild_id, config)
            if success:
                return {"success": True, "message": "Complete configuration saved successfully"}
            else:
                return {"success": False, "error": "Failed to save complete configuration"}
        except Exception as e:
            logger.error(f"Error saving complete config: {e}")
            return {"success": False, "error": str(e)}
    
    def reset_config(self, guild_id: int) -> Dict[str, Any]:
        """Reset all configuration for a guild"""
        try:
            success = self.guild_config_db.reset_guild_config(guild_id)
            if success:
                return {"success": True, "message": "Guild configuration reset"}
            else:
                return {"success": False, "error": "Failed to reset guild configuration"}
        except Exception as e:
            logger.error(f"Error resetting guild config: {e}")
            return {"success": False, "error": str(e)}

async def main():
    """Main function to handle API calls from Node.js"""
    if len(sys.argv) < 3:
        print(json.dumps({"success": False, "error": "Invalid arguments"}))
        return
    
    operation = sys.argv[1]
    guild_id = int(sys.argv[2])
    config = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
    
    handler = BotAPIHandler()
    
    try:
        if operation == "save_verification":
            result = handler.save_verification_config(guild_id, config)
        elif operation == "save_monitoring":
            result = handler.save_monitoring_config(guild_id, config)
        elif operation == "save_logging":
            result = handler.save_logging_config(guild_id, config)
        elif operation == "save_complete_config":
            result = handler.save_complete_config(guild_id, config)
        elif operation == "create_verified_role":
            result = await handler.create_verified_role(guild_id, config)
        elif operation == "reset_config":
            result = handler.reset_config(guild_id)
        else:
            result = {"success": False, "error": f"Unknown operation: {operation}"}
        
        print(json.dumps(result))
        
    except Exception as e:
        logger.error(f"Error in main: {e}")
        print(json.dumps({"success": False, "error": str(e)}))

if __name__ == "__main__":
    asyncio.run(main())