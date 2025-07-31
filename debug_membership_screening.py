
import discord
from discord.ext import commands
import asyncio
import logging
from utils.membership_screening import get_membership_screening

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot token from environment
import os
TOKEN = os.getenv('DISCORD_BOT_TOKEN')

class MembershipScreeningDebugBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.guilds = True
        super().__init__(command_prefix='!', intents=intents)
        
    async def on_ready(self):
        logger.info(f"✅ Debug bot connected as {self.user}")
        
        # Initialize membership screening system
        self.screening_system = get_membership_screening(self)
        
        # Find the user "heavenly" in all guilds
        await self.find_and_process_heavenly()
        
        # Close the bot after processing
        await self.close()
    
    async def find_and_process_heavenly(self):
        """Find user with ID 1388449402615758899 and process their membership screening"""
        try:
            target_user = None
            target_guild = None
            target_user_id = 1388449402615758899
            
            # Search for user by ID in all guilds
            for guild in self.guilds:
                logger.info(f"🔍 Searching guild: {guild.name}")
                
                # Check members for the specific user ID
                for member in guild.members:
                    if member.id == target_user_id:
                        target_user = member
                        target_guild = guild
                        logger.info(f"✅ Found user: {member} ({member.id}) in guild: {guild.name}")
                        logger.info(f"   Display name: {member.display_name}")
                        logger.info(f"   Username: {member.name}")
                        logger.info(f"   Pending: {getattr(member, 'pending', 'Unknown')}")
                        break
                
                if target_user:
                    break
            
            if not target_user:
                logger.warning(f"❌ Could not find user with ID {target_user_id} in any guild")
                # Try to fetch user directly
                try:
                    target_user = await self.fetch_user(target_user_id)
                    logger.info(f"✅ Found user via direct fetch: {target_user} ({target_user.id})")
                    # Use the main CARTEL guild for screening
                    target_guild = self.get_guild(872042429472178208)
                    if not target_guild:
                        logger.error("❌ Could not find CARTEL guild")
                        return
                except Exception as e:
                    logger.error(f"❌ Could not fetch user directly: {e}")
                    return
            
            # Check current screening configuration
            config = await self.screening_system.get_screening_config(target_guild.id)
            if config:
                logger.info(f"📋 Screening config found for {target_guild.name}")
                logger.info(f"   Enabled: {config.get('enabled')}")
                logger.info(f"   Require mutual servers: {config.get('require_mutual_servers')}")
                logger.info(f"   Minimum servers: {config.get('minimum_mutual_servers')}")
            else:
                logger.warning(f"⚠️ No screening config found for {target_guild.name}")
                # Enable screening with default settings
                await self.screening_system.enable_screening(target_guild.id)
                logger.info("✅ Enabled default screening configuration")
            
            # Manual screening check
            logger.info(f"🔍 Running manual screening check for {target_user}...")
            should_deny, reason = await self.screening_system.should_deny_membership(target_guild.id, target_user)
            
            # Get detailed connection analysis
            member_connections = await self.screening_system.get_mutual_servers_with_guild_members(target_user, target_guild)
            friend_connections = await self.screening_system.get_mutual_friends_with_guild_members(target_user, target_guild)
            
            logger.info(f"📊 Connection Analysis for {target_user}:")
            logger.info(f"   Server connections: {member_connections.get('total_connections', 0)}")
            logger.info(f"   Unique members connected: {member_connections.get('unique_members_with_mutuals', 0)}")
            logger.info(f"   Friend connections: {friend_connections.get('total_friend_connections', 0)}")
            logger.info(f"   Decision: {'DENY' if should_deny else 'APPROVE'}")
            logger.info(f"   Reason: {reason}")
            
            # Process the membership request manually
            logger.info(f"🚀 Processing membership request for {target_user}...")
            denied = await self.screening_system.process_membership_request(target_guild, target_user)
            
            if denied:
                logger.info(f"❌ User {target_user} was DENIED membership")
            else:
                logger.info(f"✅ User {target_user} was APPROVED for membership")
            
            # Check if there's a pending membership screening entry that needs to be processed
            logger.info("🔍 Checking for any pending membership screening entries...")
            
        except Exception as e:
            logger.error(f"❌ Error processing membership screening: {e}")
            import traceback
            traceback.print_exc()

async def main():
    """Run the debug script"""
    if not TOKEN:
        logger.error("❌ DISCORD_BOT_TOKEN not found in environment variables")
        return
    
    bot = MembershipScreeningDebugBot()
    try:
        await bot.start(TOKEN)
    except Exception as e:
        logger.error(f"❌ Error running debug bot: {e}")

if __name__ == "__main__":
    asyncio.run(main())
