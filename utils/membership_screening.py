"""
Membership Screening System
Automatically denies users without mutual servers or friends
"""

import discord
import logging
import asyncio
from typing import List, Optional, Set, Dict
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
                    discovery_protection_enabled BOOLEAN DEFAULT TRUE,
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
                 blacklist_user_ids, log_channel_id, discovery_protection_enabled)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (guild_id) DO UPDATE SET
                    enabled = EXCLUDED.enabled,
                    require_mutual_servers = EXCLUDED.require_mutual_servers,
                    require_mutual_friends = EXCLUDED.require_mutual_friends,
                    minimum_mutual_servers = EXCLUDED.minimum_mutual_servers,
                    minimum_mutual_friends = EXCLUDED.minimum_mutual_friends,
                    whitelist_user_ids = EXCLUDED.whitelist_user_ids,
                    blacklist_user_ids = EXCLUDED.blacklist_user_ids,
                    log_channel_id = EXCLUDED.log_channel_id,
                    discovery_protection_enabled = EXCLUDED.discovery_protection_enabled,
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
                default_config['log_channel_id'],
                default_config.get('discovery_protection_enabled', True)
            ))
            
            logger.info(f"Enabled membership screening for guild {guild_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error enabling screening: {e}")
            return False
    
    async def get_mutual_servers(self, user: discord.User) -> List[discord.Guild]:
        """Get mutual servers between bot and user (legacy method)"""
        try:
            mutual_guilds = []
            for guild in self.bot.guilds:
                if guild.get_member(user.id):
                    mutual_guilds.append(guild)
            return mutual_guilds
        except Exception as e:
            logger.error(f"Error getting mutual servers for {user}: {e}")
            return []

    async def get_mutual_servers_with_guild_members(self, user: discord.User, guild: discord.Guild) -> Dict:
        """Get mutual servers between applicant and existing guild members"""
        try:
            # Get all servers the applicant is in that the bot can see
            applicant_guilds = set()
            for bot_guild in self.bot.guilds:
                if bot_guild.get_member(user.id):
                    applicant_guilds.add(bot_guild.id)
            
            if not applicant_guilds:
                return {
                    "total_connections": 0,
                    "unique_members_with_mutuals": 0,
                    "mutual_servers": [],
                    "connection_details": []
                }
            
            # Check each guild member for mutual servers with applicant
            connection_details = []
            unique_members_with_mutuals = set()
            mutual_server_counts = {}
            
            # Process members in batches to avoid overwhelming the system
            members = [m for m in guild.members if not m.bot]
            batch_size = 20
            
            for i in range(0, len(members), batch_size):
                batch = members[i:i + batch_size]
                
                for member in batch:
                    # Check which servers this member shares with the applicant
                    member_mutual_servers = []
                    
                    for bot_guild in self.bot.guilds:
                        # Skip the current guild we're checking for
                        if bot_guild.id == guild.id:
                            continue
                            
                        # Check if both applicant and member are in this server
                        if (bot_guild.get_member(user.id) and 
                            bot_guild.get_member(member.id)):
                            member_mutual_servers.append({
                                "guild_id": bot_guild.id,
                                "guild_name": bot_guild.name,
                                "member_count": bot_guild.member_count
                            })
                            
                            # Count this mutual server
                            if bot_guild.id not in mutual_server_counts:
                                mutual_server_counts[bot_guild.id] = {
                                    "guild_name": bot_guild.name,
                                    "shared_members": 0
                                }
                            mutual_server_counts[bot_guild.id]["shared_members"] += 1
                    
                    if member_mutual_servers:
                        unique_members_with_mutuals.add(member.id)
                        connection_details.append({
                            "member_id": member.id,
                            "member_name": str(member),
                            "mutual_servers": member_mutual_servers,
                            "mutual_count": len(member_mutual_servers)
                        })
                
                # Small delay between batches
                if i + batch_size < len(members):
                    await asyncio.sleep(0.1)
            
            # Calculate total connections (sum of all mutual server instances)
            total_connections = sum(
                len(detail["mutual_servers"]) for detail in connection_details
            )
            
            # Sort connection details by number of mutual servers (strongest connections first)
            connection_details.sort(key=lambda x: x["mutual_count"], reverse=True)
            
            result = {
                "total_connections": total_connections,
                "unique_members_with_mutuals": len(unique_members_with_mutuals),
                "mutual_servers": list(mutual_server_counts.values()),
                "connection_details": connection_details[:10],  # Limit for performance
                "summary": {
                    "has_connections": total_connections > 0,
                    "strong_connections": len([d for d in connection_details if d["mutual_count"] >= 3]),
                    "total_mutual_servers": len(mutual_server_counts)
                }
            }
            
            logger.info(f"Mutual server analysis for {user}: {total_connections} total connections with {len(unique_members_with_mutuals)} members")
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing mutual servers with guild members for {user}: {e}")
            return {
                "total_connections": 0,
                "unique_members_with_mutuals": 0,
                "mutual_servers": [],
                "connection_details": [],
                "error": str(e)
            }
    
    async def get_mutual_friends(self, user: discord.User) -> List[discord.User]:
        """Get mutual friends between bot and user (legacy method)"""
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

    async def get_mutual_friends_with_guild_members(self, user: discord.User, guild: discord.Guild) -> Dict:
        """Get mutual friends between applicant and existing guild members"""
        try:
            # Get all users the applicant is connected to across servers
            applicant_connections = {}  # user_id -> {guilds: [guild_ids], count: int}
            
            # Scan all servers the bot can see to find the applicant's connections
            for bot_guild in self.bot.guilds:
                if bot_guild.get_member(user.id):
                    # Applicant is in this server, check who else is there
                    for member in bot_guild.members:
                        if member.id != user.id and not member.bot:
                            if member.id not in applicant_connections:
                                applicant_connections[member.id] = {
                                    "guilds": [],
                                    "count": 0,
                                    "member_obj": member
                                }
                            applicant_connections[member.id]["guilds"].append(bot_guild.id)
                            applicant_connections[member.id]["count"] += 1
            
            # Now check which of these connections are in our target guild
            friend_connections = []
            guild_members_with_friends = set()
            
            for member in guild.members:
                if member.bot:
                    continue
                    
                # Check if this guild member has connections with the applicant
                if member.id in applicant_connections:
                    connection_data = applicant_connections[member.id]
                    
                    # Consider as "friends" if they share multiple servers
                    if connection_data["count"] >= 2:
                        guild_members_with_friends.add(member.id)
                        
                        # Get the shared guilds
                        shared_guilds = []
                        for guild_id in connection_data["guilds"]:
                            shared_guild = self.bot.get_guild(guild_id)
                            if shared_guild:
                                shared_guilds.append({
                                    "guild_id": guild_id,
                                    "guild_name": shared_guild.name,
                                    "member_count": shared_guild.member_count
                                })
                        
                        friend_connections.append({
                            "guild_member_id": member.id,
                            "guild_member_name": str(member),
                            "shared_guilds": shared_guilds,
                            "friendship_strength": connection_data["count"],
                            "is_strong_friend": connection_data["count"] >= 3
                        })
            
            # Sort by friendship strength
            friend_connections.sort(key=lambda x: x["friendship_strength"], reverse=True)
            
            # Calculate summary statistics
            total_friend_connections = len(friend_connections)
            strong_friends = len([f for f in friend_connections if f["is_strong_friend"]])
            total_shared_guilds = sum(len(f["shared_guilds"]) for f in friend_connections)
            
            result = {
                "total_friend_connections": total_friend_connections,
                "guild_members_with_friends": len(guild_members_with_friends),
                "strong_friends": strong_friends,
                "total_shared_guilds": total_shared_guilds,
                "friend_details": friend_connections[:10],  # Limit for performance
                "summary": {
                    "has_friends": total_friend_connections > 0,
                    "has_strong_friends": strong_friends > 0,
                    "well_connected": total_friend_connections >= 3
                }
            }
            
            logger.info(f"Mutual friends analysis for {user}: {total_friend_connections} friend connections with {len(guild_members_with_friends)} guild members")
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing mutual friends with guild members for {user}: {e}")
            return {
                "total_friend_connections": 0,
                "guild_members_with_friends": 0,
                "strong_friends": 0,
                "total_shared_guilds": 0,
                "friend_details": [],
                "error": str(e)
            }
    
    async def should_deny_membership(self, guild_id: int, user: discord.User) -> tuple[bool, str]:
        """Check if user should be denied membership based on connections with guild members"""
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
            
            # Get the guild object
            guild = self.bot.get_guild(guild_id)
            if not guild:
                return False, "Guild not found"
            
            # NEW: Check mutual servers with existing guild members
            member_connections = await self.get_mutual_servers_with_guild_members(user, guild)
            
            # NEW: Check mutual friends with existing guild members
            friend_connections = await self.get_mutual_friends_with_guild_members(user, guild)
            
            # Enhanced screening based on member connections
            total_server_connections = member_connections.get('total_connections', 0)
            unique_server_members = member_connections.get('unique_members_with_mutuals', 0)
            total_friend_connections = friend_connections.get('total_friend_connections', 0)
            unique_friend_members = friend_connections.get('guild_members_with_friends', 0)
            
            # Configurable thresholds (can be adjusted)
            min_total_connections = config.get('minimum_member_connections', 1)
            min_unique_members = config.get('minimum_connected_members', 1)
            min_friend_connections = config.get('minimum_friend_connections', 0)
            
            # Calculate combined connection score
            combined_connections = total_server_connections + total_friend_connections
            combined_unique_members = max(unique_server_members, unique_friend_members)
            
            # Check if user has sufficient connections with existing members
            if combined_connections < min_total_connections:
                return True, f"Insufficient connections with guild members ({combined_connections} total connections [{total_server_connections} servers + {total_friend_connections} friends], minimum {min_total_connections} required)"
            
            if combined_unique_members < min_unique_members:
                return True, f"Not connected to enough guild members ({combined_unique_members} members, minimum {min_unique_members} required)"
            
            # Additional friend-specific checks
            if config.get('require_mutual_friends') and min_friend_connections > 0:
                if total_friend_connections < min_friend_connections:
                    return True, f"Insufficient friend connections with guild members ({total_friend_connections} < {min_friend_connections})"
            
            # Legacy checks (fallback to bot-based mutual servers if member connections aren't sufficient)
            if config.get('require_mutual_servers') and combined_connections == 0:
                mutual_servers = await self.get_mutual_servers(user)
                min_servers = config.get('minimum_mutual_servers', 1)
                
                if len(mutual_servers) < min_servers:
                    return True, f"No connections with guild members and insufficient bot mutual servers ({len(mutual_servers)} < {min_servers})"
            
            # Check mutual friends requirement (legacy)
            if config.get('require_mutual_friends') and total_friend_connections == 0:
                mutual_friends = await self.get_mutual_friends(user)
                min_friends = config.get('minimum_mutual_friends', 1)
                
                if len(mutual_friends) < min_friends:
                    return True, f"Insufficient mutual friends ({len(mutual_friends)} < {min_friends})"
            
            return False, f"Approved: {total_server_connections} server connections + {total_friend_connections} friend connections with {combined_unique_members} guild members"
            
        except Exception as e:
            logger.error(f"Error checking membership requirements: {e}")
            return False, "Error occurred"
    
    async def check_discovery_mode_ban(self, guild: discord.Guild, user: discord.User) -> bool:
        """Check if user should be banned due to discovery mode being enabled"""
        try:
            # Check if discovery is currently enabled
            # You may need to import your discovery manager here
            from discord_discovery_manager import DiscoveryManager
            
            # Check if guild has discovery enabled and apply-to-join disabled
            discovery_enabled = False
            apply_to_join_disabled = False
            
            # Check discovery status (you may need to adjust this based on your discovery manager implementation)
            try:
                # Assuming discovery manager has a method to check if discovery is active
                discovery_enabled = hasattr(guild, 'discovery_enabled') and guild.discovery_enabled
            except:
                discovery_enabled = False
            
            # Check if "apply to join" / membership screening is disabled for the guild
            try:
                apply_to_join_disabled = not guild.features or 'MEMBER_VERIFICATION_GATE_ENABLED' not in guild.features
            except:
                apply_to_join_disabled = True
                
            if discovery_enabled and apply_to_join_disabled:
                # Send DM before banning
                await self.send_discovery_mode_message(user, guild)
                
                # Ban the user immediately
                try:
                    await guild.ban(
                        user, 
                        reason="Discovery mode active - Private community temporarily visible",
                        delete_message_days=0
                    )
                    
                    # Log the ban
                    await self.log_screening_action(
                        guild.id, 
                        user.id, 
                        "DISCOVERY_BAN", 
                        "Discovery mode active with apply-to-join disabled"
                    )
                    
                    # Log to admin channel
                    await self.log_discovery_ban_to_admin(guild, user)
                    
                    logger.info(f"🚫 Discovery mode ban: {user} banned from {guild.name}")
                    return True
                    
                except discord.Forbidden:
                    logger.error(f"❌ Cannot ban {user} - missing permissions")
                except Exception as ban_error:
                    logger.error(f"❌ Error banning {user}: {ban_error}")
                    
            return False
            
        except Exception as e:
            logger.error(f"Error checking discovery mode ban: {e}")
            return False

    async def send_discovery_mode_message(self, user: discord.User, guild: discord.Guild):
        """Send discovery mode explanation DM to user"""
        try:
            embed = discord.Embed(
                title="🔒 Private Community - Discovery Mode Active",
                description="Thank you for your interest in our community. We are currently visible due to temporary discovery settings, but remain a private, invitation-only community.",
                color=0xFF6B35
            )
            
            embed.add_field(
                name="📋 What this means:",
                value="• This server is normally private and hidden\n• Discovery mode is temporarily enabled for technical reasons\n• We maintain strict access control regardless of visibility\n• This is not an open community",
                inline=False
            )
            
            embed.add_field(
                name="🤝 How to join properly:",
                value="• Get an invitation from an existing member\n• Wait for discovery mode to be disabled\n• Apply through our official channels when available",
                inline=False
            )
            
            embed.set_footer(text=f"{guild.name} • Private Community")
            
            await user.send(embed=embed)
            logger.info(f"📨 Sent discovery mode explanation to {user}")
            
        except discord.Forbidden:
            logger.warning(f"Could not send discovery mode message to {user} - DMs disabled")
        except Exception as e:
            logger.error(f"Error sending discovery mode message: {e}")

    async def log_discovery_ban_to_admin(self, guild: discord.Guild, user: discord.User):
        """Log discovery mode ban to admin channels"""
        try:
            config = await self.get_screening_config(guild.id)
            if not config or not config.get('log_channel_id'):
                return
            
            channel = guild.get_channel(config['log_channel_id'])
            if not channel:
                return
            
            embed = discord.Embed(
                title="🔒 Discovery Mode Auto-Ban",
                description=f"User automatically banned due to discovery mode being active",
                color=0xFF6B35,
                timestamp=discord.utils.utcnow()
            )
            
            embed.add_field(
                name="👤 User",
                value=f"{user.mention}\n`{user.id}`\n{user}",
                inline=True
            )
            
            embed.add_field(
                name="⚙️ Reason",
                value="Discovery mode active with apply-to-join disabled",
                inline=True
            )
            
            embed.add_field(
                name="📅 Account Info",
                value=f"**Created:** {user.created_at.strftime('%B %d, %Y')}\n**Age:** {(discord.utils.utcnow() - user.created_at).days} days",
                inline=True
            )
            
            embed.add_field(
                name="📝 Action Taken",
                value="• User banned immediately\n• DM explanation sent\n• No message history deleted",
                inline=False
            )
            
            if user.avatar:
                embed.set_thumbnail(url=user.avatar.url)
            
            embed.set_footer(
                text=f"CARTEL Discovery Protection • {guild.name}",
                icon_url=guild.icon.url if guild.icon else None
            )
            
            await channel.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error logging discovery ban to admin: {e}")

    async def process_membership_request(self, guild: discord.Guild, user: discord.User) -> bool:
        """Process membership request using Discord's proper approve/deny API"""
        try:
            # First check if this is a discovery mode situation
            discovery_ban_applied = await self.check_discovery_mode_ban(guild, user)
            if discovery_ban_applied:
                return True  # User was banned due to discovery mode
            
            should_deny, reason = await self.should_deny_membership(guild.id, user)
            
            # Get connection details for enhanced logging
            member_connections = await self.get_mutual_servers_with_guild_members(user, guild)
            friend_connections = await self.get_mutual_friends_with_guild_members(user, guild)
            
            connection_details = {
                'server_connections': member_connections.get('total_connections', 0),
                'friend_connections': friend_connections.get('total_friend_connections', 0),
                'unique_members': max(
                    member_connections.get('unique_members_with_mutuals', 0),
                    friend_connections.get('guild_members_with_friends', 0)
                )
            }
            
            # Find the pending member
            member = guild.get_member(user.id)
            if not member:
                logger.warning(f"User {user} not found as member in {guild.name}")
                return False
                
            if not getattr(member, 'pending', False):
                logger.warning(f"User {user} is not pending in {guild.name}")
                return False
            
            if should_deny:
                # Use proper Discord membership screening deny API
                try:
                    # Method 1: Try the proper membership screening endpoint
                    await guild._state.http.request(
                        discord.http.Route(
                            'PUT', 
                            f'/guilds/{guild.id}/members/{user.id}',
                            guild_id=guild.id,
                            user_id=user.id
                        ),
                        json={'pending': False, 'roles': []}  # Deny with no roles
                    )
                    logger.info(f"✅ Successfully denied membership for {user} using proper API")
                except Exception as api_error:
                    logger.warning(f"⚠️ Direct API deny failed: {api_error}, trying alternative method")
                    try:
                        # Method 2: Kick the pending member (this removes them from pending)
                        await member.kick(reason=f"Membership screening failed: {reason}")
                        logger.info(f"✅ Successfully denied membership by kicking {user}")
                    except Exception as kick_error:
                        logger.error(f"❌ Both deny methods failed for {user}: {kick_error}")
                        return False
                
                # Log the denial
                await self.log_screening_action(guild.id, user.id, "DENIED", reason)
                
                # Send denial message to user
                await self.send_denial_message(user, guild, reason)
                
                # Log to lifecycle channel with detailed connection info
                await self.log_to_admin_channel(guild, user, "DENIED", reason, connection_details)
                
                logger.info(f"Denied membership for {user} in {guild.name}: {reason}")
                return True
            else:
                # Use proper Discord membership screening approve API
                try:
                    # Get default member role for the guild
                    default_role_id = guild.default_role.id
                    
                    # Method 1: Try the proper membership screening approval endpoint
                    await guild._state.http.request(
                        discord.http.Route(
                            'PUT', 
                            f'/guilds/{guild.id}/members/{user.id}',
                            guild_id=guild.id,
                            user_id=user.id
                        ),
                        json={'pending': False, 'roles': [str(default_role_id)]}  # Approve with default role
                    )
                    logger.info(f"✅ Successfully approved membership for {user} using proper API")
                except Exception as api_error:
                    logger.warning(f"⚠️ Direct API approve failed: {api_error}, trying alternative method")
                    try:
                        # Method 2: Edit member to remove pending status
                        await member.edit(pending=False, reason=f"Approved: {reason}")
                        logger.info(f"✅ Successfully approved membership using edit method")
                    except Exception as edit_error:
                        logger.error(f"❌ Both approve methods failed for {user}: {edit_error}")
                        return False
                
                # Log the approval
                await self.log_screening_action(guild.id, user.id, "APPROVED", reason)
                
                # Send approval message to user
                await self.send_approval_message(user, guild)
                
                # Log approval to lifecycle channel with connection details
                await self.log_to_admin_channel(guild, user, "APPROVED", reason, connection_details)
                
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
                title="🚫 Membership Application",
                description="Thank you for your interest. At this time, your mutual connections do not meet our entry criteria. We encourage you to reapply if circumstances change.",
                color=0xFF4444
            )
            
            embed.set_footer(text=f"{guild.name} Automated Security System")
            
            await user.send(embed=embed)
            
        except discord.Forbidden:
            logger.warning(f"Could not send denial message to {user} - DMs disabled")
        except Exception as e:
            logger.error(f"Error sending denial message: {e}")

    async def send_approval_message(self, user: discord.User, guild: discord.Guild):
        """Send approval message to user"""
        try:
            embed = discord.Embed(
                title="✅ Membership Application Approved",
                description="Thank you for applying. Your mutual connection with an existing member has been verified and your request has been approved. Welcome aboard.",
                color=0x00FF00
            )
            
            embed.set_footer(text=f"Welcome to {guild.name}")
            
            await user.send(embed=embed)
            
        except discord.Forbidden:
            logger.warning(f"Could not send approval message to {user} - DMs disabled")
        except Exception as e:
            logger.error(f"Error sending approval message: {e}")
    
    async def log_to_admin_channel(self, guild: discord.Guild, user: discord.User, action: str, reason: str, connection_details: Dict = None):
        """Log screening action to lifecycle channel with detailed connection info"""
        try:
            config = await self.get_screening_config(guild.id)
            if not config or not config.get('log_channel_id'):
                return
            
            channel = guild.get_channel(config['log_channel_id'])
            if not channel:
                return
            
            # Enhanced color coding and emojis
            color = discord.Color.red() if action == "DENIED" else discord.Color.green()
            emoji = "❌" if action == "DENIED" else "✅"
            
            embed = discord.Embed(
                title=f"{emoji} Membership Screening: {action}",
                color=color,
                timestamp=discord.utils.utcnow()
            )
            
            # User information section
            embed.add_field(
                name="👤 User",
                value=f"{user.mention}\n`{user.id}`\n{user}",
                inline=True
            )
            
            embed.add_field(
                name="📅 Account Info",
                value=f"**Created:** {user.created_at.strftime('%B %d, %Y')}\n**Age:** {(discord.utils.utcnow() - user.created_at).days} days",
                inline=True
            )
            
            embed.add_field(
                name="📝 Decision",
                value=f"**{action}**",
                inline=True
            )
            
            # Enhanced connection details if available
            if connection_details:
                server_connections = connection_details.get('server_connections', 0)
                friend_connections = connection_details.get('friend_connections', 0)
                unique_members = connection_details.get('unique_members', 0)
                total_connections = server_connections + friend_connections
                
                connection_text = f"🔗 **{total_connections}** total connections\n"
                connection_text += f"📡 **{server_connections}** server connections\n"
                connection_text += f"👥 **{friend_connections}** friend connections\n"
                connection_text += f"🎯 Connected to **{unique_members}** guild members"
                
                embed.add_field(
                    name="🌐 Social Connections Analysis",
                    value=connection_text,
                    inline=False
                )
            else:
                # Fallback to legacy mutual servers check
                mutual_servers = await self.get_mutual_servers(user)
                embed.add_field(
                    name="🌐 Mutual Servers (Legacy)",
                    value=f"**{len(mutual_servers)}** mutual servers with bot",
                    inline=False
                )
            
            # Add reason for decision
            embed.add_field(
                name="📋 Reason",
                value=reason,
                inline=False
            )
            
            # Add user avatar if available
            if user.avatar:
                embed.set_thumbnail(url=user.avatar.url)
            
            # Enhanced footer with guild info
            embed.set_footer(
                text=f"CARTEL Membership Screening • {guild.name}",
                icon_url=guild.icon.url if guild.icon else None
            )
            
            await channel.send(embed=embed)
            logger.info(f"Logged {action} decision for {user} to lifecycle channel {channel.name}")
            
        except Exception as e:
            logger.error(f"Error logging to admin channel: {e}")
            import traceback
            traceback.print_exc()

# Global instance
membership_screening = None

def get_membership_screening(bot) -> MembershipScreeningSystem:
    """Get or create membership screening system instance"""
    global membership_screening
    if membership_screening is None:
        membership_screening = MembershipScreeningSystem(bot)
    return membership_screening