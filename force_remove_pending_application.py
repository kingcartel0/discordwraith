
#!/usr/bin/env python3
"""
Force remove pending membership applications using Discord's specific membership screening API
"""

import asyncio
import discord
import logging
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
            # Find the user as a member
            member = guild.get_member(user_id)
            if member:
                logger.info(f"👤 Found member: {member} (Pending: {getattr(member, 'pending', 'Unknown')})")
                
                if getattr(member, 'pending', False):
                    logger.info(f"🚫 Member is pending - using Discord's membership screening API")
                    
                    # Method 1: Use Discord's specific membership screening deny endpoint
                    try:
                        # This is the correct endpoint for membership screening decisions
                        response = await self.http.request(
                            discord.http.Route(
                                'PATCH', 
                                f'/guilds/{guild_id}/members/{user_id}'
                            ),
                            json={'pending': False}  # Set pending to False (denial)
                        )
                        logger.info(f"✅ Successfully denied membership using PATCH endpoint")
                        logger.info(f"📋 API Response: {response}")
                        
                    except discord.HTTPException as http_error:
                        logger.warning(f"⚠️ PATCH method failed: {http_error}")
                        logger.info(f"Status: {http_error.status}, Text: {http_error.text}")
                        
                        # Method 2: Try the membership screening specific endpoint
                        try:
                            # Alternative endpoint specifically for membership screening
                            await self.http.request(
                                discord.http.Route(
                                    'POST', 
                                    f'/guilds/{guild_id}/members/{user_id}/membership-screening',
                                    guild_id=guild_id,
                                    user_id=user_id
                                ),
                                json={'approved': False}  # Explicitly deny
                            )
                            logger.info(f"✅ Successfully denied using membership screening endpoint")
                            
                        except discord.HTTPException as screening_error:
                            logger.warning(f"⚠️ Membership screening endpoint failed: {screening_error}")
                            
                            # Method 3: Force kick the pending member
                            try:
                                await member.kick(reason="Failed membership screening - removing pending application")
                                logger.info(f"✅ Successfully removed pending member by kicking")
                            except discord.HTTPException as kick_error:
                                logger.error(f"❌ Kick method also failed: {kick_error}")
                    
                    # Wait and verify the result
                    await asyncio.sleep(3)
                    
                    # Refresh guild members and check status
                    try:
                        # Force refresh the member cache
                        async for fresh_member in guild.fetch_members(limit=None):
                            if fresh_member.id == user_id:
                                logger.info(f"🔄 Fresh member status: {fresh_member} (Pending: {getattr(fresh_member, 'pending', 'Unknown')})")
                                if not getattr(fresh_member, 'pending', True):
                                    logger.info(f"✅ SUCCESS: Member is no longer pending!")
                                else:
                                    logger.warning(f"⚠️ Member is still pending after all attempts")
                                break
                        else:
                            logger.info(f"✅ SUCCESS: Member has been completely removed from guild")
                    
                    except Exception as verify_error:
                        logger.error(f"❌ Error verifying result: {verify_error}")
                        
                else:
                    logger.info(f"ℹ️ Member is not pending - already processed")
            else:
                logger.info(f"ℹ️ User {user_id} not found as member - already removed or never applied")
                
            # Final check - list all pending members
            logger.info("🔍 Final check for pending members...")
            pending_found = False
            async for member in guild.fetch_members(limit=None):
                if getattr(member, 'pending', False):
                    pending_found = True
                    logger.info(f"⏳ Still pending: {member} ({member.id})")
            
            if not pending_found:
                logger.info("✅ No pending members found - all applications processed")
                
        except Exception as e:
            logger.error(f"❌ Error processing applications: {e}")
            import traceback
            traceback.print_exc()
        
        await self.close()

async def main():
    """Run the membership screening processor"""
    config = Config()
    if not config.TOKEN:
        logger.error("❌ DISCORD_BOT_TOKEN not found")
        return
    
    client = MembershipScreeningProcessor()
    try:
        await client.start(config.TOKEN)
    except Exception as e:
        logger.error(f"❌ Error running client: {e}")

if __name__ == "__main__":
    asyncio.run(main())
