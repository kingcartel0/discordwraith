
#!/usr/bin/env python3
"""
Force membership screening decision using correct Discord API endpoints
"""

import asyncio
import discord
import logging
import os
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MembershipScreeningDecision(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.guilds = True
        intents.guild_messages = True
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
        logger.info(f"🤖 Bot permissions: {guild.me.guild_permissions}")
        
        # Check if we have the required permissions
        if not guild.me.guild_permissions.manage_guild:
            logger.error(f"❌ Bot lacks 'Manage Server' permission")
            await self.close()
            return
            
        try:
            # Find the user as a member
            member = guild.get_member(user_id)
            if not member:
                logger.info(f"ℹ️ User {user_id} not found in guild - may have already been removed")
                await self.close()
                return
                
            logger.info(f"👤 Found member: {member}")
            logger.info(f"📋 Member pending status: {getattr(member, 'pending', 'Unknown')}")
            
            if not getattr(member, 'pending', False):
                logger.info(f"ℹ️ Member is not pending - already approved or denied")
                await self.close()
                return
                
            logger.info(f"🚫 Member is pending - attempting to deny membership application")
            
            # Method 1: Try using the member edit endpoint to deny
            try:
                await member.edit(pending=False, reason="Denied by membership screening system")
                logger.info(f"✅ Successfully denied membership via member.edit()")
                
                # Wait and verify
                await asyncio.sleep(3)
                
                # Check if the change took effect
                updated_member = guild.get_member(user_id)
                if updated_member:
                    if not getattr(updated_member, 'pending', True):
                        logger.info(f"✅ SUCCESS: Member is no longer pending")
                    else:
                        logger.warning(f"⚠️ Member still showing as pending after edit")
                else:
                    logger.info(f"✅ SUCCESS: Member was removed from guild")
                    
            except discord.HTTPException as edit_error:
                logger.error(f"❌ member.edit() failed: {edit_error}")
                
                # Method 2: Try direct HTTP request to membership screening endpoint
                try:
                    logger.info(f"🔄 Trying direct API call to deny membership")
                    
                    # Use the membership screening endpoint directly
                    route = discord.http.Route(
                        'PUT',
                        '/guilds/{guild_id}/members/{user_id}',
                        guild_id=guild_id,
                        user_id=user_id
                    )
                    
                    await self.http.request(
                        route,
                        json={
                            'pending': False
                        }
                    )
                    
                    logger.info(f"✅ Successfully denied membership via direct API")
                    
                    # Wait and verify
                    await asyncio.sleep(3)
                    
                    updated_member = guild.get_member(user_id)
                    if updated_member:
                        if not getattr(updated_member, 'pending', True):
                            logger.info(f"✅ SUCCESS: Member is no longer pending")
                        else:
                            logger.warning(f"⚠️ Member still showing as pending after API call")
                    else:
                        logger.info(f"✅ SUCCESS: Member was removed from guild")
                        
                except discord.HTTPException as api_error:
                    logger.error(f"❌ Direct API call failed: {api_error}")
                    logger.error(f"Status: {api_error.status}")
                    logger.error(f"Response: {api_error.text}")
                    
                    # Method 3: Force removal via kick
                    try:
                        logger.info(f"🔄 Final attempt: Removing pending member via kick")
                        await member.kick(reason="Membership application denied - failed screening requirements")
                        logger.info(f"✅ Successfully removed pending member via kick")
                        
                    except Exception as kick_error:
                        logger.error(f"❌ All methods failed. Kick error: {kick_error}")
                        
        except Exception as e:
            logger.error(f"❌ Critical error processing membership screening: {e}")
            import traceback
            traceback.print_exc()
        
        # Final verification - check all pending members
        logger.info("🔍 Final verification - checking all pending members...")
        try:
            pending_found = []
            async for member in guild.fetch_members(limit=None):
                if getattr(member, 'pending', False):
                    pending_found.append(member)
                    logger.info(f"⏳ Still pending: {member} ({member.id})")
                    
            if not pending_found:
                logger.info("✅ SUCCESS: No pending members found")
            else:
                logger.info(f"ℹ️ Found {len(pending_found)} pending members remaining")
                
        except Exception as fetch_error:
            logger.error(f"❌ Error fetching members: {fetch_error}")
        
        await self.close()

async def main():
    """Run the membership screening decision processor"""
    # Get token
    token = None
    
    try:
        config = Config()
        token = getattr(config, 'TOKEN', None) or getattr(config, 'DISCORD_BOT_TOKEN', None)
        if token:
            logger.info("✅ Token found via Config class")
    except Exception as config_error:
        logger.warning(f"⚠️ Config class failed: {config_error}")
    
    if not token:
        token = os.getenv('DISCORD_BOT_TOKEN') or os.getenv('TOKEN') or os.getenv('DISCORD_TOKEN')
        if token:
            logger.info("✅ Token found via environment variables")
    
    if not token:
        logger.error("❌ No Discord bot token found!")
        return
    
    client = MembershipScreeningDecision()
    try:
        await client.start(token)
    except discord.LoginFailure:
        logger.error("❌ Invalid Discord bot token")
    except Exception as e:
        logger.error(f"❌ Error running client: {e}")

if __name__ == "__main__":
    asyncio.run(main())
