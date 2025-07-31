
#!/usr/bin/env python3
"""
Check for pending membership applications in the target guild
"""

import asyncio
import discord
import logging
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MembershipChecker:
    def __init__(self):
        self.bot = discord.Client(intents=discord.Intents.all())
        self.config = Config()
        
    async def check_pending_members(self):
        """Check for pending membership applications"""
        try:
            target_guild_id = 872042429472178208  # Your guild ID
            
            await self.bot.wait_until_ready()
            logger.info(f"✅ Bot connected as {self.bot.user}")
            
            guild = self.bot.get_guild(target_guild_id)
            if not guild:
                logger.error(f"❌ Could not find guild {target_guild_id}")
                return
                
            logger.info(f"🔍 Checking guild: {guild.name}")
            logger.info(f"📊 Total members: {guild.member_count}")
            
            # Check for pending members
            pending_members = []
            approved_members = []
            
            async for member in guild.fetch_members(limit=None):
                if hasattr(member, 'pending'):
                    if member.pending:
                        pending_members.append(member)
                        logger.info(f"🟡 PENDING: {member} ({member.id}) - Account created: {member.created_at}")
                    else:
                        approved_members.append(member)
                        
            logger.info(f"📊 Summary:")
            logger.info(f"   ✅ Approved members: {len(approved_members)}")
            logger.info(f"   🟡 Pending members: {len(pending_members)}")
            
            if pending_members:
                logger.info(f"🔍 Pending Members Details:")
                for member in pending_members:
                    logger.info(f"   - {member} ({member.id})")
                    logger.info(f"     Created: {member.created_at}")
                    logger.info(f"     Joined: {member.joined_at}")
                    logger.info(f"     Bot: {member.bot}")
            else:
                logger.info("✅ No pending membership applications found")
                
            # Also check recent member updates in audit log if possible
            if guild.me.guild_permissions.view_audit_log:
                logger.info("🔍 Checking recent audit log entries...")
                async for entry in guild.audit_logs(limit=50, action=discord.AuditLogAction.member_update):
                    if entry.target and hasattr(entry.target, 'pending'):
                        logger.info(f"📝 Recent member update: {entry.target} at {entry.created_at}")
                        
        except Exception as e:
            logger.error(f"❌ Error checking pending members: {e}")
            import traceback
            traceback.print_exc()
        finally:
            await self.bot.close()
    
    async def start(self):
        """Start the bot and check"""
        try:
            @self.bot.event
            async def on_ready():
                await self.check_pending_members()
                
            await self.bot.start(self.config.TOKEN)
        except Exception as e:
            logger.error(f"❌ Error starting bot: {e}")

async def main():
    checker = MembershipChecker()
    await checker.start()

if __name__ == "__main__":
    asyncio.run(main())
