
#!/usr/bin/env python3
"""
Comprehensive membership screening processor that handles all pending applications
"""

import asyncio
import discord
import logging
import os
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ComprehensiveMembershipProcessor(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.guilds = True
        intents.message_content = True
        super().__init__(intents=intents)
        
    async def on_ready(self):
        logger.info(f"✅ Connected as {self.user}")
        
        # Target guild
        guild_id = 872042429472178208  # CARTEL guild
        target_user_id = 1388449402615758899  # foxxedarc
        
        guild = self.get_guild(guild_id)
        if not guild:
            logger.error(f"❌ Could not find guild {guild_id}")
            await self.close()
            return
        
        logger.info(f"🔍 Processing guild: {guild.name}")
        logger.info(f"👥 Total members: {guild.member_count}")
        
        try:
            # Check bot permissions
            bot_member = guild.me
            permissions = bot_member.guild_permissions
            logger.info(f"🤖 Bot permissions: {permissions}")
            
            required_perms = [
                ('manage_guild', permissions.manage_guild),
                ('kick_members', permissions.kick_members),
                ('ban_members', permissions.ban_members),
                ('moderate_members', permissions.moderate_members)
            ]
            
            for perm_name, has_perm in required_perms:
                status = "✅" if has_perm else "❌"
                logger.info(f"{status} {perm_name}: {has_perm}")
            
            # Check if target user is still in guild
            target_member = guild.get_member(target_user_id)
            if target_member:
                logger.info(f"👤 Target user found: {target_member}")
                logger.info(f"📋 Pending status: {getattr(target_member, 'pending', 'Unknown')}")
                logger.info(f"📅 Joined at: {target_member.joined_at}")
            else:
                logger.info(f"ℹ️ Target user {target_user_id} not found in guild")
            
            # Get ALL members and check for pending status
            logger.info("🔍 Scanning all members for pending applications...")
            all_pending = []
            member_count = 0
            
            try:
                # Use fetch_members to get all members including pending ones
                async for member in guild.fetch_members(limit=None):
                    member_count += 1
                    if getattr(member, 'pending', False):
                        all_pending.append(member)
                        logger.info(f"⏳ Found pending member: {member} (ID: {member.id}) - Joined: {member.joined_at}")
                
                logger.info(f"📊 Scanned {member_count} total members")
                logger.info(f"📋 Found {len(all_pending)} pending applications")
                
                if not all_pending:
                    logger.info("✅ No pending membership applications found")
                    logger.info("ℹ️ This means:")
                    logger.info("   • All applications have been processed")
                    logger.info("   • The user you're looking for was already approved/denied")
                    logger.info("   • They may have left the server")
                else:
                    logger.info(f"🚫 Processing {len(all_pending)} pending applications...")
                    
                    for pending_member in all_pending:
                        try:
                            # Deny the pending application using proper API
                            await self.http.request(
                                discord.http.Route(
                                    'PATCH', 
                                    '/guilds/{guild_id}/members/{user_id}',
                                    guild_id=guild_id,
                                    user_id=pending_member.id
                                ),
                                json={'pending': False}
                            )
                            logger.info(f"✅ Successfully denied application for {pending_member}")
                            
                        except discord.HTTPException as api_error:
                            logger.error(f"❌ API deny failed for {pending_member}: {api_error}")
                            
                            # Fallback: kick the pending member
                            try:
                                await pending_member.kick(reason="Membership screening: Application denied")
                                logger.info(f"✅ Fallback kick successful for {pending_member}")
                            except Exception as kick_error:
                                logger.error(f"❌ Fallback kick failed for {pending_member}: {kick_error}")
                        
                        except Exception as e:
                            logger.error(f"❌ Error processing {pending_member}: {e}")
                        
                        # Small delay between processing
                        await asyncio.sleep(1)
                
                # Final verification
                logger.info("🔄 Final verification scan...")
                await asyncio.sleep(3)
                
                final_pending = []
                async for member in guild.fetch_members(limit=None):
                    if getattr(member, 'pending', False):
                        final_pending.append(member)
                
                if not final_pending:
                    logger.info("🎉 SUCCESS: All pending applications have been processed!")
                else:
                    logger.warning(f"⚠️ Still found {len(final_pending)} pending applications:")
                    for member in final_pending:
                        logger.warning(f"   • {member} (ID: {member.id})")
                
            except Exception as fetch_error:
                logger.error(f"❌ Error fetching guild members: {fetch_error}")
                
            # Check guild's membership screening settings
            try:
                # Try to get guild widget/features info
                features = guild.features
                logger.info(f"🏛️ Guild features: {features}")
                
                if 'MEMBER_VERIFICATION_GATE_ENABLED' in features:
                    logger.info("✅ Membership screening is enabled for this guild")
                else:
                    logger.info("ℹ️ Membership screening feature not detected")
                    
            except Exception as feature_error:
                logger.error(f"⚠️ Could not check guild features: {feature_error}")
                
        except Exception as e:
            logger.error(f"❌ Critical error during processing: {e}")
            import traceback
            traceback.print_exc()
        
        logger.info("🏁 Processing complete!")
        await self.close()

async def main():
    """Run the comprehensive membership processor"""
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
        try:
            with open('.env', 'r') as f:
                for line in f:
                    if line.startswith('DISCORD_BOT_TOKEN=') or line.startswith('TOKEN='):
                        token = line.split('=', 1)[1].strip().strip('"').strip("'")
                        logger.info("✅ Token found in .env file")
                        break
        except Exception:
            pass
    
    if not token:
        logger.error("❌ No Discord bot token found!")
        return
    
    client = ComprehensiveMembershipProcessor()
    try:
        await client.start(token)
    except discord.LoginFailure:
        logger.error("❌ Invalid Discord bot token")
    except Exception as e:
        logger.error(f"❌ Error running client: {e}")

if __name__ == "__main__":
    asyncio.run(main())
