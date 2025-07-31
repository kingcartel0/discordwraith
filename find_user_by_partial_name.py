
#!/usr/bin/env python3
"""
Find users by partial name match across all guilds
"""

import asyncio
import discord
import logging
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class UserFinder:
    def __init__(self):
        self.bot = discord.Client(intents=discord.Intents.all())
        self.config = Config()
        
    async def find_users(self, search_term="heavenly"):
        """Find users by partial name match"""
        try:
            await self.bot.wait_until_ready()
            logger.info(f"✅ Bot connected as {self.bot.user}")
            
            found_users = []
            search_term_lower = search_term.lower()
            
            logger.info(f"🔍 Searching for users containing '{search_term}'...")
            
            for guild in self.bot.guilds:
                logger.info(f"🔍 Searching guild: {guild.name}")
                
                async for member in guild.fetch_members(limit=None):
                    # Check username, display name, and global name
                    username_match = search_term_lower in member.name.lower()
                    display_name_match = search_term_lower in member.display_name.lower()
                    global_name_match = False
                    
                    if hasattr(member, 'global_name') and member.global_name:
                        global_name_match = search_term_lower in member.global_name.lower()
                    
                    if username_match or display_name_match or global_name_match:
                        user_info = {
                            'member': member,
                            'guild': guild,
                            'username': member.name,
                            'display_name': member.display_name,
                            'global_name': getattr(member, 'global_name', None),
                            'id': member.id,
                            'pending': getattr(member, 'pending', False),
                            'created_at': member.created_at,
                            'joined_at': member.joined_at
                        }
                        found_users.append(user_info)
                        
                        logger.info(f"✅ FOUND: {member} in {guild.name}")
                        logger.info(f"   Username: {member.name}")
                        logger.info(f"   Display Name: {member.display_name}")
                        logger.info(f"   Global Name: {getattr(member, 'global_name', 'None')}")
                        logger.info(f"   ID: {member.id}")
                        logger.info(f"   Pending: {getattr(member, 'pending', 'Unknown')}")
                        logger.info(f"   Created: {member.created_at}")
                        logger.info(f"   Joined: {member.joined_at}")
                        logger.info("   ---")
            
            logger.info(f"📊 Search Results:")
            logger.info(f"   Found {len(found_users)} users matching '{search_term}'")
            
            if not found_users:
                logger.info("❌ No users found with that name")
                logger.info("💡 Try checking:")
                logger.info("   - Different spelling variations")
                logger.info("   - User might have changed their username")
                logger.info("   - User might not be in any mutual servers")
                
            return found_users
                        
        except Exception as e:
            logger.error(f"❌ Error finding users: {e}")
            import traceback
            traceback.print_exc()
        finally:
            await self.bot.close()
    
    async def start(self, search_term="heavenly"):
        """Start the bot and search"""
        try:
            @self.bot.event
            async def on_ready():
                await self.find_users(search_term)
                
            await self.bot.start(self.config.TOKEN)
        except Exception as e:
            logger.error(f"❌ Error starting bot: {e}")

async def main():
    finder = UserFinder()
    # You can change the search term here
    await finder.start("heavenly")

if __name__ == "__main__":
    asyncio.run(main())
