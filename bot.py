import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging
import os
import random
import string
import re
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from config import Config
from utils.sc_verifier import StarCitizenVerifier
from utils.database import UserDatabase
from utils.guild_config import GuildConfigDatabase

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Initialize components
config = Config()
verifier = StarCitizenVerifier()
db = UserDatabase()
guild_config_db = GuildConfigDatabase()

@bot.event
async def on_ready():
    """Event triggered when bot is ready"""
    logger.info(f'{bot.user} has connected to Discord!')
    logger.info(f'Bot is in {len(bot.guilds)} guilds')
    
    # Load guild configurations
    await load_guild_configurations()
    
    # Sync slash commands
    try:
        synced = await bot.tree.sync()
        logger.info(f"Synced {len(synced)} slash commands")
    except Exception as e:
        logger.error(f"Failed to sync slash commands: {e}")

async def load_guild_configurations():
    """Load guild-specific configurations from database"""
    try:
        all_configs = guild_config_db.get_all_guild_configs()
        logger.info(f"Loading {len(all_configs)} guild configurations")
        
        for guild_config in all_configs:
            guild_id = guild_config['guild_id']
            org = guild_config['organization']
            role = guild_config['verified_role_name']
            
            # For now, we'll just log the loaded configs
            # In a multi-guild bot, you'd want to store these per-guild
            if org:
                logger.info(f"Guild {guild_id}: Organization = {org}")
            if role:
                logger.info(f"Guild {guild_id}: Verified role = {role}")
                
        # If there's at least one configuration, use the most recent one as default
        if all_configs:
            latest_config = all_configs[0]  # Already ordered by updated_at DESC
            if latest_config['organization']:
                config.SC_ORGANIZATION = latest_config['organization']
                logger.info(f"Set default organization to: {config.SC_ORGANIZATION}")
            if latest_config['verified_role_name']:
                config.VERIFIED_ROLE_NAME = latest_config['verified_role_name']
                logger.info(f"Set default verified role to: {config.VERIFIED_ROLE_NAME}")
                
    except Exception as e:
        logger.error(f"Error loading guild configurations: {e}")

def get_guild_organization(guild_id: int) -> str:
    """Get organization for a specific guild, fallback to default"""
    guild_org = guild_config_db.get_organization(guild_id)
    return guild_org if guild_org else config.SC_ORGANIZATION

def get_guild_verified_role(guild_id: int) -> str:
    """Get verified role for a specific guild, fallback to default"""
    guild_role = guild_config_db.get_verified_role_name(guild_id)
    return guild_role if guild_role else config.VERIFIED_ROLE_NAME

