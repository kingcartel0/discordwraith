"""
Membership Screening Commands
Commands to configure the automated membership screening system
"""

import discord
from discord.ext import commands
from discord import app_commands
from .membership_screening import get_membership_screening
import logging

logger = logging.getLogger(__name__)

class MembershipScreeningCommands(commands.Cog):
    """Commands for managing membership screening"""
    
    def __init__(self, bot):
        self.bot = bot
        self.screening_system = get_membership_screening(bot)
    
    @app_commands.command(name="screening_setup", description="🛡️ Configure automatic membership screening")
    @app_commands.describe(
        enabled="Enable or disable membership screening",
        require_mutual_servers="Require at least one mutual server",
        minimum_servers="Minimum number of mutual servers required",
        log_channel="Channel to log screening decisions"
    )
    async def setup_screening(
        self, 
        interaction: discord.Interaction,
        enabled: bool = True,
        require_mutual_servers: bool = True,
        minimum_servers: int = 1,
        log_channel: discord.TextChannel = None
    ):
        """Configure membership screening settings"""
        
        # Check permissions
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ You need administrator permissions to configure screening.", ephemeral=True)
            return
        
        try:
            config = {
                'enabled': enabled,
                'require_mutual_servers': require_mutual_servers,
                'require_mutual_friends': False,
                'minimum_mutual_servers': minimum_servers,
                'minimum_mutual_friends': 1,
                'whitelist_user_ids': [],
                'blacklist_user_ids': [],
                'log_channel_id': log_channel.id if log_channel is not None else None
            }
            
            success = await self.screening_system.enable_screening(interaction.guild.id, config)
            
            if success:
                embed = discord.Embed(
                    title="🛡️ Membership Screening Configured",
                    description="Automatic membership screening has been configured successfully.",
                    color=0x00FF00
                )
                
                embed.add_field(
                    name="⚙️ Settings",
                    value=f"**Enabled:** {'✅ Yes' if enabled else '❌ No'}\n"
                          f"**Require Mutual Servers:** {'✅ Yes' if require_mutual_servers else '❌ No'}\n"
                          f"**Minimum Servers:** {minimum_servers}\n"
                          f"**Log Channel:** {log_channel.mention if log_channel else 'None'}",
                    inline=False
                )
                
                embed.add_field(
                    name="📋 How It Works",
                    value="• Users without mutual servers will be automatically denied\n"
                          "• They'll receive a message explaining why\n"
                          "• All actions are logged to the specified channel\n"
                          "• Administrators can whitelist specific users if needed",
                    inline=False
                )
                
                embed.set_footer(text="CARTEL Security System")
                
                await interaction.response.send_message(embed=embed)
                logger.info(f"Membership screening configured for guild {interaction.guild.id} by {interaction.user}")
                
            else:
                await interaction.response.send_message("❌ Failed to configure membership screening. Please try again.", ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error configuring membership screening: {e}")
            await interaction.response.send_message("❌ An error occurred while configuring screening.", ephemeral=True)
    
    @app_commands.command(name="screening_status", description="📊 View current membership screening configuration")
    async def screening_status(self, interaction: discord.Interaction):
        """View current screening configuration"""
        
        try:
            config = await self.screening_system.get_screening_config(interaction.guild.id)
            
            if not config:
                embed = discord.Embed(
                    title="🛡️ Membership Screening Status",
                    description="Membership screening is not configured for this server.",
                    color=0xFFAA00
                )
                
                embed.add_field(
                    name="💡 Get Started",
                    value="Use `/screening_setup` to configure automatic membership screening.",
                    inline=False
                )
                
            else:
                status_color = 0x00FF00 if config.get('enabled') else 0xFF4444
                
                embed = discord.Embed(
                    title="🛡️ Membership Screening Status",
                    description=f"Status: {'🟢 Active' if config.get('enabled') else '🔴 Disabled'}",
                    color=status_color
                )
                
                embed.add_field(
                    name="⚙️ Current Settings",
                    value=f"**Enabled:** {'✅ Yes' if config.get('enabled') else '❌ No'}\n"
                          f"**Require Mutual Servers:** {'✅ Yes' if config.get('require_mutual_servers') else '❌ No'}\n"
                          f"**Minimum Servers:** {config.get('minimum_mutual_servers', 1)}\n"
                          f"**Require Mutual Friends:** {'✅ Yes' if config.get('require_mutual_friends') else '❌ No'}\n"
                          f"**Minimum Friends:** {config.get('minimum_mutual_friends', 1)}",
                    inline=True
                )
                
                log_channel_id = config.get('log_channel_id')
                log_channel = interaction.guild.get_channel(log_channel_id) if log_channel_id and interaction.guild else None
                
                embed.add_field(
                    name="📝 Logging",
                    value=f"**Log Channel:** {log_channel.mention if log_channel else 'None'}\n"
                          f"**Whitelist:** {len(config.get('whitelist_user_ids', []))} users\n"
                          f"**Blacklist:** {len(config.get('blacklist_user_ids', []))} users",
                    inline=True
                )
                
                embed.add_field(
                    name="📊 Recent Activity",
                    value="Use `/screening_history` to view recent decisions",
                    inline=False
                )
            
            embed.set_footer(text="CARTEL Security System")
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error checking screening status: {e}")
            await interaction.response.send_message("❌ Error retrieving screening status.", ephemeral=True)
    
    @app_commands.command(name="discovery_protection", description="🔒 Configure discovery mode protection")
    @app_commands.describe(
        enabled="Enable automatic banning when discovery is active and apply-to-join is disabled"
    )
    async def discovery_protection(self, interaction: discord.Interaction, enabled: bool = True):
        """Configure discovery mode protection settings"""
        
        # Check permissions
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ You need administrator permissions to configure discovery protection.", ephemeral=True)
            return
        
        try:
            # Update or create config with discovery protection setting
            config = await self.screening_system.get_screening_config(interaction.guild.id)
            if not config:
                config = {
                    'enabled': True,
                    'require_mutual_servers': True,
                    'require_mutual_friends': False,
                    'minimum_mutual_servers': 1,
                    'minimum_mutual_friends': 1,
                    'whitelist_user_ids': [],
                    'blacklist_user_ids': [],
                    'log_channel_id': None,
                    'discovery_protection_enabled': enabled
                }
            else:
                config['discovery_protection_enabled'] = enabled
            
            success = await self.screening_system.enable_screening(interaction.guild.id, config)
            
            if success:
                embed = discord.Embed(
                    title="🔒 Discovery Protection Configured",
                    description=f"Discovery mode protection has been {'enabled' if enabled else 'disabled'}.",
                    color=0x00FF00 if enabled else 0xFF4444
                )
                
                if enabled:
                    embed.add_field(
                        name="🛡️ Protection Active",
                        value="• Users joining during discovery mode will be auto-banned\n"
                              "• Explanatory DM will be sent before ban\n"
                              "• All actions logged to configured channel\n"
                              "• Protects private community status",
                        inline=False
                    )
                else:
                    embed.add_field(
                        name="⚠️ Protection Disabled",
                        value="• Normal membership screening will apply\n"
                              "• Discovery mode will not trigger auto-bans\n"
                              "• Server may receive unwanted members",
                        inline=False
                    )
                
                embed.set_footer(text="CARTEL Discovery Protection System")
                
                await interaction.response.send_message(embed=embed)
                logger.info(f"Discovery protection {'enabled' if enabled else 'disabled'} for guild {interaction.guild.id} by {interaction.user}")
                
            else:
                await interaction.response.send_message("❌ Failed to configure discovery protection. Please try again.", ephemeral=True)
                
        except Exception as e:
            logger.error(f"Error configuring discovery protection: {e}")
            await interaction.response.send_message("❌ An error occurred while configuring discovery protection.", ephemeral=True)

    @app_commands.command(name="screening_test", description="🧪 Test membership screening for a user")
    @app_commands.describe(user="User to test screening against")
    async def test_screening(self, interaction: discord.Interaction, user: discord.User):
        """Test membership screening for a specific user"""
        
        # Check permissions
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ You need administrator permissions to test screening.", ephemeral=True)
            return
        
        try:
            should_deny, reason = await self.screening_system.should_deny_membership(interaction.guild.id, user)
            mutual_servers = await self.screening_system.get_mutual_servers(user)
            mutual_friends = await self.screening_system.get_mutual_friends(user)
            
            result_color = 0xFF4444 if should_deny else 0x00FF00
            result_text = "🚫 WOULD BE DENIED" if should_deny else "✅ WOULD BE APPROVED"
            
            embed = discord.Embed(
                title="🧪 Membership Screening Test",
                description=f"**User:** {user.mention} ({user})\n**Result:** {result_text}",
                color=result_color
            )
            
            embed.add_field(
                name="📊 Analysis",
                value=f"**Reason:** {reason}\n"
                      f"**Mutual Servers:** {len(mutual_servers)}\n"
                      f"**Mutual Friends:** {len(mutual_friends)}",
                inline=True
            )
            
            if mutual_servers:
                server_list = "\n".join([f"• {guild.name}" for guild in mutual_servers[:5]])
                if len(mutual_servers) > 5:
                    server_list += f"\n• ... and {len(mutual_servers) - 5} more"
                
                embed.add_field(
                    name="🌐 Mutual Servers",
                    value=server_list,
                    inline=True
                )
            
            embed.add_field(
                name="ℹ️ Note",
                value="This is a test only. No actual screening action was performed.",
                inline=False
            )
            
            embed.set_footer(text="CARTEL Security Testing")
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error testing screening: {e}")
            await interaction.response.send_message("❌ Error running screening test.", ephemeral=True)

async def setup(bot):
    """Set up membership screening commands"""
    await bot.add_cog(MembershipScreeningCommands(bot))