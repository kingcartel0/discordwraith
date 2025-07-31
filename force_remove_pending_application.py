
#!/usr/bin/env python3
"""
Force remove pending membership applications using proper Discord API
"""

import asyncio
import discord
import logging
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PendingApplicationProcessor(discord.Client):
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
            # Find the user as a member
            member = guild.get_member(user_id)
            if member:
                logger.info(f"👤 Found member: {member} (Pending: {getattr(member, 'pending', 'Unknown')})")
                
                if getattr(member, 'pending', False):
                    logger.info(f"🚫 Member is pending - using proper API to deny membership")
                    
                    # Use the proper Discord API to deny membership
                    try:
                        # Method 1: Direct HTTP API call to deny membership
                        await self.http.request(
                            discord.http.Route(
                                'PUT', 
                                f'/guilds/{guild_id}/members/{user_id}'
                            ),
                            json={'pending': False, 'roles': []}  # Deny with no roles
                        )
                        logger.info(f"✅ Successfully denied membership using proper API")
                        
                    except Exception as api_error:
                        logger.warning(f"⚠️ Direct API deny failed: {api_error}")
                        
                        # Method 2: Kick the pending member
                        try:
                            await member.kick(reason="Failed membership screening - removing pending application")
                            logger.info(f"✅ Successfully removed pending member by kicking")
                        except Exception as kick_error:
                            logger.error(f"❌ Kick method also failed: {kick_error}")
                    
                    # Verify the member was removed/denied
                    await asyncio.sleep(2)
                    updated_member = guild.get_member(user_id)
                    if updated_member:
                        if not getattr(updated_member, 'pending', False):
                            logger.info(f"✅ Success: Member is no longer pending")
                        else:
                            logger.warning(f"⚠️ Member is still pending after processing")
                    else:
                        logger.info(f"✅ Success: Member has been removed from guild entirely")
                        
                else:
                    logger.info(f"ℹ️ Member is not pending - may have already been processed")
            else:
                logger.info(f"ℹ️ User {user_id} not found as member - may have already been removed")
                
            # Check for any other pending members
            logger.info("🔍 Checking for other pending members...")
            pending_count = 0
            async for member in guild.fetch_members(limit=None):
                if getattr(member, 'pending', False):
                    pending_count += 1
                    logger.info(f"⏳ Found pending member: {member} ({member.id})")
            
            if pending_count == 0:
                logger.info("✅ No pending members found")
            else:
                logger.info(f"ℹ️ Found {pending_count} pending members total")
                
        except Exception as e:
            logger.error(f"❌ Error processing applications: {e}")
            import traceback
            traceback.print_exc()
        
        await self.close()

async def main():
    """Run the application processor"""
    config = Config()
    if not config.TOKEN:
        logger.error("❌ DISCORD_BOT_TOKEN not found")
        return
    
    client = PendingApplicationProcessor()
    try:
        await client.start(config.TOKEN)
    except Exception as e:
        logger.error(f"❌ Error running client: {e}")

if __name__ == "__main__":
    asyncio.run(main())