@bot.command(name='verify')
async def verify_user(ctx, sc_handle: str):
    """
    Verify Star Citizen organization membership
    Usage: !verify <your_sc_handle>
    """
    if not sc_handle:
        embed = discord.Embed(
            title="❌ Error",
            description="Please provide your Star Citizen handle.\nUsage: `!verify <your_sc_handle>`",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    # Send initial processing message
    processing_embed = discord.Embed(
        title="🔄 Verifying...",
        description=f"Checking organization membership for handle: `{sc_handle}`\nThis may take a few moments...",
        color=discord.Color.blue()
    )
    message = await ctx.send(embed=processing_embed)

    try:
        # Verify organization membership
        is_member = await verifier.verify_membership(sc_handle, config.SC_ORGANIZATION)
        
        if is_member:
            # Store verification in database first
            db.add_verified_user(ctx.author.id, sc_handle, config.SC_ORGANIZATION)
            
            # Try to add verified role
            role = discord.utils.get(ctx.guild.roles, name=config.VERIFIED_ROLE_NAME)
            if role:
                try:
                    await ctx.author.add_roles(role)
                    success_embed = discord.Embed(
                        title="✅ Verification Successful",
                        description=f"Welcome, {sc_handle}! You have been verified as a member of {config.SC_ORGANIZATION}.",
                        color=discord.Color.green()
                    )
                    success_embed.add_field(name="Role Assigned", value=f"@{config.VERIFIED_ROLE_NAME}", inline=False)
                    logger.info(f"Successfully verified {ctx.author} ({ctx.author.id}) with SC handle {sc_handle}")
                except discord.Forbidden:
                    success_embed = discord.Embed(
                        title="⚠️ Verification Complete (Role Assignment Failed)",
                        description=f"Welcome, {sc_handle}! You have been verified as a member of {config.SC_ORGANIZATION}.\n\n⚠️ I don't have permission to assign the `{config.VERIFIED_ROLE_NAME}` role. Please contact an administrator.",
                        color=discord.Color.orange()
                    )
                    success_embed.add_field(name="Required Permission", value="The bot needs 'Manage Roles' permission to assign roles automatically.", inline=False)
                    logger.warning(f"Missing permission to assign role to {ctx.author} ({ctx.author.id})")
                except Exception as e:
                    success_embed = discord.Embed(
                        title="⚠️ Verification Complete (Role Assignment Error)",
                        description=f"Welcome, {sc_handle}! You have been verified as a member of {config.SC_ORGANIZATION}.\n\n⚠️ An error occurred while assigning the role.",
                        color=discord.Color.orange()
                    )
                    logger.error(f"Error assigning role to {ctx.author} ({ctx.author.id}): {str(e)}")
            else:
                success_embed = discord.Embed(
                    title="⚠️ Verification Complete (Role Not Found)",
                    description=f"Welcome, {sc_handle}! You have been verified as a member of {config.SC_ORGANIZATION}.\n\n⚠️ The role `{config.VERIFIED_ROLE_NAME}` doesn't exist on this server.",
                    color=discord.Color.orange()
                )
                success_embed.add_field(name="Setup Required", value="Run `!setup` to create the verified role.", inline=False)
                logger.warning(f"Verified role '{config.VERIFIED_ROLE_NAME}' not found in guild {ctx.guild.id}")
        else:
            fail_embed = discord.Embed(
                title="❌ Verification Failed",
                description=f"Handle `{sc_handle}` was not found in the {config.SC_ORGANIZATION} organization.\n\nPlease check:\n• Your handle spelling\n• Your organization membership status",
                color=discord.Color.red()
            )
            logger.info(f"Failed verification for {ctx.author} ({ctx.author.id}) with SC handle {sc_handle}")
            await message.edit(embed=fail_embed)
            return

        await message.edit(embed=success_embed)

    except Exception as e:
        error_embed = discord.Embed(
            title="🚫 Verification Error",
            description="An error occurred during verification. Please try again later or contact an administrator.",
            color=discord.Color.red()
        )
        error_embed.add_field(name="Error Details", value=f"```{str(e)[:1000]}```", inline=False)
        
        logger.error(f"Verification error for {ctx.author} ({ctx.author.id}): {str(e)}")
        await message.edit(embed=error_embed)

@bot.command(name='unverify')
async def unverify_user(ctx):
    """
    Remove verification and associated role
    Usage: !unverify
    """
    user_data = db.get_verified_user(ctx.author.id)
    
    if not user_data:
        embed = discord.Embed(
            title="❌ Not Verified",
            description="You are not currently verified.",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    try:
        # Get guild-specific role name
        guild_role = get_guild_verified_role(ctx.guild.id)
        
        # Remove verified role
        role = discord.utils.get(ctx.guild.roles, name=guild_role)
        if role and role in ctx.author.roles:
            await ctx.author.remove_roles(role)

        # Remove from database
        db.remove_verified_user(ctx.author.id)

        embed = discord.Embed(
            title="✅ Unverified",
            description="Your verification has been removed and associated roles have been revoked.",
            color=discord.Color.green()
        )
        await ctx.send(embed=embed)
        
        logger.info(f"Unverified {ctx.author} ({ctx.author.id})")

    except Exception as e:
        error_embed = discord.Embed(
            title="🚫 Error",
            description="An error occurred while removing verification.",
            color=discord.Color.red()
        )
        logger.error(f"Unverify error for {ctx.author} ({ctx.author.id}): {str(e)}")
        await ctx.send(embed=error_embed)

@bot.command(name='status')
async def check_status(ctx):
    """
    Check your current verification status
    Usage: !status
    """
    try:
        # Get guild settings first
        guild_org = get_guild_organization(ctx.guild.id)
        guild_role = get_guild_verified_role(ctx.guild.id)
        
        # Check current verification status in database
        user_data = db.get_verified_user(ctx.author.id)
        
        # Check if user has pending verification code
        code_data = db.get_verification_code(ctx.author.id)
        
        # Check if user actually has the verified role
        role = discord.utils.get(ctx.guild.roles, name=guild_role)
        has_role = role and role in ctx.author.roles
        
        if user_data and has_role:
            # User is fully verified (database + role)
            embed = discord.Embed(
                title="✅ Verification Status",
                description="You are currently verified!",
                color=discord.Color.green()
            )
            embed.add_field(name="Star Citizen Handle", value=f"`{user_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{user_data['organization']}`", inline=True)
            embed.add_field(name="Verified Since", value=f"<t:{int(user_data['verified_at'].timestamp())}:F>", inline=False)
            embed.add_field(name="Role Status", value=f"✅ {guild_role}", inline=True)
                
        elif user_data and not has_role:
            # User is in database but missing role
            embed = discord.Embed(
                title="⚠️ Verification Issue",
                description="You are verified in the database but missing the required role.",
                color=discord.Color.orange()
            )
            embed.add_field(name="Star Citizen Handle", value=f"`{user_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{user_data['organization']}`", inline=True)
            embed.add_field(name="Verified Since", value=f"<t:{int(user_data['verified_at'].timestamp())}:F>", inline=False)
            embed.add_field(name="Role Status", value=f"⚠️ Missing role: {guild_role}", inline=True)
            embed.add_field(
                name="Action Required",
                value="Contact an administrator to get the verified role assigned.",
                inline=False
            )
                
        elif code_data:
            # User has pending verification code
            from datetime import datetime
            created_at = datetime.fromisoformat(code_data['created_at'].replace('Z', '+00:00'))
            expires_at = datetime.fromisoformat(code_data['expires_at'].replace('Z', '+00:00'))
            
            embed = discord.Embed(
                title="🔄 Verification In Progress",
                description=f"You have a pending verification for **{guild_org}**",
                color=discord.Color.orange()
            )
            embed.add_field(name="SC Handle", value=f"`{code_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
            embed.add_field(name="Code Status", value=f"Generated: <t:{int(created_at.timestamp())}:R>\nExpires: <t:{int(expires_at.timestamp())}:R>", inline=False)
            
            # Check if user mistakenly has role without being verified
            if has_role:
                embed.add_field(
                    name="⚠️ Role Issue",
                    value=f"You have the {guild_role} role but aren't verified. Complete verification or contact admin.",
                    inline=False
                )
            
            embed.add_field(
                name="Next Steps",
                value=f"1. Add your verification code to your SC profile bio/signature\n2. Use `/complete_verification {code_data['sc_handle']}` to finish\n3. Or use `/check_code` to see your code again",
                inline=False
            )
            
        else:
            # User is not verified and has no pending code
            embed = discord.Embed(
                title="❌ Not Verified",
                description=f"You are not verified for **{guild_org}**",
                color=discord.Color.red()
            )
            embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
            embed.add_field(name="Target Role", value=f"`{guild_role}`", inline=True)
            
            # Check if user mistakenly has role without being verified
            if has_role:
                embed.add_field(
                    name="⚠️ Role Issue",
                    value=f"You have the {guild_role} role but aren't verified. This will be corrected - please verify properly.",
                    inline=False
                )
                embed.color = discord.Color.orange()
                embed.title = "⚠️ Unverified (Role Inconsistency)"
            
            embed.add_field(
                name="How to Verify",
                value="1. Use `/generate_code <your_sc_handle>` to start\n2. Add the code to your SC profile bio/signature\n3. Use `/complete_verification <your_sc_handle>` to finish",
                inline=False
            )
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        logger.error(f"Error in status command for {ctx.author}: {str(e)}")
        embed = discord.Embed(
            title="❌ Error",
            description="An error occurred while checking your status. Please try again.",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)

# Admin commands
@bot.command(name='setorg')
@commands.has_permissions(administrator=True)
async def set_organization(ctx, *, org_name: str):
    """
    Admin command to set the Star Citizen organization
    Usage: !setorg <organization_name>
    """
    # Save to guild-specific database
    success = guild_config_db.set_organization(ctx.guild.id, org_name)
    
    if success:
        embed = discord.Embed(
            title="✅ Configuration Updated",
            description=f"Star Citizen organization set to: `{org_name}`",
            color=discord.Color.green()
        )
        embed.add_field(
            name="Next Steps",
            value="Users can now verify their membership using:\n1. `/generate_code <sc_handle>` to get a verification code\n2. Add the code to their SC profile bio/signature\n3. `/complete_verification <sc_handle>` to finish verification",
            inline=False
        )
        logger.info(f"Organization set to {org_name} for guild {ctx.guild.id} by {ctx.author}")
    else:
        embed = discord.Embed(
            title="❌ Configuration Error",
            description="Failed to save organization setting. Please try again.",
            color=discord.Color.red()
        )
    
    await ctx.send(embed=embed)

@bot.command(name='setrole')
@commands.has_permissions(administrator=True)
async def set_verified_role(ctx, *, role_name: str):
    """
    Admin command to set the verified role name
    Usage: !setrole <role_name>
    """
    role = discord.utils.get(ctx.guild.roles, name=role_name)
    if not role:
        embed = discord.Embed(
            title="❌ Role Not Found",
            description=f"Role `{role_name}` doesn't exist on this server.",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    # Save to guild-specific database
    success = guild_config_db.set_verified_role(ctx.guild.id, role_name)
    
    if success:
        embed = discord.Embed(
            title="✅ Configuration Updated",
            description=f"Verified role set to: `{role_name}`",
            color=discord.Color.green()
        )
        logger.info(f"Verified role set to {role_name} for guild {ctx.guild.id} by {ctx.author}")
    else:
        embed = discord.Embed(
            title="❌ Configuration Error",
            description="Failed to save role setting. Please try again.",
            color=discord.Color.red()
        )
    
    await ctx.send(embed=embed)

@bot.command(name='listverified')
@commands.has_permissions(administrator=True)
async def list_verified_users(ctx):
    """
    Admin command to list all verified users
    Usage: !listverified
    """
    verified_users = db.get_all_verified_users()
    
    if not verified_users:
        embed = discord.Embed(
            title="📋 Verified Users",
            description="No verified users found.",
            color=discord.Color.blue()
        )
        await ctx.send(embed=embed)
        return

    embed = discord.Embed(
        title="📋 Verified Users",
        description=f"Total verified users: {len(verified_users)}",
        color=discord.Color.blue()
    )

    for i, user_data in enumerate(verified_users[:10]):  # Limit to first 10 users
        try:
            discord_user = bot.get_user(user_data['discord_id'])
            username = discord_user.display_name if discord_user else f"User ID: {user_data['discord_id']}"
            embed.add_field(
                name=f"{i+1}. {username}",
                value=f"SC Handle: `{user_data['sc_handle']}`\nVerified: <t:{int(user_data['verified_at'].timestamp())}:R>",
                inline=False
            )
        except Exception:
            continue

    if len(verified_users) > 10:
        embed.set_footer(text=f"Showing first 10 of {len(verified_users)} verified users")

    await ctx.send(embed=embed)

@bot.command(name='setup')
@commands.has_permissions(administrator=True)
async def setup_server(ctx):
    """
    Admin command to setup the server with required roles
    Usage: !setup
    """
    try:
        # Get guild-specific role name
        guild_role = get_guild_verified_role(ctx.guild.id)
        
        # Check if verified role exists
        role = discord.utils.get(ctx.guild.roles, name=guild_role)
        
        if role:
            embed = discord.Embed(
                title="✅ Setup Complete",
                description=f"The '{guild_role}' role already exists.",
                color=discord.Color.green()
            )
        else:
            # Create the verified role
            role = await ctx.guild.create_role(
                name=guild_role,
                color=discord.Color.green(),
                reason="Created by Star Citizen verification bot"
            )
            embed = discord.Embed(
                title="✅ Setup Complete",
                description=f"Created the '{guild_role}' role successfully.",
                color=discord.Color.green()
            )
        
        embed.add_field(
            name="Next Steps",
            value="1. Set your organization with `!setorg <org_name>`\n2. Users can now verify with `/generate_code <sc_handle>` then `/complete_verification <sc_handle>`",
            inline=False
        )
        
    except discord.Forbidden:
        embed = discord.Embed(
            title="❌ Permission Error",
            description="I don't have permission to create roles. Please ensure I have 'Manage Roles' permission.",
            color=discord.Color.red()
        )
    except Exception as e:
        embed = discord.Embed(
            title="❌ Setup Error",
            description=f"An error occurred during setup: {str(e)}",
            color=discord.Color.red()
        )
    
    await ctx.send(embed=embed)

@bot.command(name='botinfo')
async def bot_info(ctx):
    """
    Display bot information and configuration
    Usage: !botinfo
    """
    # Get guild-specific settings
    guild_org = get_guild_organization(ctx.guild.id)
    guild_role = get_guild_verified_role(ctx.guild.id)
    
    # Check if verified role exists
    role_exists = discord.utils.get(ctx.guild.roles, name=guild_role) is not None
    
    embed = discord.Embed(
        title="🤖 Star Citizen Verification Bot",
        description="Bot for verifying Star Citizen organization membership",
        color=discord.Color.blue()
    )
    embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
    embed.add_field(name="Verified Role", value=f"`{guild_role}` {'✅' if role_exists else '❌'}", inline=True)
    embed.add_field(name="Total Verified", value=f"`{len(db.get_all_verified_users())}`", inline=True)
    
    embed.add_field(
        name="Commands",
        value="• `!verify <handle>` - Verify organization membership\n• `!unverify` - Remove verification\n• `!status` - Check verification status\n• `!setup` - Setup server (Admin)\n• `!setorg <name>` - Set organization (Admin)\n• `!setrole <name>` - Set verified role (Admin)",
        inline=False
    )
    
    if not role_exists:
        embed.add_field(
            name="⚠️ Setup Required",
            value="Run `!setup` to create the verified role.",
            inline=False
        )
    
    if ctx.author.guild_permissions.administrator:
        embed.add_field(
            name="Admin Commands",
            value="• `!setorg <org>` - Set organization\n• `!setrole <role>` - Set verified role\n• `!listverified` - List verified users",
            inline=False
        )

    await ctx.send(embed=embed)

@bot.command(name='help')
async def help_command(ctx, command_name: str = ""):
    """
    Display help information for commands
    Usage: !help [command_name]
    """
    if not command_name:
        embed = discord.Embed(
            title="🤖 Star Citizen Verification Bot - Help",
            description="Use `!help <command>` for detailed information about a command.",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="🔍 User Commands",
            value="• `/generate_code <handle>` - Generate verification code\n• `/complete_verification <handle>` - Complete verification\n• `/unverify` - Remove your verification\n• `/status` - Check your verification status\n• `/botinfo` - View bot information",
            inline=False
        )
        
        if ctx.author.guild_permissions.administrator:
            embed.add_field(
                name="⚙️ Admin Commands",
                value="• `!setup` - Setup server roles\n• `!setorg <name>` - Set organization\n• `!setrole <name>` - Set verified role\n• `!listverified` - List verified users",
                inline=False
            )
        
        embed.add_field(
            name="🚀 Quick Start",
            value="1. Admin runs `!setup` to create roles\n2. Admin runs `!setorg <organization_name>`\n3. Users verify with `/generate_code <handle>` then `/complete_verification <handle>`",
            inline=False
        )
        
    else:
        # Detailed help for specific commands
        command_help = {
            "setup": {
                "title": "Setup Command (Admin Only)",
                "usage": "`!setup`",
                "description": "Creates the verified role on the server. Required before users can be verified.",
                "example": "`!setup`"
            },
            "setorg": {
                "title": "Set Organization Command (Admin Only)",
                "usage": "`!setorg <organization_name>`",
                "description": "Sets the Star Citizen organization to verify against.",
                "example": "`!setorg Test Squadron`"
            }
        }
        
        if command_name.lower() in command_help:
            help_info = command_help[command_name.lower()]
            embed = discord.Embed(
                title=f"📖 {help_info['title']}",
                description=help_info['description'],
                color=discord.Color.blue()
            )
            embed.add_field(name="Usage", value=help_info['usage'], inline=False)
            embed.add_field(name="Example", value=help_info['example'], inline=False)
        else:
            embed = discord.Embed(
                title="❌ Command Not Found",
                description=f"No help available for command `{command_name}`.\nUse `!help` to see all available commands.",
                color=discord.Color.red()
            )
    
    await ctx.send(embed=embed)

@bot.event
async def on_command_error(ctx, error):
    """Handle command errors"""
    if isinstance(error, commands.CommandNotFound):
        return  # Ignore unknown commands
    
    if isinstance(error, commands.MissingPermissions):
        embed = discord.Embed(
            title="❌ Permission Denied",
            description="You don't have permission to use this command.",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    if isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="❌ Missing Argument",
            description=f"Missing required argument: `{error.param.name}`\nUse `!help {ctx.command}` for usage information.",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return

    # Log unexpected errors
    logger.error(f"Unexpected error in command {ctx.command}: {str(error)}")
    
    embed = discord.Embed(
        title="🚫 Unexpected Error",
        description="An unexpected error occurred. Please try again later.",
        color=discord.Color.red()
    )
    await ctx.send(embed=embed)

# LOGGING FUNCTIONS
async def log_verification_to_channel(user: discord.User, sc_handle: str, organization: str):
    """Log verification to the specified channel with profile information"""
    try:
        # Get the logging channel
        log_channel_id = 1372689943775936714
        log_channel = bot.get_channel(log_channel_id)
        
        if not log_channel:
            logger.warning(f"Could not find logging channel {log_channel_id}")
            return
        
        # Get current timestamp
        from datetime import datetime
        current_time = datetime.utcnow()
        
        # Fetch Star Citizen profile information for the log
        profile_info = await fetch_sc_profile_info(sc_handle)
        
        # Create log embed
        log_embed = discord.Embed(
            title="✅ New Verification Complete",
            description=f"**{user.display_name}** has been successfully verified!",
            color=discord.Color.green()
        )
        
        log_embed.add_field(
            name="👤 Profile Information",
            value=f"**Discord:** {user.mention}\n**SC Handle:** {sc_handle}\n**Enlisted:** {profile_info.get('enlisted', 'Date not found')}",
            inline=False
        )
        
        log_embed.add_field(
            name="🏢 Organization",
            value=organization,
            inline=True
        )
        
        log_embed.add_field(
            name="🔗 Profile Link",
            value=f"[View SC Profile](https://robertsspaceindustries.com/citizens/{sc_handle})",
            inline=True
        )
        
        # Set profile picture as thumbnail if available
        if profile_info.get('profile_picture'):
            log_embed.set_thumbnail(url=profile_info['profile_picture'])
        
        # Set user's Discord avatar as author icon
        log_embed.set_author(name=f"{user.display_name} ({user.name})", icon_url=user.display_avatar.url)
        
        # Set timestamp in footer
        log_embed.set_footer(text=f"Verified on {current_time.strftime('%B %d, %Y at %I:%M %p UTC')}")
        log_embed.timestamp = current_time
        
        await log_channel.send(embed=log_embed)
        logger.info(f"Logged verification for {user} ({user.id}) to channel {log_channel_id}")
        
    except Exception as e:
        logger.error(f"Failed to log verification to channel: {str(e)}")

async def fetch_sc_profile_info(sc_handle: str) -> dict:
    """Fetch Star Citizen profile information for logging"""
    profile_info = {
        'enlisted': 'Date not found',
        'profile_picture': None
    }
    
    try:
        # Get profile URL and fetch page content
        profile_url = f"https://robertsspaceindustries.com/citizens/{sc_handle}"
        
        response = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: verifier.session.get(profile_url, timeout=10)
        )
        
        if response.status_code != 200:
            return profile_info
        
        # Parse profile information
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Try to find RSI avatar - multiple approaches for better detection
        avatar_selectors = [
            '.profile .thumb img',  # Main profile thumbnail
            '.profile-content .thumb img',  # Profile content area
            '.citizen-record .thumb img',  # Citizen record section
            '.profile-card img',  # Profile card image
            'img.thumb',  # General thumbnail class
            '.avatar img',  # Avatar container
            'img[alt*="avatar"]',  # Alt text containing avatar
            'img[alt*="profile"]',  # Alt text containing profile
            'img[src*="rsi/static/images/avatars"]',  # RSI avatar path
            'img[src*="/avatars/"]',  # Avatar directory
            'img[src*="citizen"]',  # Citizen in URL
            'img[src*="thumb"]',  # Thumbnail in URL
        ]
        
        for selector in avatar_selectors:
            try:
                element = soup.select_one(selector)
                if element and element.get('src'):
                    pic_src = element.get('src')
                    if pic_src:
                        # Normalize URL
                        if pic_src.startswith('//'):
                            normalized_url = f"https:{pic_src}"
                        elif pic_src.startswith('/'):
                            normalized_url = f"https://robertsspaceindustries.com{pic_src}"
                        else:
                            normalized_url = pic_src
                        
                        profile_info['profile_picture'] = normalized_url
                        break
            except Exception:
                continue
        
        # Try to find enlisted date
        enlisted_patterns = [
            r'enlisted[:\s]+(\w+\s+\d{1,2},?\s+\d{4})',  # "Enlisted: Apr 15, 2023"
            r'joined[:\s]+(\w+\s+\d{1,2},?\s+\d{4})',    # "Joined: Apr 15, 2023"
            r'member since[:\s]+(\w+\s+\d{1,2},?\s+\d{4})', # "Member since: Apr 15, 2023"
            r'(\w+\s+\d{1,2},?\s+\d{4})',                # Just the date format
        ]
        
        # Search in all text content
        page_text = soup.get_text().lower()
        for pattern in enlisted_patterns:
            matches = re.finditer(pattern, page_text, re.IGNORECASE)
            for match in matches:
                date_str = match.group(1)
                # Validate it looks like a reasonable date
                if any(month in date_str.lower() for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                                                               'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                    # Format the date more consistently
                    profile_info['enlisted'] = format_enlisted_date(date_str.strip())
                    break
            if profile_info['enlisted'] != "Date not found":
                break
                
    except Exception as e:
        logger.error(f"Error fetching profile info for {sc_handle}: {str(e)}")
    
    return profile_info

def format_enlisted_date(date_str: str) -> str:
    """Format enlisted date to a consistent format"""
    try:
        # Common month abbreviations mapping
        month_mapping = {
            'jan': 'January', 'feb': 'February', 'mar': 'March', 'apr': 'April',
            'may': 'May', 'jun': 'June', 'jul': 'July', 'aug': 'August',
            'sep': 'September', 'oct': 'October', 'nov': 'November', 'dec': 'December'
        }
        
        # Clean the date string
        date_str = date_str.strip().replace(',', '')
        
        # Try to parse and reformat
        for abbrev, full_name in month_mapping.items():
            if abbrev in date_str.lower():
                # Replace abbreviated month with full name
                formatted = re.sub(abbrev, full_name, date_str, flags=re.IGNORECASE)
                # Ensure proper format: Month Day, Year
                parts = formatted.split()
                if len(parts) >= 3:
                    month = parts[0]
                    day = parts[1].replace(',', '')
                    year = parts[2]
                    return f"{month} {day}, {year}"
                break
        
        # If no abbreviation found, return as-is but ensure comma format
        if ',' not in date_str and len(date_str.split()) == 3:
            parts = date_str.split()
            return f"{parts[0]} {parts[1]}, {parts[2]}"
        
        return date_str
        
    except Exception:
        return date_str

# SLASH COMMANDS
# These provide the same functionality as prefix commands but using Discord's slash command interface

@bot.tree.command(name="verify", description="Verify your Star Citizen organization membership")
@app_commands.describe(sc_handle="Your Star Citizen handle/username")
async def slash_verify(interaction: discord.Interaction, sc_handle: str):
    """Slash command version of verify"""
    try:
        await interaction.response.defer()
        
        # Check if user is already verified
        existing_user = db.get_verified_user(interaction.user.id)
        if existing_user:
            embed = discord.Embed(
                title="✅ Already Verified",
                description=f"You are already verified as `{existing_user['sc_handle']}` for {existing_user['organization']}.",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Current Status",
                value=f"Verified since: <t:{int(existing_user['verified_at'].timestamp())}:F>",
                inline=False
            )
            await interaction.followup.send(embed=embed)
            return

        # Get guild-specific settings
        guild_org = get_guild_organization(interaction.guild.id)
        guild_role = get_guild_verified_role(interaction.guild.id)
        
        # Create processing message
        processing_embed = discord.Embed(
            title="🔍 Verifying Membership...",
            description=f"Checking if `{sc_handle}` is a member of **{guild_org}**...",
            color=discord.Color.blue()
        )
        message = await interaction.followup.send(embed=processing_embed)

        # Perform verification
        is_member = await verifier.verify_membership(sc_handle, guild_org)
        
        if is_member:
            # Add to database
            db.add_verified_user(interaction.user.id, sc_handle, guild_org)
            
            # Try to assign role
            role = discord.utils.get(interaction.guild.roles, name=guild_role)
            if role:
                try:
                    await interaction.user.add_roles(role)
                    success_embed = discord.Embed(
                        title="✅ Verification Successful!",
                        description=f"Welcome, {sc_handle}! You have been verified as a member of **{guild_org}** and assigned the `{guild_role}` role.",
                        color=discord.Color.green()
                    )
                    
                    # Log verification to channel
                    await log_verification_to_channel(interaction.user, sc_handle, guild_org)
                    
                    logger.info(f"Successfully verified {interaction.user} ({interaction.user.id}) as {sc_handle}")
                    
                except discord.Forbidden:
                    success_embed = discord.Embed(
                        title="⚠️ Verification Complete (Role Assignment Failed)",
                        description=f"Welcome, {sc_handle}! You have been verified as a member of **{guild_org}**.\n\n⚠️ I don't have permission to assign the `{guild_role}` role. Please contact an administrator.",
                        color=discord.Color.orange()
                    )
                    success_embed.add_field(name="Required Permission", value="The bot needs 'Manage Roles' permission to assign roles automatically.", inline=False)
                    logger.warning(f"Missing permission to assign role to {interaction.user} ({interaction.user.id})")
                except Exception as e:
                    success_embed = discord.Embed(
                        title="⚠️ Verification Complete (Role Assignment Error)",
                        description=f"Welcome, {sc_handle}! You have been verified as a member of **{guild_org}**.\n\n⚠️ An error occurred while assigning the role.",
                        color=discord.Color.orange()
                    )
                    logger.error(f"Error assigning role to {interaction.user} ({interaction.user.id}): {str(e)}")
            else:
                success_embed = discord.Embed(
                    title="⚠️ Verification Complete (Role Not Found)",
                    description=f"Welcome, {sc_handle}! You have been verified as a member of **{guild_org}**.\n\n⚠️ The role `{guild_role}` doesn't exist on this server.",
                    color=discord.Color.orange()
                )
                success_embed.add_field(name="Setup Required", value="Run `/setup` to create the verified role.", inline=False)
                logger.warning(f"Verified role '{guild_role}' not found in guild {interaction.guild.id}")
        else:
            fail_embed = discord.Embed(
                title="❌ Verification Failed",
                description=f"Handle `{sc_handle}` was not found in the **{guild_org}** organization.\n\nPlease check:\n• Your handle spelling\n• Your organization membership status",
                color=discord.Color.red()
            )
            logger.info(f"Failed verification for {interaction.user} ({interaction.user.id}) with SC handle {sc_handle}")
            await message.edit(embed=fail_embed)
            return

        await message.edit(embed=success_embed)

    except Exception as e:
        error_embed = discord.Embed(
            title="🚫 Verification Error",
            description="An error occurred during verification. Please try again later or contact an administrator.",
            color=discord.Color.red()
        )
        error_embed.add_field(name="Error Details", value=f"```{str(e)[:1000]}```", inline=False)
        logger.error(f"Verification error for {interaction.user} ({interaction.user.id}): {str(e)}")
        
        try:
            await interaction.followup.send(embed=error_embed)
        except:
            try:
                await message.edit(embed=error_embed)
            except:
                pass

@bot.tree.command(name="unverify", description="Remove your verification and associated role")
async def slash_unverify(interaction: discord.Interaction):
    """Slash command version of unverify"""
    user_id = interaction.user.id
    
    try:
        await interaction.response.defer(ephemeral=True)
        
        # Check current verification status in database
        user_data = db.get_verified_user(user_id)
        guild_org = get_guild_organization(interaction.guild.id)
        guild_role = get_guild_verified_role(interaction.guild.id)
        
        if not user_data:
            embed = discord.Embed(
                title="❌ Not Verified",
                description=f"You are not currently verified in the database for **{guild_org}**.",
                color=discord.Color.red()
            )
            embed.add_field(
                name="Current Status",
                value=f"• Organization: `{guild_org}`\n• Target Role: `{guild_role}`\n• Database Status: Not verified",
                inline=False
            )
            embed.add_field(
                name="How to Verify", 
                value="Use the verification panel to start verification",
                inline=False
            )
            
            try:
                await interaction.followup.send(embed=embed, ephemeral=True)
            except:
                pass
            return

        # User is verified in database, proceed with complete removal
        sc_handle = user_data['sc_handle']
        organization = user_data['organization']
        role_removed = False
        
        try:
            # Remove Discord role first
            role = discord.utils.get(interaction.guild.roles, name=guild_role)
            if role and role in interaction.user.roles:
                await interaction.user.remove_roles(role)
                role_removed = True
        except Exception as role_error:
            logger.warning(f"Could not remove role from {user_id}: {role_error}")

        # Always perform database cleanup regardless of role removal success
        success = db.complete_user_removal(user_id)
        
        if success:
            embed = discord.Embed(
                title="✅ Unverified Successfully",
                description=f"Your verification as `{sc_handle}` has been completely removed from the database.",
                color=discord.Color.green()
            )
            embed.add_field(
                name="Changes Made",
                value=f"• Removed from verified users database\n• {'Role removed' if role_removed else 'Role removal failed (check permissions)'}\n• Organization: `{organization}`\n• All verification codes cleared\n• All verification data cleared",
                inline=False
            )
            embed.add_field(
                name="Re-verification",
                value="You can verify again anytime using the verification panel",
                inline=False
            )
            
            logger.info(f"Successfully unverified {interaction.user} ({user_id}) - SC Handle: {sc_handle}, Role removed: {role_removed}")
        else:
            embed = discord.Embed(
                title="❌ Database Error",
                description="Failed to remove verification from database. Please contact an administrator.",
                color=discord.Color.red()
            )
            logger.error(f"Failed to remove user {user_id} from database")
        
        try:
            await interaction.followup.send(embed=embed, ephemeral=True)
        except discord.NotFound:
            logger.warning(f"Interaction expired for unverify command from {interaction.user}, but database cleanup completed: {success}")
        except Exception as send_error:
            logger.warning(f"Could not send response for unverify command from {interaction.user}: {send_error}, but database cleanup completed: {success}")
        
    except discord.NotFound:
        # Interaction expired - still try to clean database if possible
        logger.warning(f"Interaction expired for unverify command from {interaction.user}")
        try:
            user_data = db.get_verified_user(user_id)
            if user_data:
                db.complete_user_removal(user_id)
                logger.info(f"Emergency database cleanup completed for expired unverify from user {user_id}")
        except Exception as cleanup_error:
            logger.error(f"Failed emergency cleanup for user {user_id}: {cleanup_error}")
            
    except Exception as e:
        logger.error(f"Unexpected error in unverify command for user {user_id}: {str(e)}")
        try:
            embed = discord.Embed(
                title="❌ Unexpected Error",
                description="An unexpected error occurred. Your verification may have been removed from the database.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except:
            pass

@bot.tree.command(name="status", description="Check your current verification status")
async def slash_status(interaction: discord.Interaction):
    """Slash command version of status"""
    try:
        await interaction.response.defer(ephemeral=True)
        
        # Check if user is already verified first
        user_data = db.get_verified_user(interaction.user.id)
        guild_org = get_guild_organization(interaction.guild.id)
        guild_role = get_guild_verified_role(interaction.guild.id)
        role = discord.utils.get(interaction.guild.roles, name=guild_role)
        has_role = role and role in interaction.user.roles
        
        # If user is fully verified, show their status
        if user_data and has_role:
            embed = discord.Embed(
                title="✅ Verification Status",
                description="You are currently verified!",
                color=discord.Color.green()
            )
            embed.add_field(name="Star Citizen Handle", value=f"`{user_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{user_data['organization']}`", inline=True)
            embed.add_field(name="Verified Since", value=f"<t:{int(user_data['verified_at'].timestamp())}:F>", inline=False)
            embed.add_field(name="Role Status", value=f"✅ {guild_role}", inline=True)
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Check for verification code without loading other data first
        code_data = db.get_verification_code(interaction.user.id)
        
        if not code_data and not user_data:
            # No verification code and not verified - guide to verification panel
            embed = discord.Embed(
                title="❌ Not Verified",
                description=f"You are not verified for **{guild_org}**",
                color=discord.Color.red()
            )
            embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
            embed.add_field(name="Target Role", value=f"`{guild_role}`", inline=True)
            embed.add_field(
                name="🚀 Get Started",
                value="Use the verification panel below to begin your verification process.",
                inline=False
            )
            
            # Add verification panel
            view = VerificationView()
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            return
        
        # Handle remaining cases after early returns
        if user_data and not has_role:
            # User is in database but missing role
            embed = discord.Embed(
                title="⚠️ Verification Issue",
                description="You are verified in the database but missing the required role.",
                color=discord.Color.orange()
            )
            embed.add_field(name="Star Citizen Handle", value=f"`{user_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{user_data['organization']}`", inline=True)
            embed.add_field(name="Verified Since", value=f"<t:{int(user_data['verified_at'].timestamp())}:F>", inline=False)
            embed.add_field(name="Role Status", value=f"⚠️ Missing role: {guild_role}", inline=True)
            embed.add_field(
                name="Action Required",
                value="Contact an administrator to get the verified role assigned.",
                inline=False
            )
                
        elif code_data:
            # User has pending verification code
            from datetime import datetime
            created_at = datetime.fromisoformat(code_data['created_at'].replace('Z', '+00:00'))
            expires_at = datetime.fromisoformat(code_data['expires_at'].replace('Z', '+00:00'))
            
            embed = discord.Embed(
                title="🔄 Verification In Progress",
                description=f"You have a pending verification for **{guild_org}**",
                color=discord.Color.orange()
            )
            embed.add_field(name="SC Handle", value=f"`{code_data['sc_handle']}`", inline=True)
            embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
            embed.add_field(name="Code Status", value=f"Generated: <t:{int(created_at.timestamp())}:R>\nExpires: <t:{int(expires_at.timestamp())}:R>", inline=False)
            
            # Check if user mistakenly has role without being verified
            if has_role:
                embed.add_field(
                    name="⚠️ Role Issue",
                    value=f"You have the {guild_role} role but aren't verified. Complete verification or contact admin.",
                    inline=False
                )
            
            embed.add_field(
                name="Next Steps",
                value=f"1. Add your verification code to your SC profile bio/signature\n2. Use `/complete_verification {code_data['sc_handle']}` to finish\n3. Or use `/check_code` to see your code again",
                inline=False
            )
            
        else:
            # User is not verified and has no pending code
            embed = discord.Embed(
                title="❌ Not Verified",
                description=f"You are not verified for **{guild_org}**",
                color=discord.Color.red()
            )
            embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
            embed.add_field(name="Target Role", value=f"`{guild_role}`", inline=True)
            
            # Check if user mistakenly has role without being verified
            if has_role:
                embed.add_field(
                    name="⚠️ Role Issue",
                    value=f"You have the {guild_role} role but aren't verified. This will be corrected - please verify properly.",
                    inline=False
                )
                embed.color = discord.Color.orange()
                embed.title = "⚠️ Unverified (Role Inconsistency)"
            
            embed.add_field(
                name="How to Verify",
                value="1. Use `/generate_code <your_sc_handle>` to start\n2. Add the code to your SC profile bio/signature\n3. Use `/complete_verification <your_sc_handle>` to finish",
                inline=False
            )
        
        await interaction.followup.send(embed=embed, ephemeral=True)
        
    except discord.NotFound:
        logger.warning(f"Interaction expired for status command from {interaction.user}")
    except Exception as e:
        logger.error(f"Error in status command for {interaction.user}: {str(e)}")
        try:
            embed = discord.Embed(
                title="❌ Error",
                description="An error occurred while checking your status. Please try again.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except:
            pass

@bot.tree.command(name="setup", description="Setup the server with required roles (Admin only)")
@app_commands.default_permissions(administrator=True)
async def slash_setup(interaction: discord.Interaction):
    """Slash command version of setup"""
    await interaction.response.defer()
    
    try:
        # Get guild-specific role name
        guild_role = get_guild_verified_role(interaction.guild.id)
        
        # Check if verified role exists
        role = discord.utils.get(interaction.guild.roles, name=guild_role)
        
        if role:
            embed = discord.Embed(
                title="✅ Setup Complete",
                description=f"The '{guild_role}' role already exists.",
                color=discord.Color.green()
            )
        else:
            # Create the verified role
            role = await interaction.guild.create_role(
                name=guild_role,
                color=discord.Color.green(),
                reason="Created by Star Citizen verification bot"
            )
            embed = discord.Embed(
                title="✅ Setup Complete",
                description=f"Created the '{guild_role}' role successfully.",
                color=discord.Color.green()
            )
        
        embed.add_field(
            name="Next Steps",
            value="1. Set your organization with `/setorg <org_name>`\n2. Users can now verify with `/generate_code <sc_handle>` then `/complete_verification <sc_handle>`",
            inline=False
        )
        
    except discord.Forbidden:
        embed = discord.Embed(
            title="❌ Permission Error",
            description="I don't have permission to create roles. Please ensure I have 'Manage Roles' permission.",
            color=discord.Color.red()
        )
    except Exception as e:
        embed = discord.Embed(
            title="❌ Setup Error",
            description=f"An error occurred during setup: {str(e)}",
            color=discord.Color.red()
        )
    
    await interaction.followup.send(embed=embed)

@bot.tree.command(name="setorg", description="Set the Star Citizen organization (Admin only)")
@app_commands.describe(org_name="Name of the Star Citizen organization")
@app_commands.default_permissions(administrator=True)
async def slash_setorg(interaction: discord.Interaction, org_name: str):
    """Slash command version of setorg"""
    await interaction.response.defer()
    
    org_name = org_name.strip()
    
    # Save to guild configuration database
    success = guild_config_db.set_organization(interaction.guild.id, org_name)
    
    if success:
        # Update the config for current session
        config.SC_ORGANIZATION = org_name
        
        embed = discord.Embed(
            title="✅ Organization Set",
            description=f"Star Citizen organization has been set to: `{org_name}`\n\n💾 This setting will persist across bot restarts.",
            color=discord.Color.green()
        )
        embed.add_field(
            name="Next Steps",
            value="Users can now verify their membership using:\n1. `/generate_code <sc_handle>` to get a verification code\n2. Add the code to their SC profile bio/signature\n3. `/complete_verification <sc_handle>` to finish verification",
            inline=False
        )
        
        logger.info(f"Organization set to {org_name} by {interaction.user}")
        await interaction.followup.send(embed=embed)
    else:
        embed = discord.Embed(
            title="❌ Error",
            description="Failed to save organization setting. Please try again.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed)

@bot.tree.command(name="setrole", description="Set the verified role name (Admin only)")
@app_commands.describe(role_name="Name of the role to assign to verified users")
@app_commands.default_permissions(administrator=True)
async def slash_setrole(interaction: discord.Interaction, role_name: str):
    """Slash command version of setrole"""
    await interaction.response.defer()
    
    role_name = role_name.strip()
    
    # Save to guild configuration database
    success = guild_config_db.set_verified_role(interaction.guild.id, role_name)
    
    if success:
        # Update the config for current session
        config.VERIFIED_ROLE_NAME = role_name
        
        embed = discord.Embed(
            title="✅ Verified Role Set",
            description=f"Verified role has been set to: `{role_name}`\n\n💾 This setting will persist across bot restarts.",
            color=discord.Color.green()
        )
        embed.add_field(name="Note", value="Make sure this role exists on your server or run `/setup` to create it.", inline=False)
        
        logger.info(f"Verified role set to {role_name} by {interaction.user}")
        await interaction.followup.send(embed=embed)
    else:
        embed = discord.Embed(
            title="❌ Error",
            description="Failed to save verified role setting. Please try again.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed)

@bot.tree.command(name="listverified", description="List all verified users (Admin only)")
@app_commands.default_permissions(administrator=True)
async def slash_listverified(interaction: discord.Interaction):
    """Slash command version of listverified"""
    await interaction.response.defer()
    
    verified_users = db.get_all_verified_users()
    
    if not verified_users:
        embed = discord.Embed(
            title="📋 Verified Users",
            description="No verified users found.",
            color=discord.Color.blue()
        )
        await interaction.followup.send(embed=embed)
        return

    embed = discord.Embed(
        title="📋 Verified Users",
        description=f"Total verified users: {len(verified_users)}",
        color=discord.Color.blue()
    )

    for i, user_data in enumerate(verified_users[:10]):  # Limit to first 10 users
        try:
            discord_user = bot.get_user(user_data['discord_id'])
            username = discord_user.display_name if discord_user else f"User ID: {user_data['discord_id']}"
            embed.add_field(
                name=f"{i+1}. {username}",
                value=f"SC Handle: `{user_data['sc_handle']}`\nVerified: <t:{int(user_data['verified_at'].timestamp())}:R>",
                inline=False
            )
        except Exception:
            continue

    if len(verified_users) > 10:
        embed.set_footer(text=f"Showing first 10 of {len(verified_users)} verified users")

    await interaction.followup.send(embed=embed)

@bot.tree.command(name="wipe_verifications", description="Wipe all verifications from database (Admin only - DANGER)")
@app_commands.default_permissions(administrator=True)
async def slash_wipe_verifications(interaction: discord.Interaction):
    """Admin command to wipe all verifications with confirmation"""
    await interaction.response.defer(ephemeral=True)
    
    # Get current verification count
    all_users = db.get_all_verified_users()
    verification_count = len(all_users)
    
    if verification_count == 0:
        embed = discord.Embed(
            title="🗑️ No Verifications Found",
            description="There are no verifications in the database to wipe.",
            color=discord.Color.orange()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return
    
    # Create warning embed
    embed = discord.Embed(
        title="⚠️ DANGER: Wipe All Verifications",
        description=f"**This action will permanently delete ALL {verification_count} verifications from the database.**",
        color=discord.Color.red()
    )
    
    embed.add_field(
        name="⚠️ Warning",
        value="• This action is **IRREVERSIBLE**\n• All verified users will lose their status\n• All verification codes will be deleted\n• Users will need to re-verify from scratch",
        inline=False
    )
    
    embed.add_field(
        name="📊 Current Data",
        value=f"• **{verification_count}** verified users\n• All verification codes\n• All verification history",
        inline=False
    )
    
    embed.set_footer(text="Only proceed if you are absolutely certain you want to delete all data")
    
    # Create confirmation view
    view = WipeConfirmationView()
    await interaction.followup.send(embed=embed, view=view, ephemeral=True)

@bot.tree.command(name="botinfo", description="Display bot information and configuration")
async def slash_botinfo(interaction: discord.Interaction):
    """Slash command version of botinfo"""
    await interaction.response.defer()
    
    # Get guild-specific settings
    guild_org = get_guild_organization(interaction.guild.id)
    guild_role = get_guild_verified_role(interaction.guild.id)
    
    # Check if verified role exists
    role_exists = discord.utils.get(interaction.guild.roles, name=guild_role) is not None
    
    embed = discord.Embed(
        title="🤖 Star Citizen Verification Bot",
        description="Bot for verifying Star Citizen organization membership",
        color=discord.Color.blue()
    )
    embed.add_field(name="Organization", value=f"`{guild_org}`", inline=True)
    embed.add_field(name="Verified Role", value=f"`{guild_role}` {'✅' if role_exists else '❌'}", inline=True)
    embed.add_field(name="Total Verified", value=f"`{len(db.get_all_verified_users())}`", inline=True)
    
    embed.add_field(
        name="Slash Commands",
        value="• `/verify <handle>` - Verify organization membership\n• `/unverify` - Remove verification\n• `/status` - Check verification status\n• `/setup` - Setup server (Admin)\n• `/setorg <name>` - Set organization (Admin)\n• `/setrole <name>` - Set verified role (Admin)",
        inline=False
    )
    
    if not role_exists:
        embed.add_field(
            name="⚠️ Setup Required",
            value="Run `/setup` to create the verified role.",
            inline=False
        )
    
    if interaction.user.guild_permissions.administrator:
        embed.add_field(
            name="Admin Commands",
            value="• `/setorg <org>` - Set organization\n• `/setrole <role>` - Set verified role\n• `/listverified` - List verified users",
            inline=False
        )

    await interaction.followup.send(embed=embed)

@bot.tree.command(name="help", description="Display help information for commands")
@app_commands.describe(command_name="Specific command to get help for (optional)")
async def slash_help(interaction: discord.Interaction, command_name: str = ""):
    """Slash command version of help"""
    await interaction.response.defer(ephemeral=True)
    
    if not command_name:
        embed = discord.Embed(
            title="🤖 Star Citizen Verification Bot - Help",
            description="Available slash commands:",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="🔍 User Commands",
            value="• `/generate_code <handle>` - Generate verification code\n• `/complete_verification <handle>` - Complete profile verification\n• `/check_code` - Check code status\n• `/verify <handle>` - Quick verify (legacy)\n• `/unverify` - Remove verification\n• `/status` - Check verification status\n• `/botinfo` - View bot information",
            inline=False
        )
        
        if interaction.user.guild_permissions.administrator:
            embed.add_field(
                name="⚙️ Admin Commands",
                value="• `/setup` - Setup server roles\n• `/setorg <name>` - Set organization\n• `/setrole <name>` - Set verified role\n• `/listverified` - List verified users",
                inline=False
            )
        
        embed.add_field(
            name="🚀 New Verification Process",
            value="1. Admin runs `/setup` to create roles\n2. Admin runs `/setorg <organization_name>`\n3. Users run `/generate_code <sc_handle>` to get a verification code\n4. Users add the code to their Star Citizen profile biography\n5. Users run `/complete_verification <sc_handle>` to finish",
            inline=False
        )
        
    else:
        # Detailed help for specific commands
        command_help = {
            "verify": {
                "title": "Verify Command",
                "usage": "`/verify <your_sc_handle>`",
                "description": "Verifies that your Star Citizen handle is a member of the configured organization.",
                "example": "`/verify JohnDoe123`"
            },
            "setup": {
                "title": "Setup Command (Admin Only)",
                "usage": "`/setup`",
                "description": "Creates the verified role on the server. Required before users can be verified.",
                "example": "`/setup`"
            },
            "setorg": {
                "title": "Set Organization Command (Admin Only)",
                "usage": "`/setorg <organization_name>`",
                "description": "Sets the Star Citizen organization to verify against.",
                "example": "`/setorg Test Squadron`"
            }
        }
        
        if command_name.lower() in command_help:
            help_info = command_help[command_name.lower()]
            embed = discord.Embed(
                title=f"📖 {help_info['title']}",
                description=help_info['description'],
                color=discord.Color.blue()
            )
            embed.add_field(name="Usage", value=help_info['usage'], inline=False)
            embed.add_field(name="Example", value=help_info['example'], inline=False)
        else:
            embed = discord.Embed(
                title="❌ Command Not Found",
                description=f"No help available for command `{command_name}`.\nUse `/help` to see all available commands.",
                color=discord.Color.red()
            )
    
    await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="generate_code", description="Generate a verification code to add to your Star Citizen profile")
@app_commands.describe(sc_handle="Your Star Citizen handle")
async def slash_generate_code(interaction: discord.Interaction, sc_handle: str):
    """Generate a unique verification code for profile verification"""
    await interaction.response.defer(ephemeral=True)
    
    # Check if user is already verified
    existing_user = db.get_verified_user(interaction.user.id)
    if existing_user:
        embed = discord.Embed(
            title="⚠️ Already Verified",
            description=f"You are already verified with handle `{existing_user['sc_handle']}`.\nUse `/unverify` first if you want to change your handle.",
            color=discord.Color.orange()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    # Check if SC handle is already used by someone else
    existing_handle = db.get_verified_user_by_handle(sc_handle)
    if existing_handle:
        embed = discord.Embed(
            title="❌ Handle Already Used",
            description=f"The handle `{sc_handle}` is already verified by another user.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    # Check if user has an existing verification code and offer to replace it
    user_id = interaction.user.id
    existing_code = db.get_verification_code(user_id)
    if existing_code:
        # User has an existing code - we'll replace it with a new one
        logger.info(f"User {user_id} has existing code for handle {existing_code['sc_handle']}, generating new code for {sc_handle}")
    
    # Generate a globally unique verification code with retry logic for this specific user
    verification_code = None
    max_attempts = 10
    user_id = interaction.user.id
    
    for attempt in range(max_attempts):
        candidate_code = ''.join(random.choices(string.digits, k=10))
        success = db.create_verification_code(user_id, sc_handle, candidate_code)
        
        if success:
            verification_code = candidate_code
            logger.info(f"Generated unique verification code {candidate_code} for user {user_id} on attempt {attempt + 1}")
            break
        else:
            logger.warning(f"Code generation attempt {attempt + 1} failed for user {user_id} - code {candidate_code} already exists")
    
    if not verification_code:
        embed = discord.Embed(
            title="❌ Error",
            description="Failed to generate unique verification code after multiple attempts. Please try again in a moment.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    # Get the profile URL
    profile_url = await verifier.get_citizen_profile_url(sc_handle)
    
    embed = discord.Embed(
        title="🔢 Verification Code Generated",
        description=f"Your unique verification code for handle `{sc_handle}` is:",
        color=discord.Color.blue()
    )
    
    embed.add_field(
        name="📋 Your Verification Code",
        value=f"```{verification_code}```",
        inline=False
    )
    
    embed.add_field(
        name="📝 Instructions",
        value=f"1. Go to your Star Citizen profile: [Click Here]({profile_url})\n"
              f"2. Edit your profile and add the code `{verification_code}` to your **short bio** or **signature**\n"
              f"3. Save your profile changes\n"
              f"4. Return here and use `/complete_verification {sc_handle}` to finish",
        inline=False
    )
    
    embed.add_field(
        name="⏰ Important",
        value="• This code expires in 24 hours\n• Add the code to your short bio or signature section\n• The code must be visible in your public profile",
        inline=False
    )
    
    embed.set_footer(text="Keep this code private - only share it in your SC profile bio")
    
    await interaction.followup.send(embed=embed, ephemeral=True)
    
    logger.info(f"Generated verification code for {interaction.user} ({interaction.user.id}) with SC handle {sc_handle}")

@bot.tree.command(name="complete_verification", description="Complete verification after adding code to your Star Citizen profile")
@app_commands.describe(sc_handle="Your Star Citizen handle (must match the one used when generating the code)")
async def slash_complete_verification(interaction: discord.Interaction, sc_handle: str):
    """Complete the verification process by checking the profile biography"""
    await interaction.response.defer()
    
    # Check if user has their specific pending verification code
    user_id = interaction.user.id
    code_data = db.get_verification_code(user_id)
    if not code_data:
        embed = discord.Embed(
            title="❌ No Pending Verification",
            description="You don't have a pending verification code.\nUse `/generate_code <sc_handle>` first to create one.",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    # Validate that the provided handle matches the one used to generate the code
    stored_handle = code_data['sc_handle']
    if sc_handle.lower() != stored_handle.lower():
        embed = discord.Embed(
            title="❌ Handle Mismatch",
            description=f"The handle `{sc_handle}` doesn't match the handle used to generate your verification code (`{stored_handle}`).\n\nPlease use the same handle or generate a new code with `/generate_code {sc_handle}`",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    # Get the user's specific verification code
    verification_code = code_data['verification_code']
    
    # Create processing message
    processing_embed = discord.Embed(
        title="🔍 Checking Profile...",
        description=f"Verifying that `{verification_code}` is in your Star Citizen profile biography...",
        color=discord.Color.blue()
    )
    message = await interaction.followup.send(embed=processing_embed)

    try:
        # Check if verification code is in the profile biography
        profile_has_code = await verifier.check_profile_biography(sc_handle, verification_code)
        
        if not profile_has_code:
            fail_embed = discord.Embed(
                title="❌ Code Not Found in Profile",
                description=f"The verification code `{verification_code}` was not found in your Star Citizen profile short bio or signature.",
                color=discord.Color.red()
            )
            
            profile_url = await verifier.get_citizen_profile_url(sc_handle)
            fail_embed.add_field(
                name="📝 Next Steps",
                value=f"1. Go to [your profile]({profile_url})\n"
                      f"2. Edit your profile and add `{verification_code}` to your **short bio** or **signature**\n"
                      f"3. Save changes and try again\n"
                      f"4. Make sure the code is visible in your public profile",
                inline=False
            )
            
            await message.edit(embed=fail_embed)
            return

        # Check organization membership
        guild_org = get_guild_organization(interaction.guild.id)
        processing_embed.title = "🔍 Checking Organization Membership..."
        processing_embed.description = f"Verifying that `{sc_handle}` is a member of {guild_org}..."
        await message.edit(embed=processing_embed)
        
        is_member = await verifier.verify_membership(sc_handle, guild_org)
        
        if not is_member:
            fail_embed = discord.Embed(
                title="❌ Organization Verification Failed",
                description=f"Handle `{sc_handle}` was not found in the {guild_org} organization.\n\nPlease check:\n• Your organization membership status\n• Organization name is correct",
                color=discord.Color.red()
            )
            await message.edit(embed=fail_embed)
            return

        # Both checks passed - complete verification
        processing_embed.title = "✅ Completing Verification..."
        processing_embed.description = "Adding you to verified users and assigning role..."
        await message.edit(embed=processing_embed)
        
        # Mark verification code as used
        db.mark_verification_code_used(interaction.user.id)
        
        # Store verification in database
        db.add_verified_user(interaction.user.id, sc_handle, guild_org)
        
        # Try to add verified role
        guild_role = get_guild_verified_role(interaction.guild.id)
        role = discord.utils.get(interaction.guild.roles, name=guild_role)
        if role:
            try:
                await interaction.user.add_roles(role)
                success_embed = discord.Embed(
                    title="✅ Verification Complete!",
                    description=f"Welcome, {sc_handle}! You have been successfully verified as a member of {guild_org}.",
                    color=discord.Color.green()
                )
                success_embed.add_field(name="Role Assigned", value=f"@{guild_role}", inline=False)
                success_embed.add_field(name="✨ Profile Verified", value="Your Star Citizen profile ownership has been confirmed", inline=False)
                logger.info(f"Successfully verified {interaction.user} ({interaction.user.id}) with SC handle {sc_handle}")
            except discord.Forbidden:
                success_embed = discord.Embed(
                    title="⚠️ Verification Complete (Role Assignment Failed)",
                    description=f"Welcome, {sc_handle}! You have been verified as a member of {guild_org}.\n\n⚠️ I don't have permission to assign the `{guild_role}` role. Please contact an administrator.",
                    color=discord.Color.orange()
                )
                success_embed.add_field(name="Required Permission", value="The bot needs 'Manage Roles' permission to assign roles automatically.", inline=False)
                success_embed.add_field(name="✨ Profile Verified", value="Your Star Citizen profile ownership has been confirmed", inline=False)
                logger.warning(f"Missing permission to assign role to {interaction.user} ({interaction.user.id})")
            except Exception as e:
                success_embed = discord.Embed(
                    title="⚠️ Verification Complete (Role Assignment Error)",
                    description=f"Welcome, {sc_handle}! You have been verified as a member of {guild_org}.\n\n⚠️ An error occurred while assigning the role.",
                    color=discord.Color.orange()
                )
                success_embed.add_field(name="✨ Profile Verified", value="Your Star Citizen profile ownership has been confirmed", inline=False)
                logger.error(f"Error assigning role to {interaction.user} ({interaction.user.id}): {str(e)}")
        else:
            success_embed = discord.Embed(
                title="⚠️ Verification Complete (Role Not Found)",
                description=f"Welcome, {sc_handle}! You have been verified as a member of {guild_org}.\n\n⚠️ The role `{guild_role}` doesn't exist on this server.",
                color=discord.Color.orange()
            )
            success_embed.add_field(name="Setup Required", value="Run `/setup` to create the verified role.", inline=False)
            success_embed.add_field(name="✨ Profile Verified", value="Your Star Citizen profile ownership has been confirmed", inline=False)
            logger.warning(f"Verified role '{guild_role}' not found in guild {interaction.guild.id}")

        await message.edit(embed=success_embed)
        
        # Log verification to the specified channel
        await log_verification_to_channel(interaction.user, sc_handle, guild_org)

    except Exception as e:
        error_embed = discord.Embed(
            title="🚫 Verification Error",
            description="An error occurred during verification. Please try again later or contact an administrator.",
            color=discord.Color.red()
        )
        error_embed.add_field(name="Error Details", value=f"```{str(e)[:1000]}```", inline=False)
        
        logger.error(f"Verification error for {interaction.user} ({interaction.user.id}): {str(e)}")
        await message.edit(embed=error_embed)

@bot.tree.command(name="check_code", description="Check your current verification code status")
async def slash_check_code(interaction: discord.Interaction):
    """Check the user's current verification code status"""
    user_id = interaction.user.id
    
    try:
        await interaction.response.defer(ephemeral=True)
        
        # Check if user has a verification code first
        code_data = db.get_verification_code(user_id)
        
        if not code_data:
            # No code exists - guide user to verification panel
            guild_org = get_guild_organization(interaction.guild.id)
            
            embed = discord.Embed(
                title="❌ No Verification Code Found",
                description="You haven't generated a verification code yet.",
                color=discord.Color.red()
            )
            
            embed.add_field(
                name="🎯 Target Organization",
                value=f"`{guild_org}`",
                inline=False
            )
            
            embed.add_field(
                name="🚀 Get Started",
                value="Use the verification panel below to begin your verification process.",
                inline=False
            )
            
            # Add verification panel
            view = VerificationView()
            try:
                await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            except:
                pass
            return
        
        # Code exists - get additional state information
        verification_state = db.get_user_verification_state(user_id)
        guild_org = get_guild_organization(interaction.guild.id)
        guild_role = get_guild_verified_role(interaction.guild.id)
        
        from datetime import datetime
        created_at = datetime.fromisoformat(code_data['created_at'].replace('Z', '+00:00'))
        expires_at = datetime.fromisoformat(code_data['expires_at'].replace('Z', '+00:00'))
        
        embed = discord.Embed(
            title="🔢 Active Verification Code",
            description=f"You have an active verification code for handle `{code_data['sc_handle']}`",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="📋 Your Latest Code",
            value=f"```{code_data['verification_code']}```",
            inline=False
        )
        
        embed.add_field(
            name="🎯 Target Organization",
            value=f"`{guild_org}`",
            inline=True
        )
        
        embed.add_field(
            name="🎭 Role Reward", 
            value=f"`{guild_role}`",
            inline=True
        )
        
        embed.add_field(
            name="⏰ Timing",
            value=f"Created: <t:{int(created_at.timestamp())}:R>\nExpires: <t:{int(expires_at.timestamp())}:R>",
            inline=False
        )
        
        if verification_state:
            current_step = verification_state.get('current_step', 'unknown')
            attempts_count = verification_state.get('attempts_count', 0)
            max_attempts = verification_state.get('max_attempts', 3)
            
            step_display = {
                'not_started': '📋 Not Started',
                'code_generated': '🔑 Code Generated',
                'code_placed': '📝 Code Placed in Profile',
                'verification_complete': '✅ Complete'
            }.get(current_step, f'❓ {current_step}')
            
            embed.add_field(name="Progress", value=step_display, inline=True)
            embed.add_field(name="Attempts", value=f"{attempts_count}/{max_attempts}", inline=True)
        
        profile_url = await verifier.get_citizen_profile_url(code_data['sc_handle'])
        embed.add_field(
            name="📝 Next Steps",
            value=f"1. Add the code above to your [Star Citizen profile]({profile_url}) **short bio** or **signature**\n2. Click the button below to complete verification",
            inline=False
        )
        
        # Add complete verification button
        view = CompleteVerificationView(code_data['sc_handle'])
        try:
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        except discord.NotFound:
            logger.warning(f"Interaction expired for check_code command from {interaction.user}")
        except Exception as send_error:
            logger.warning(f"Could not send response for check_code command from {interaction.user}: {send_error}")
        
    except discord.NotFound:
        logger.warning(f"Interaction expired for check_code command from {interaction.user}")
    except Exception as e:
        logger.error(f"Unexpected error in check_code command for user {user_id}: {str(e)}")
        try:
            embed = discord.Embed(
                title="❌ Unexpected Error",
                description="An error occurred while checking your verification code status.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
        except:
            pass

# Modal for verification panel
class VerificationModal(discord.ui.Modal, title='Star Citizen Verification'):
    def __init__(self):
        super().__init__()

    sc_handle = discord.ui.TextInput(
        label='Star Citizen Handle',
        placeholder='Enter your Star Citizen username...',
        required=True,
        max_length=50
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        
        # Check if SC handle is already used by someone else
        existing_handle = db.get_verified_user_by_handle(self.sc_handle.value)
        if existing_handle:
            embed = discord.Embed(
                title="❌ Handle Already Used",
                description=f"The handle `{self.sc_handle.value}` is already verified by another user.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return

        # Fetch Star Citizen profile information for confirmation
        await self.fetch_and_confirm_profile(interaction, self.sc_handle.value)

    def _normalize_rsi_url(self, url: str) -> str:
        """Normalize RSI URLs to ensure they're absolute and properly formatted"""
        if not url:
            return None
        
        # Handle protocol-relative URLs
        if url.startswith('//'):
            return f"https:{url}"
        
        # Handle relative URLs
        if url.startswith('/'):
            return f"https://robertsspaceindustries.com{url}"
        
        # Return absolute URLs as-is
        return url

    def _format_enlisted_date(self, date_str: str) -> str:
        """Format enlisted date to a consistent format"""
        try:
            from datetime import datetime
            
            # Common month abbreviations mapping
            month_mapping = {
                'jan': 'January', 'feb': 'February', 'mar': 'March', 'apr': 'April',
                'may': 'May', 'jun': 'June', 'jul': 'July', 'aug': 'August',
                'sep': 'September', 'oct': 'October', 'nov': 'November', 'dec': 'December'
            }
            
            # Clean the date string
            date_str = date_str.strip().replace(',', '')
            
            # Try to parse and reformat
            for abbrev, full_name in month_mapping.items():
                if abbrev in date_str.lower():
                    # Replace abbreviated month with full name
                    formatted = re.sub(abbrev, full_name, date_str, flags=re.IGNORECASE)
                    # Ensure proper format: Month Day, Year
                    parts = formatted.split()
                    if len(parts) >= 3:
                        month = parts[0]
                        day = parts[1].replace(',', '')
                        year = parts[2]
                        return f"{month} {day}, {year}"
                    break
            
            # If no abbreviation found, return as-is but ensure comma format
            if ',' not in date_str and len(date_str.split()) == 3:
                parts = date_str.split()
                return f"{parts[0]} {parts[1]}, {parts[2]}"
            
            return date_str
            
        except Exception:
            return date_str

    async def fetch_and_confirm_profile(self, interaction: discord.Interaction, sc_handle: str):
        # Create loading message
        loading_embed = discord.Embed(
            title="🔍 Fetching Profile Information...",
            description=f"Looking up Star Citizen profile for **{sc_handle}**...",
            color=discord.Color.blue()
        )
        loading_message = await interaction.followup.send(embed=loading_embed, ephemeral=True)
        
        try:
            # Get profile URL and fetch page content
            profile_url = f"https://robertsspaceindustries.com/citizens/{sc_handle}"
            
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: verifier.session.get(profile_url, timeout=10)
            )
            
            if response.status_code != 200:
                error_embed = discord.Embed(
                    title="❌ Profile Not Found",
                    description=f"Could not find a Star Citizen profile for handle `{sc_handle}`.\n\nPlease check your handle spelling and try again.",
                    color=discord.Color.red()
                )
                await loading_message.edit(embed=error_embed)
                return
            
            # Parse profile information
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract profile information
            profile_info = {}
            
            # Try to find username/moniker
            username_element = soup.find('div', class_='entry') or soup.find('h1') or soup.find('span', class_='entry')
            if username_element:
                profile_info['username'] = username_element.get_text(strip=True)
            else:
                profile_info['username'] = sc_handle
            
            # Try to find RSI avatar - multiple approaches for better detection
            profile_info['profile_picture'] = None
            
            # Method 1: Look for Star Citizen specific profile image elements
            avatar_selectors = [
                '.profile .thumb img',  # Main profile thumbnail
                '.profile-content .thumb img',  # Profile content area
                '.citizen-record .thumb img',  # Citizen record section
                '.profile-card img',  # Profile card image
                'img.thumb',  # General thumbnail class
                '.avatar img',  # Avatar container
                'img[alt*="avatar"]',  # Alt text containing avatar
                'img[alt*="profile"]',  # Alt text containing profile
                'img[src*="rsi/static/images/avatars"]',  # RSI avatar path
                'img[src*="/avatars/"]',  # Avatar directory
                'img[src*="citizen"]',  # Citizen in URL
                'img[src*="thumb"]',  # Thumbnail in URL
            ]
            
            for selector in avatar_selectors:
                try:
                    element = soup.select_one(selector)
                    if element and element.get('src'):
                        pic_src = element.get('src')
                        if pic_src:
                            # More permissive check for any profile-related image
                            normalized_url = self._normalize_rsi_url(pic_src)
                            if normalized_url:
                                profile_info['profile_picture'] = normalized_url
                                logger.info(f"Found profile picture using selector '{selector}': {normalized_url}")
                                break
                except Exception as e:
                    logger.debug(f"Selector '{selector}' failed: {str(e)}")
                    continue
            
            # Method 2: Look for background image avatars in divs
            if not profile_info['profile_picture']:
                div_selectors = [
                    '.thumb',
                    '.avatar',
                    '.profile-avatar',
                    '.citizen-avatar'
                ]
                
                for selector in div_selectors:
                    elements = soup.find_all('div', class_=selector) if selector.startswith('.') else soup.find_all('div', id=selector.replace('#', ''))
                    for element in elements:
                        style = element.get('style', '')
                        if style:
                            pic_match = re.search(r'background-image:\s*url\(["\']?([^"\']+)["\']?\)', style)
                            if pic_match:
                                pic_src = pic_match.group(1)
                                if 'avatar' in pic_src.lower() or 'citizen' in pic_src.lower():
                                    profile_info['profile_picture'] = self._normalize_rsi_url(pic_src)
                                    break
                    if profile_info['profile_picture']:
                        break
            
            # Method 3: Enhanced fallback - look for any Star Citizen profile images
            if not profile_info['profile_picture']:
                all_images = soup.find_all('img')
                logger.info(f"Checking {len(all_images)} images for profile picture")
                
                for img in all_images:
                    src = img.get('src', '') or ''
                    alt = img.get('alt', '') or ''
                    class_name = ' '.join(img.get('class', []))
                    
                    # Log each image for debugging
                    logger.debug(f"Image: src='{src}', alt='{alt}', class='{class_name}'")
                    
                    # Check various indicators that this might be a profile image
                    profile_indicators = [
                        'avatar', 'profile', 'citizen', 'thumb', 'portrait',
                        'character', 'player', 'user', 'member'
                    ]
                    
                    # Check src URL
                    if any(indicator in src.lower() for indicator in profile_indicators):
                        normalized_url = self._normalize_rsi_url(src)
                        if normalized_url:
                            profile_info['profile_picture'] = normalized_url
                            logger.info(f"Found profile picture via src keyword: {normalized_url}")
                            break
                    
                    # Check alt text
                    elif any(indicator in alt.lower() for indicator in profile_indicators):
                        normalized_url = self._normalize_rsi_url(src)
                        if normalized_url:
                            profile_info['profile_picture'] = normalized_url
                            logger.info(f"Found profile picture via alt text: {normalized_url}")
                            break
                    
                    # Check class names
                    elif any(indicator in class_name.lower() for indicator in profile_indicators):
                        normalized_url = self._normalize_rsi_url(src)
                        if normalized_url:
                            profile_info['profile_picture'] = normalized_url
                            logger.info(f"Found profile picture via class: {normalized_url}")
                            break
            
            # Method 4: Last resort - take the first reasonably sized image
            if not profile_info['profile_picture']:
                for img in soup.find_all('img'):
                    src = img.get('src', '')
                    if src and not any(exclude in src.lower() for exclude in ['icon', 'logo', 'banner', 'background']):
                        normalized_url = self._normalize_rsi_url(src)
                        if normalized_url:
                            profile_info['profile_picture'] = normalized_url
                            logger.info(f"Using fallback profile picture: {normalized_url}")
                            break
            
            # Try to find enlisted date with improved extraction
            profile_info['enlisted'] = "Date not found"
            
            # Look for enlisted date in various formats and locations
            enlisted_patterns = [
                r'enlisted[:\s]+(\w+\s+\d{1,2},?\s+\d{4})',  # "Enlisted: Apr 15, 2023"
                r'joined[:\s]+(\w+\s+\d{1,2},?\s+\d{4})',    # "Joined: Apr 15, 2023"
                r'member since[:\s]+(\w+\s+\d{1,2},?\s+\d{4})', # "Member since: Apr 15, 2023"
                r'(\w+\s+\d{1,2},?\s+\d{4})',                # Just the date format
            ]
            
            # Search in all text content
            page_text = soup.get_text().lower()
            for pattern in enlisted_patterns:
                matches = re.finditer(pattern, page_text, re.IGNORECASE)
                for match in matches:
                    date_str = match.group(1)
                    # Validate it looks like a reasonable date
                    if any(month in date_str.lower() for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                                                                   'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                        # Format the date more consistently
                        formatted_date = self._format_enlisted_date(date_str.strip())
                        profile_info['enlisted'] = formatted_date
                        break
                if profile_info['enlisted'] != "Date not found":
                    break
            
            # Alternative: Look for specific date-related elements
            if profile_info['enlisted'] == "Date not found":
                date_elements = soup.find_all(['time', 'span', 'div'], {'class': re.compile(r'date|time|enlisted', re.I)})
                for element in date_elements:
                    text = element.get_text(strip=True)
                    date_match = re.search(r'(\w+\s+\d{1,2},?\s+\d{4})', text)
                    if date_match and any(month in text.lower() for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 
                                                                               'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                        formatted_date = self._format_enlisted_date(date_match.group(1))
                        profile_info['enlisted'] = formatted_date
                        break
            
            # Try to find organization info
            org_element = soup.find('div', class_='org-visibility')
            if org_element:
                profile_info['organization'] = org_element.get_text(strip=True)
            else:
                profile_info['organization'] = "Not visible"
            
            # Get guild-specific settings for display
            guild_org = get_guild_organization(interaction.guild.id)
            guild_role = get_guild_verified_role(interaction.guild.id)

            # Create confirmation embed with guild-specific information
            confirm_embed = discord.Embed(
                title="🎯 Confirm Your Star Citizen Profile",
                description=f"Please confirm this is your Star Citizen profile for **{guild_org}** verification:",
                color=discord.Color.blue()
            )
            
            confirm_embed.add_field(
                name="👤 Profile Information",
                value=f"**Handle:** {sc_handle}\n**Enlisted:** {profile_info['enlisted']}",
                inline=False
            )
            
            if profile_info['organization'] != "Not visible":
                confirm_embed.add_field(
                    name="🏢 Current Organization",
                    value=profile_info['organization'],
                    inline=True
                )
            
            confirm_embed.add_field(
                name="🎯 Verifying For",
                value=f"**{guild_org}**",
                inline=True
            )
            
            confirm_embed.add_field(
                name="🎭 Role Reward",
                value=f"**{guild_role}**",
                inline=True
            )
            
            confirm_embed.add_field(
                name="🔗 Profile Link",
                value=f"[View Profile]({profile_url})",
                inline=False
            )
            
            # Set profile picture as thumbnail if available
            if profile_info['profile_picture']:
                confirm_embed.set_thumbnail(url=profile_info['profile_picture'])
            
            confirm_embed.set_footer(text="Make sure this information matches your account")
            
            # Create confirmation view
            view = ProfileConfirmationView(sc_handle, interaction.user.id)
            
            await loading_message.edit(embed=confirm_embed, view=view)
            
        except Exception as e:
            logger.error(f"Error fetching profile for {sc_handle}: {str(e)}")
            error_embed = discord.Embed(
                title="❌ Error Fetching Profile",
                description=f"Could not retrieve profile information for `{sc_handle}`.\n\nThis might be due to:\n• Profile privacy settings\n• Temporary connection issues\n• Invalid handle\n\nPlease verify your handle and try again.",
                color=discord.Color.red()
            )
            await loading_message.edit(embed=error_embed)

# View for profile confirmation with Yes/No buttons
class ProfileConfirmationView(discord.ui.View):
    def __init__(self, sc_handle: str, discord_user_id: int):
        super().__init__(timeout=300)  # 5 minute timeout
        self.sc_handle = sc_handle
        self.discord_user_id = discord_user_id

    @discord.ui.button(label='✅ Yes, this is my profile', style=discord.ButtonStyle.success, custom_id='confirm_yes')
    async def confirm_yes(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        # Generate verification code and proceed
        await self.generate_verification_code(interaction)

    @discord.ui.button(label='❌ No, this is not correct', style=discord.ButtonStyle.danger, custom_id='confirm_no')
    async def confirm_no(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        # Show message asking to verify again
        retry_embed = discord.Embed(
            title="🔄 Please Try Again",
            description="Please verify again with the correct Star Citizen handle.\n\nClick the **Start Verification** button on the original panel to begin again with the correct information.",
            color=discord.Color.orange()
        )
        
        retry_embed.add_field(
            name="💡 Tips",
            value="• Double-check your handle spelling\n• Make sure you're using your exact Star Citizen handle\n• Your handle is case-sensitive",
            inline=False
        )
        
        await interaction.followup.send(embed=retry_embed, ephemeral=True)

    async def generate_verification_code(self, interaction: discord.Interaction):
        # Check verification attempt limits and state
        can_generate, reason = db.can_generate_new_code(self.discord_user_id)
        if not can_generate:
            embed = discord.Embed(
                title="❌ Cannot Generate Code",
                description=reason,
                color=discord.Color.red()
            )
            
            # Get current state for detailed feedback
            verification_state = db.get_user_verification_state(self.discord_user_id)
            if verification_state:
                attempts_count = verification_state.get('attempts_count', 0)
                max_attempts = verification_state.get('max_attempts', 3)
                
                if attempts_count >= max_attempts:
                    embed.add_field(
                        name="Maximum Attempts Reached",
                        value=f"You have used all {max_attempts} verification attempts. Contact an administrator for assistance.",
                        inline=False
                    )
                elif verification_state['current_step'] in ['code_generated', 'code_placed']:
                    embed.add_field(
                        name="Active Verification",
                        value="You have an active verification in progress. Complete it or use `/check_code` to see your current code.",
                        inline=False
                    )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Generate a unique 10-digit verification code with retry logic
        verification_code = None
        max_attempts = 10  # Prevent infinite loop
        
        for attempt in range(max_attempts):
            candidate_code = ''.join(random.choices(string.digits, k=10))
            success = db.create_verification_code(self.discord_user_id, self.sc_handle, candidate_code)
            
            if success:
                verification_code = candidate_code
                break
        
        if not verification_code:
            embed = discord.Embed(
                title="❌ Error",
                description="Failed to generate unique verification code after multiple attempts. Please try again later.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Update verification state to track this attempt
        db.update_verification_state(self.discord_user_id, 'code_generated', self.sc_handle, verification_code)
        
        # Record this attempt
        db.record_verification_attempt(self.discord_user_id, self.sc_handle, 'code_generation', success=True)

        # Get guild-specific settings
        guild_org = get_guild_organization(interaction.guild.id)
        guild_role = get_guild_verified_role(interaction.guild.id)

        # Get the profile URL
        profile_url = await verifier.get_citizen_profile_url(self.sc_handle)
        
        # Create success embed with guild-specific information
        embed = discord.Embed(
            title="✅ Verification Code Generated",
            description=f"A verification code has been generated for **{self.sc_handle}** to join **{guild_org}**",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="🔢 Your Verification Code",
            value=f"```{verification_code}```",
            inline=False
        )
        
        embed.add_field(
            name="📝 Instructions",
            value=f"1. Go to your Star Citizen profile: [Click Here]({profile_url})\n"
                  f"2. Edit your profile and add the code `{verification_code}` to your **short bio** or **signature**\n"
                  f"3. Save your profile changes\n"
                  f"4. Click the **Complete Verification** button below when ready",
            inline=False
        )
        
        embed.add_field(
            name="🎯 Organization",
            value=f"You're verifying for: **{guild_org}**",
            inline=True
        )
        
        embed.add_field(
            name="🎭 Role Reward",
            value=f"You'll receive: **{guild_role}**",
            inline=True
        )
        
        embed.add_field(
            name="⏰ Important",
            value="• This code expires in 24 hours\n• Add the code to your short bio or signature section\n• The code must be visible in your public profile",
            inline=False
        )
        
        embed.set_footer(text="Keep this code private - only share it in your SC profile bio")
        
        # Create view with complete verification button
        view = CompleteVerificationView(self.sc_handle)
        
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
        logger.info(f"Generated verification code for user {self.discord_user_id} with SC handle {self.sc_handle}")

# View for complete verification button
class CompleteVerificationView(discord.ui.View):
    def __init__(self, sc_handle: str):
        super().__init__(timeout=3600)  # 1 hour timeout
        self.sc_handle = sc_handle

    @discord.ui.button(label='✅ Complete Verification', style=discord.ButtonStyle.success, custom_id='complete_verification_button')
    async def complete_verification_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        # Get verification code data
        code_data = db.get_verification_code(interaction.user.id)
        
        if not code_data:
            embed = discord.Embed(
                title="❌ No Verification Code",
                description="You don't have an active verification code. Please generate one first.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Check if handles match
        if code_data['sc_handle'].lower() != self.sc_handle.lower():
            embed = discord.Embed(
                title="❌ Handle Mismatch",
                description=f"Your verification code was generated for `{code_data['sc_handle']}`, but you're trying to verify `{self.sc_handle}`.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        verification_code = code_data['verification_code']
        
        # Create processing message
        processing_embed = discord.Embed(
            title="🔍 Checking Profile...",
            description=f"Scanning your Star Citizen profile for verification code `{verification_code}`...",
            color=discord.Color.blue()
        )
        message = await interaction.followup.send(embed=processing_embed, ephemeral=True)
        
        # Check if verification code is in the profile biography
        profile_has_code = await verifier.check_profile_biography(self.sc_handle, verification_code)
        
        if not profile_has_code:
            fail_embed = discord.Embed(
                title="❌ Code Not Found in Profile",
                description=f"The verification code `{verification_code}` was not found in your Star Citizen profile short bio or signature.",
                color=discord.Color.red()
            )
            
            profile_url = await verifier.get_citizen_profile_url(self.sc_handle)
            fail_embed.add_field(
                name="📝 Next Steps",
                value=f"1. Go to [your profile]({profile_url})\n"
                      f"2. Edit your profile and add `{verification_code}` to your **short bio** or **signature**\n"
                      f"3. Save changes and try again\n"
                      f"4. Make sure the code is visible in your public profile",
                inline=False
            )
            
            await message.edit(embed=fail_embed)
            return
        
        # Get guild-specific organization
        guild_org = get_guild_organization(interaction.guild.id)
        
        # Check organization membership
        is_member = await verifier.verify_membership(self.sc_handle, guild_org)
        
        if not is_member:
            fail_embed = discord.Embed(
                title="❌ Organization Verification Failed",
                description=f"Handle `{self.sc_handle}` was not found in the **{guild_org}** organization.",
                color=discord.Color.red()
            )
            fail_embed.add_field(
                name="Please check:",
                value="• Your handle spelling\n• Your organization membership status\n• Organization visibility settings",
                inline=False
            )
            await message.edit(embed=fail_embed)
            return
        
        # All verification steps completed successfully - now add to database
        success = db.add_verified_user(interaction.user.id, self.sc_handle, guild_org)
        if not success:
            error_embed = discord.Embed(
                title="❌ Database Error",
                description="Failed to save verification. Please try again or contact an administrator.",
                color=discord.Color.red()
            )
            await message.edit(embed=error_embed)
            return
        
        # Update verification state to complete
        db.update_verification_state(interaction.user.id, 'verification_complete', self.sc_handle)
        
        # Record successful verification attempt
        db.record_verification_attempt(interaction.user.id, self.sc_handle, 'verification_complete', success=True)
        
        # Mark verification code as used
        db.mark_verification_code_used(interaction.user.id)
        
        # Try to assign verified role
        guild_role = get_guild_verified_role(interaction.guild.id)
        role = discord.utils.get(interaction.guild.roles, name=guild_role)
        role_assigned = False
        
        if role:
            try:
                await interaction.user.add_roles(role)
                role_assigned = True
            except discord.Forbidden:
                pass
            except Exception:
                pass
        
        # Create success embed
        success_embed = discord.Embed(
            title="🎉 Verification Complete!",
            description=f"Successfully verified **{self.sc_handle}** as a member of **{guild_org}**!",
            color=discord.Color.green()
        )
        
        if role_assigned:
            success_embed.add_field(
                name="✅ Role Assigned",
                value=f"You have been given the **{guild_role}** role.",
                inline=False
            )
        elif role:
            success_embed.add_field(
                name="⚠️ Role Assignment Failed",
                value=f"Verification complete, but I couldn't assign the **{guild_role}** role. Please contact an administrator.",
                inline=False
            )
        else:
            success_embed.add_field(
                name="⚠️ Role Not Found",
                value=f"Verification complete, but the **{guild_role}** role doesn't exist. Please contact an administrator.",
                inline=False
            )
        
        success_embed.add_field(
            name="🎯 What's Next?",
            value="You now have full access to the server! Welcome aboard!",
            inline=False
        )
        
        await message.edit(embed=success_embed)
        logger.info(f"Successfully verified {interaction.user} ({interaction.user.id}) with SC handle {self.sc_handle}")
        
        # Disable the button after successful verification
        for item in self.children:
            item.disabled = True
        await message.edit(view=self)

# View for wipe confirmation with safety buttons
class WipeConfirmationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)  # 5 minute timeout
        self.confirmed = False

    @discord.ui.button(label='🗑️ YES - WIPE ALL DATA', style=discord.ButtonStyle.danger, custom_id='confirm_wipe')
    async def confirm_wipe(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        # Double check permissions
        if not interaction.user.guild_permissions.administrator:
            embed = discord.Embed(
                title="❌ Permission Denied",
                description="You must be an administrator to perform this action.",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        # Get counts before wiping
        verified_users = db.get_all_verified_users()
        verification_count = len(verified_users)
        
        try:
            # Remove all verified roles from users
            guild = interaction.guild
            guild_role = get_guild_verified_role(guild.id)
            role = discord.utils.get(guild.roles, name=guild_role)
            
            roles_removed = 0
            if role:
                for member in guild.members:
                    if role in member.roles:
                        try:
                            await member.remove_roles(role)
                            roles_removed += 1
                        except discord.Forbidden:
                            pass  # Skip if we can't remove role from this user
                        except Exception:
                            pass  # Skip any other errors
            
            # Wipe database tables
            # Use complete user removal for each verified user to ensure consistency
            for user in verified_users:
                db.complete_user_removal(user['discord_id'])
            
            # Also ensure all remaining data is cleared with direct database cleanup
            import sqlite3
            conn = sqlite3.connect(db.db_file)
            cursor = conn.cursor()
            cursor.execute("DELETE FROM verification_codes")
            cursor.execute("DELETE FROM verification_states")
            cursor.execute("DELETE FROM verification_attempts")
            cursor.execute("DELETE FROM verified_users")
            conn.commit()
            conn.close()
            
            # Create success embed
            embed = discord.Embed(
                title="✅ Database Wiped Successfully",
                description="All verification data has been permanently deleted.",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="📊 Data Removed",
                value=f"• **{verification_count}** verified users\n• **{roles_removed}** roles removed\n• All verification codes\n• All verification history",
                inline=False
            )
            
            embed.add_field(
                name="🔄 Next Steps",
                value="• Users can now start fresh verification\n• Use `/verification_panel` to set up verification again\n• Make sure organization and role settings are configured",
                inline=False
            )
            
            embed.set_footer(text=f"Wipe completed by {interaction.user.display_name}")
            
            # Disable all buttons
            for item in self.children:
                item.disabled = True
            
            await interaction.edit_original_response(embed=embed, view=self)
            
            logger.warning(f"Database wiped by {interaction.user} ({interaction.user.id}) - {verification_count} verifications removed")
            
        except Exception as e:
            error_embed = discord.Embed(
                title="❌ Error During Wipe",
                description=f"An error occurred while wiping the database: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.edit_original_response(embed=error_embed, view=None)
            logger.error(f"Error during database wipe by {interaction.user}: {str(e)}")

    @discord.ui.button(label='✅ Cancel - Keep Data Safe', style=discord.ButtonStyle.success, custom_id='cancel_wipe')
    async def cancel_wipe(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        
        embed = discord.Embed(
            title="✅ Wipe Cancelled",
            description="Database wipe has been cancelled. All verification data remains safe.",
            color=discord.Color.green()
        )
        
        embed.add_field(
            name="📊 Data Status",
            value="• All verified users remain verified\n• All verification codes are still active\n• No data was deleted",
            inline=False
        )
        
        # Disable all buttons
        for item in self.children:
            item.disabled = True
        
        await interaction.edit_original_response(embed=embed, view=self)

# View for verification panel with button
class VerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label='🚀 Start Verification', style=discord.ButtonStyle.primary, custom_id='verification_button')
    async def verification_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = VerificationModal()
        await interaction.response.send_modal(modal)

@bot.tree.command(name="verification_panel", description="Send a verification panel to the current channel (Admin only)")
@app_commands.default_permissions(administrator=True)
async def slash_verification_panel(interaction: discord.Interaction):
    """Send an embedded verification panel with button to the current channel"""
    await interaction.response.defer()
    
    # Get guild-specific settings
    guild_org = get_guild_organization(interaction.guild.id)
    guild_role = get_guild_verified_role(interaction.guild.id)
    
    embed = discord.Embed(
        title="🌟 Star Citizen Organization Verification",
        description=f"Welcome to **{guild_org}** verification!\n\nClick the button below to start the verification process and prove your membership in our organization.",
        color=discord.Color.blue()
    )
    
    embed.add_field(
        name="📋 How It Works",
        value="1. Click the **Start Verification** button\n2. Enter your Star Citizen handle\n3. Add the generated code to your SC profile bio/signature\n4. Complete verification with `/complete_verification`",
        inline=False
    )
    
    embed.add_field(
        name="✨ Benefits",
        value=f"• Access to exclusive {guild_role} role\n• Verified member status\n• Full server access",
        inline=False
    )
    
    embed.add_field(
        name="ℹ️ Need Help?",
        value="Use `/help` for detailed instructions or contact a server administrator.",
        inline=False
    )
    
    embed.set_image(url="https://i.ibb.co/d4CsQ98Y/cartelking.jpg")
    embed.set_thumbnail(url="https://i.ibb.co/hJW58pzg/Untitled-2.jpg")
    embed.set_footer(text="Verification codes expire in 24 hours")
    
    view = VerificationView()
    await interaction.followup.send(embed=embed, view=view)
    
    # Send confirmation to admin
    confirmation_embed = discord.Embed(
        title="✅ Verification Panel Sent",
        description="The verification panel has been posted to this channel.",
        color=discord.Color.green()
    )
    await interaction.channel.send(embed=confirmation_embed, delete_after=5)

if __name__ == "__main__":
    # Get bot token from environment
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        logger.error("DISCORD_BOT_TOKEN environment variable not set!")
        exit(1)
    
    try:
        bot.run(token)
    except discord.LoginFailure:
        logger.error("Invalid bot token provided!")
    except Exception as e:
        logger.error(f"Failed to start bot: {str(e)}")
