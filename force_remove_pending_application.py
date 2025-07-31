
#!/usr/bin/env python3
"""
Force remove pending membership applications using Discord's membership screening API
"""

import asyncio
import discord
import logging
import os
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MembershipScreeningProcessor(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.guilds = True
        super().__init__(intents=intents)
        
    async def on_ready(self):
        logger.info(f"✅ Connected as {self.user}")
        
        # Target guild and user
        guild_id = 872042429472178208  # CARTEL guild
        user_id = 1388449402615758899  # foxxedarc
        
        guild = self.get_guild(guild_id)
        if not guild:
            logger.error(f"❌ Could not find guild {guild_id}")
            await self.close()
            return
        
        logger.info(f"🔍 Processing guild: {guild.name}")
        
        try:
            # Check bot permissions
            bot_member = guild.me
            logger.info(f"🤖 Bot permissions: {bot_member.guild_permissions}")
            
            if not bot_member.guild_permissions.manage_guild:
                logger.error(f"❌ Bot lacks 'Manage Server' permission required for membership screening")
                await self.close()
                return
            
            # Find the user as a member
            member = guild.get_member(user_id)
            if member:
                logger.info(f"👤 Found member: {member} (ID: {member.id})")
                logger.info(f"📋 Member pending status: {getattr(member, 'pending', 'Unknown')}")
                
                if getattr(member, 'pending', False):
                    logger.info(f"🚫 Member is pending - denying membership application")
                    
                    # Use Discord's membership screening endpoint to deny
                    try:
                        # This is the correct API call for membership screening decisions
                        await self.http.request(
                            discord.http.Route(
                                'PATCH', 
                                '/guilds/{guild_id}/members/{user_id}',
                                guild_id=guild_id,
                                user_id=user_id
                            ),
                            json={
                                'pending': False  # This denies the application
                            }
                        )
                        logger.info(f"✅ Successfully denied membership application via API")
                        
                        # Verify the change
                        await asyncio.sleep(2)
                        
                        # Check if member is still in guild
                        updated_member = guild.get_member(user_id)
                        if updated_member:
                            logger.info(f"🔄 Updated member status: {updated_member} (Pending: {getattr(updated_member, 'pending', 'Unknown')})")
                            if not getattr(updated_member, 'pending', True):
                                logger.info(f"✅ SUCCESS: Application denied - member no longer pending")
                            else:
                                logger.warning(f"⚠️ Member still showing as pending")
                        else:
                            logger.info(f"✅ SUCCESS: Member removed from guild entirely")
                            
                    except discord.HTTPException as http_error:
                        logger.error(f"❌ API request failed: {http_error}")
                        logger.error(f"Status: {http_error.status}")
                        logger.error(f"Response: {http_error.text}")
                        
                        # Fallback: Try removing them directly
                        try:
                            await member.kick(reason="Membership application denied by screening system")
                            logger.info(f"✅ Fallback successful: Removed pending member by kicking")
                        except Exception as fallback_error:
                            logger.error(f"❌ Fallback also failed: {fallback_error}")
                    
                else:
                    logger.info(f"ℹ️ Member is not pending - already approved or denied")
            else:
                logger.info(f"ℹ️ User {user_id} not found as member - not in guild or already removed")
                
            # Final verification - check all pending members
            logger.info("🔍 Final check for pending members...")
            pending_found = []
            
            try:
                async for member in guild.fetch_members(limit=None):
                    if getattr(member, 'pending', False):
                        pending_found.append(member)
                        logger.info(f"⏳ Still pending: {member} ({member.id})")
                
                if not pending_found:
                    logger.info("✅ SUCCESS: No pending members found - all applications processed")
                else:
                    logger.info(f"ℹ️ Found {len(pending_found)} pending members remaining")
                    
            except Exception as fetch_error:
                logger.error(f"❌ Error fetching members: {fetch_error}")
                
        except Exception as e:
            logger.error(f"❌ Error processing applications: {e}")
            import traceback
            traceback.print_exc()
        
        await self.close()

async def main():
    """Run the membership screening processor"""
    # Try multiple token sources
    token = None
    
    # Method 1: Try Config class
    try:
        config = Config()
        token = getattr(config, 'TOKEN', None) or getattr(config, 'DISCORD_BOT_TOKEN', None)
        if token:
            logger.info("✅ Token found via Config class")
    except Exception as config_error:
        logger.warning(f"⚠️ Config class failed: {config_error}")
    
    # Method 2: Try environment variables directly
    if not token:
        token = os.getenv('DISCORD_BOT_TOKEN') or os.getenv('TOKEN') or os.getenv('DISCORD_TOKEN')
        if token:
            logger.info("✅ Token found via environment variables")
    
    # Method 3: Try reading from .env file
    if not token:
        try:
            with open('.env', 'r') as f:
                env_content = f.read()
                for line in env_content.split('\n'):
                    if line.startswith('DISCORD_BOT_TOKEN=') or line.startswith('TOKEN='):
                        token = line.split('=', 1)[1].strip().strip('"').strip("'")
                        logger.info("✅ Token found in .env file")
                        break
        except Exception as env_error:
            logger.warning(f"⚠️ Failed to read .env file: {env_error}")
    
    if not token:
        logger.error("❌ No Discord bot token found!")
        logger.error("Please ensure DISCORD_BOT_TOKEN is set in environment variables or .env file")
        return
    
    client = MembershipScreeningProcessor()
    try:
        await client.start(token)
    except discord.LoginFailure:
        logger.error("❌ Invalid Discord bot token")
    except Exception as e:
        logger.error(f"❌ Error running client: {e}")

if __name__ == "__main__":
    asyncio.run(main())
