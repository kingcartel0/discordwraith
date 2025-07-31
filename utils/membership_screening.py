"""
Membership Screening System
Automatically denies users without mutual servers or friends
"""

import discord
import logging
import asyncio
from typing import List, Optional, Set
from .database_connection import db_manager

logger = logging.getLogger(__name__)

class MembershipScreeningSystem:
    """System for automated membership screening and denial"""
    
    def __init__(self, bot):
        self.bot = bot
        self.init_database()
    
    def init_database(self):
        """Initialize membership screening database tables"""
        try:
            if not db_manager.use_postgresql:
                logger.warning("PostgreSQL not available for membership screening")
                return
                
            # Create membership screening config table
            create_config_table = '''
                CREATE TABLE IF NOT EXISTS membership_screening_config (
                    guild_id BIGINT PRIMARY KEY,
                    enabled BOOLEAN DEFAULT TRUE,
                    require_mutual_servers BOOLEAN DEFAULT TRUE,
                    require_mutual_friends BOOLEAN DEFAULT FALSE,
                    minimum_mutual_servers INTEGER DEFAULT 1,
                    minimum_mutual_friends INTEGER DEFAULT 1,
                    whitelist_user_ids BIGINT[] DEFAULT '{}',
                    blacklist_user_ids BIGINT[] DEFAULT '{}',
                    log_channel_id BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''
            db_manager.execute_query(create_config_table)
            
            # Create screening history table
            create_history_table = '''
                CREATE TABLE IF NOT EXISTS membership_screening_history (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    user_id BIGINT NOT NULL,
                    action VARCHAR(50) NOT NULL,
                    reason TEXT,
                    mutual_servers INTEGER DEFAULT 0,
                    mutual_friends INTEGER DEFAULT 0,
                    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            '''
            db_manager.execute_query(create_history_table)
            
            logger.info("Membership screening database initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing membership screening database: {e}")
    
    async def get_screening_config(self, guild_id: int) -> Optional[dict]:
        """Get screening configuration for guild"""
        try:
            query = '''
                SELECT * FROM membership_screening_config 
                WHERE guild_id = %s
            '''
            result = db_manager.execute_query(query, (guild_id,), fetch_one=True)
            return result
        except Exception as e:
            logger.error(f"Error getting screening config: {e}")
            return None
    
    async def enable_screening(self, guild_id: int, config: dict = None) -> bool:
        """Enable membership screening for guild"""
        try:
            default_config = {
                'enabled': True,
                'require_mutual_servers': True,
                'require_mutual_friends': False,
                'minimum_mutual_servers': 1,
                'minimum_mutual_friends': 1,
                'whitelist_user_ids': [],
                'blacklist_user_ids': [],
                'log_channel_id': None
            }
            
            if config:
                default_config.update(config)
            
            query = '''
                INSERT INTO membership_screening_config 
                (guild_id, enabled, require_mutual_servers, require_mutual_friends,
                 minimum_mutual_servers, minimum_mutual_friends, whitelist_user_ids,
                 blacklist_user_ids, log_channel_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (guild_id) DO UPDATE SET
                    enabled = EXCLUDED.enabled,
                    require_mutual_servers = EXCLUDED.require_mutual_servers,
                    require_mutual_friends = EXCLUDED.require_mutual_friends,
                    minimum_mutual_servers = EXCLUDED.minimum_mutual_servers,
                    minimum_mutual_friends = EXCLUDED.minimum_mutual_friends,
                    whitelist_user_ids = EXCLUDED.whitelist_user_ids,
                    blacklist_user_ids = EXCLUDED.blacklist_user_ids,
                    log_channel_id = EXCLUDED.log_channel_id,
                    updated_at = CURRENT_TIMESTAMP
            '''
            
            db_manager.execute_query(query, (
                guild_id,
                default_config['enabled'],
                default_config['require_mutual_servers'],
                default_config['require_mutual_friends'],
                default_config['minimum_mutual_servers'],
                default_config['minimum_mutual_friends'],
                default_config['whitelist_user_ids'],
                default_config['blacklist_user_ids'],
                default_config['log_channel_id']
            ))
            
            logger.info(f"Enabled membership screening for guild {guild_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error enabling screening: {e}")
            return False
    
    async def get_mutual_servers(self, user: discord.User) -> List[discord.Guild]:
        """Get mutual servers between bot and user"""
        try:
            mutual_guilds = []
            for guild in self.bot.guilds:
                if guild.get_member(user.id):
                    mutual_guilds.append(guild)
            return mutual_guilds
        except Exception as e:
            logger.error(f"Error getting mutual servers for {user}: {e}")
            return []
    
    async def get_mutual_friends(self, user: discord.User) -> List[discord.User]:
        """Get mutual friends between bot and user"""
        try:
            # Note: Discord API limitations - this is best effort
            # We can check mutual guilds and see common members
            mutual_friends = []
            user_guilds = []
            
            # Get all guilds the user is in that the bot can see
            for guild in self.bot.guilds:
                member = guild.get_member(user.id)
                if member:
                    user_guilds.append(guild)
            
            # For each mutual guild, check for potential friends
            # (Users who are in multiple servers with the target user)
            user_connections = set()
            for guild in user_guilds:
                for member in guild.members:
                    if member.id != user.id and not member.bot:
                        user_connections.add(member.id)
            
            # Count users who appear in multiple guilds with target
            friend_counts = {}
            for guild in user_guilds:
                for member in guild.members:
                    if member.id in user_connections:
                        friend_counts[member.id] = friend_counts.get(member.id, 0) + 1
            
            # Consider users in 2+ mutual servers as potential friends
            for user_id, count in friend_counts.items():
                if count >= 2:  # In multiple servers together
                    user_obj = self.bot.get_user(user_id)
                    if user_obj:
                        mutual_friends.append(user_obj)
            
            return mutual_friends[:10]  # Limit to reasonable number
            
        except Exception as e:
            logger.error(f"Error getting mutual friends for {user}: {e}")
            return []
    
    async def should_deny_membership(self, guild_id: int, user: discord.User) -> tuple[bool, str]:
        """Check if user should be denied membership"""
        try:
            config = await self.get_screening_config(guild_id)
            if not config or not config.get('enabled'):
                return False, "Screening disabled"
            
            # Check whitelist
            if user.id in config.get('whitelist_user_ids', []):
                return False, "User whitelisted"
            
            # Check blacklist
            if user.id in config.get('blacklist_user_ids', []):
                return True, "User blacklisted"
            
            # Check mutual servers requirement
            if config.get('require_mutual_servers'):
                mutual_servers = await self.get_mutual_servers(user)
                min_servers = config.get('minimum_mutual_servers', 1)
                
                if len(mutual_servers) < min_servers:
                    return True, f"Insufficient mutual servers ({len(mutual_servers)} < {min_servers})"
            
            # Check mutual friends requirement
            if config.get('require_mutual_friends'):
                mutual_friends = await self.get_mutual_friends(user)
                min_friends = config.get('minimum_mutual_friends', 1)
                
                if len(mutual_friends) < min_friends:
                    return True, f"Insufficient mutual friends ({len(mutual_friends)} < {min_friends})"
            
            return False, "Requirements met"
            
        except Exception as e:
            logger.error(f"Error checking membership requirements: {e}")
            return False, "Error occurred"
    
    async def process_membership_request(self, guild: discord.Guild, user: discord.User) -> bool:
        """Process membership request and auto-deny if needed"""
        try:
            should_deny, reason = await self.should_deny_membership(guild.id, user)
            
            if should_deny:
                # Log the denial
                await self.log_screening_action(guild.id, user.id, "DENIED", reason)
                
                # Send denial message to user
                await self.send_denial_message(user, guild, reason)
                
                # Log to admin channel
                await self.log_to_admin_channel(guild, user, "DENIED", reason)
                
                logger.info(f"Denied membership for {user} in {guild.name}: {reason}")
                return True
            else:
                # Log the approval
                await self.log_screening_action(guild.id, user.id, "APPROVED", reason)
                logger.info(f"Approved membership for {user} in {guild.name}: {reason}")
                return False
                
        except Exception as e:
            logger.error(f"Error processing membership request: {e}")
            return False
    
    async def log_screening_action(self, guild_id: int, user_id: int, action: str, reason: str):
        """Log screening action to database"""
        try:
            query = '''
                INSERT INTO membership_screening_history 
                (guild_id, user_id, action, reason, processed_at)
                VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
            '''
            db_manager.execute_query(query, (guild_id, user_id, action, reason))
        except Exception as e:
            logger.error(f"Error logging screening action: {e}")
    
    async def send_denial_message(self, user: discord.User, guild: discord.Guild, reason: str):
        """Send denial message to user"""
        try:
            embed = discord.Embed(
                title="🚫 Membership Application Denied",
                description=f"Your application to join **{guild.name}** has been automatically denied.",
                color=0xFF4444
            )
            
            embed.add_field(
                name="Reason",
                value=reason,
                inline=False
            )
            
            embed.add_field(
                name="Requirements",
                value="• Must share at least one mutual server\n• Account must have established connections\n• No suspicious activity detected",
                inline=False
            )
            
            embed.add_field(
                name="What You Can Do",
                value="• Join other Discord communities first\n• Build your Discord presence\n• Contact an administrator if you believe this is an error",
                inline=False
            )
            
            embed.set_footer(text="CARTEL Automated Security System")
            
            await user.send(embed=embed)
            
        except discord.Forbidden:
            logger.warning(f"Could not send denial message to {user} - DMs disabled")
        except Exception as e:
            logger.error(f"Error sending denial message: {e}")
    
    async def log_to_admin_channel(self, guild: discord.Guild, user: discord.User, action: str, reason: str):
        """Log screening action to admin channel"""
        try:
            config = await self.get_screening_config(guild.id)
            if not config or not config.get('log_channel_id'):
                return
            
            channel = guild.get_channel(config['log_channel_id'])
            if not channel:
                return
            
            color = 0xFF4444 if action == "DENIED" else 0x00FF00
            
            embed = discord.Embed(
                title=f"🛡️ Membership Screening: {action}",
                description=f"**User:** {user.mention} ({user})\n**User ID:** {user.id}\n**Action:** {action}\n**Reason:** {reason}",
                color=color,
                timestamp=discord.utils.utcnow()
            )
            
            embed.add_field(
                name="Account Info",
                value=f"**Created:** {user.created_at.strftime('%B %d, %Y')}\n**Age:** {(discord.utils.utcnow() - user.created_at).days} days",
                inline=True
            )
            
            mutual_servers = await self.get_mutual_servers(user)
            embed.add_field(
                name="Mutual Servers",
                value=f"{len(mutual_servers)} servers",
                inline=True
            )
            
            embed.set_footer(text="CARTEL Security System")
            
            await channel.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error logging to admin channel: {e}")

# Global instance
membership_screening = None

def get_membership_screening(bot) -> MembershipScreeningSystem:
    """Get or create membership screening system instance"""
    global membership_screening
    if membership_screening is None:
        membership_screening = MembershipScreeningSystem(bot)
    return membership_screening