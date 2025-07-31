
#!/usr/bin/env python3
"""
Force remove pending membership applications and ensure proper ban
"""

import asyncio
import discord
import logging
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PendingApplicationRemover(discord.Client):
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
            # Try to get the user as a member
            member = guild.get_member(user_id)
            if member:
                logger.info(f"👤 Found member: {member} (Pending: {getattr(member, 'pending', 'Unknown')})")
                
                # If they're pending, try to kick them
                if getattr(member, 'pending', False):
                    logger.info(f"🚫 Member is pending - removing from guild")
                    await member.kick(reason="Denied by membership screening system - removing pending application")
                    logger.info(f"✅ Successfully kicked pending member {member}")
                else:
                    logger.info(f"⚠️ Member is not pending - banning to ensure removal")
                    await member.ban(reason="Failed membership screening requirements")
                    logger.info(f"✅ Successfully banned member {member}")
            else:
                logger.info(f"🔍 User not found as member - checking if they can be fetched")
                
                # Try to fetch the user directly and ban them preventively
                try:
                    user = await self.fetch_user(user_id)
                    logger.info(f"👤 Found user: {user}")
                    
                    # Ban them to prevent any future applications
                    await guild.ban(user, reason="Failed membership screening requirements - preventive ban")
                    logger.info(f"✅ Successfully banned user {user}")
                    
                except discord.NotFound:
                    logger.info(f"ℹ️ User {user_id} not found - they may have already been removed")
                except discord.Forbidden:
                    logger.error(f"❌ No permission to ban user {user_id}")
                except Exception as ban_error:
                    logger.error(f"❌ Error banning user {user_id}: {ban_error}")
            
            # Check for any other pending members
            logger.info("🔍 Checking for other pending members...")
            pending_count = 0
            for member in guild.members:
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
    """Run the application remover"""
    config = Config()
    if not config.TOKEN:
        logger.error("❌ DISCORD_BOT_TOKEN not found")
        return
    
    client = PendingApplicationRemover()
    try:
        await client.start(config.TOKEN)
    except Exception as e:
        logger.error(f"❌ Error running client: {e}")

if __name__ == "__main__":
    asyncio.run(main())
