"""
Personalized bot configuration wizard with guided setup
"""
import asyncio
import logging
import discord
from discord.ext import commands
from typing import Optional, Dict, Any, List, Callable
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class WizardStep(Enum):
    WELCOME = "welcome"
    VERIFICATION_SETUP = "verification_setup"
    MONITORING_SETUP = "monitoring_setup"
    SERVER_NAMES = "server_names"
    NOTIFICATIONS = "notifications"
    PREMIUM_FEATURES = "premium_features"
    SUMMARY = "summary"
    COMPLETE = "complete"

@dataclass
class WizardConfiguration:
    """Store wizard configuration data"""
    guild_id: int
    user_id: int
    current_step: WizardStep = WizardStep.WELCOME
    verification_enabled: bool = False
    required_org: Optional[str] = None
    city_monitoring_enabled: bool = False
    monitoring_channel: Optional[int] = None
    server_name_rotation: bool = False
    crypto_prices: bool = False
    crypto_symbol: Optional[str] = None
    notifications_channel: Optional[int] = None
    premium_license: Optional[str] = None
    completed: bool = False

class ConfigWizardView(discord.ui.View):
    """Interactive wizard view with buttons and dropdowns"""
    
    def __init__(self, wizard: 'ConfigurationWizard', config: WizardConfiguration):
        super().__init__(timeout=300)
        self.wizard = wizard
        self.config = config
        self.setup_buttons()
    
    def setup_buttons(self):
        """Setup buttons based on current wizard step"""
        self.clear_items()
        
        if self.config.current_step == WizardStep.WELCOME:
            self.add_item(StartSetupButton())
        elif self.config.current_step == WizardStep.VERIFICATION_SETUP:
            self.add_item(EnableVerificationButton())
            self.add_item(SkipVerificationButton())
        elif self.config.current_step == WizardStep.MONITORING_SETUP:
            self.add_item(EnableMonitoringButton())
            self.add_item(SkipMonitoringButton())
        elif self.config.current_step == WizardStep.SERVER_NAMES:
            self.add_item(EnableServerNamesButton())
            self.add_item(SkipServerNamesButton())
        elif self.config.current_step == WizardStep.NOTIFICATIONS:
            self.add_item(SetupNotificationsButton())
            self.add_item(SkipNotificationsButton())
        elif self.config.current_step == WizardStep.PREMIUM_FEATURES:
            self.add_item(ViewPremiumButton())
            self.add_item(ContinueButton())
        elif self.config.current_step == WizardStep.SUMMARY:
            self.add_item(ApplyConfigButton())
            self.add_item(StartOverButton())

class StartSetupButton(discord.ui.Button):
    """Start the configuration wizard"""
    
    def __init__(self):
        super().__init__(
            label="🚀 Start Setup",
            style=discord.ButtonStyle.primary,
            emoji="🛠️"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view = self.view
        if isinstance(view, ConfigWizardView):
            await view.wizard.next_step(interaction, view.config)

class EnableVerificationButton(discord.ui.Button):
    """Enable Star Citizen verification"""
    
    def __init__(self):
        super().__init__(
            label="✅ Enable Verification",
            style=discord.ButtonStyle.success,
            emoji="🛡️"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        view.config.verification_enabled = True
        await view.wizard.handle_verification_setup(interaction, view.config)

class SkipVerificationButton(discord.ui.Button):
    """Skip verification setup"""
    
    def __init__(self):
        super().__init__(
            label="Skip",
            style=discord.ButtonStyle.secondary,
            emoji="⏭️"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        await view.wizard.next_step(interaction, view.config)

class EnableMonitoringButton(discord.ui.Button):
    """Enable city monitoring"""
    
    def __init__(self):
        super().__init__(
            label="🌍 Enable Monitoring",
            style=discord.ButtonStyle.success,
            emoji="📊"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        view.config.city_monitoring_enabled = True
        view.config.monitoring_channel = interaction.channel.id
        await view.wizard.next_step(interaction, view.config)

class SkipMonitoringButton(discord.ui.Button):
    """Skip monitoring setup"""
    
    def __init__(self):
        super().__init__(
            label="Skip",
            style=discord.ButtonStyle.secondary,
            emoji="⏭️"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        await view.wizard.next_step(interaction, view.config)

class EnableServerNamesButton(discord.ui.Button):
    """Enable server name features"""
    
    def __init__(self):
        super().__init__(
            label="📋 Setup Server Names",
            style=discord.ButtonStyle.success,
            emoji="🏷️"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        await view.wizard.handle_server_names_setup(interaction, view.config)

class SkipServerNamesButton(discord.ui.Button):
    """Skip server names setup"""
    
    def __init__(self):
        super().__init__(
            label="Skip",
            style=discord.ButtonStyle.secondary,
            emoji="⏭️"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        await view.wizard.next_step(interaction, view.config)

class SetupNotificationsButton(discord.ui.Button):
    """Setup notifications channel"""
    
    def __init__(self):
        super().__init__(
            label="🔔 Setup Notifications",
            style=discord.ButtonStyle.success,
            emoji="📢"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        view.config.notifications_channel = interaction.channel.id
        await view.wizard.next_step(interaction, view.config)

class SkipNotificationsButton(discord.ui.Button):
    """Skip notifications setup"""
    
    def __init__(self):
        super().__init__(
            label="Skip",
            style=discord.ButtonStyle.secondary,
            emoji="⏭️"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        await view.wizard.next_step(interaction, view.config)

class ViewPremiumButton(discord.ui.Button):
    """View premium features"""
    
    def __init__(self):
        super().__init__(
            label="💎 View Premium",
            style=discord.ButtonStyle.primary,
            emoji="⭐"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        await view.wizard.show_premium_features(interaction)

class ContinueButton(discord.ui.Button):
    """Continue to next step"""
    
    def __init__(self):
        super().__init__(
            label="Continue",
            style=discord.ButtonStyle.primary,
            emoji="▶️"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        await view.wizard.next_step(interaction, view.config)

class ApplyConfigButton(discord.ui.Button):
    """Apply configuration"""
    
    def __init__(self):
        super().__init__(
            label="✅ Apply Configuration",
            style=discord.ButtonStyle.success,
            emoji="🎯"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        await view.wizard.apply_configuration(interaction, view.config)

class StartOverButton(discord.ui.Button):
    """Start wizard over"""
    
    def __init__(self):
        super().__init__(
            label="🔄 Start Over",
            style=discord.ButtonStyle.secondary,
            emoji="↩️"
        )
    
    async def callback(self, interaction: discord.Interaction):
        view: ConfigWizardView = self.view
        view.config = WizardConfiguration(view.config.guild_id, view.config.user_id)
        await view.wizard.show_step(interaction, view.config)

class OrganizationModal(discord.ui.Modal):
    """Modal for entering organization name"""
    
    def __init__(self, wizard: 'ConfigurationWizard', config: WizardConfiguration):
        super().__init__(title="Star Citizen Organization Setup")
        self.wizard = wizard
        self.config = config
        
        self.org_input = discord.ui.TextInput(
            label="Organization Name",
            placeholder="Enter your Star Citizen organization name...",
            style=discord.TextStyle.short,
            required=True,
            max_length=100
        )
        self.add_item(self.org_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        self.config.required_org = self.org_input.value
        await self.wizard.next_step(interaction, self.config)

class CryptoPriceModal(discord.ui.Modal):
    """Modal for crypto price configuration"""
    
    def __init__(self, wizard: 'ConfigurationWizard', config: WizardConfiguration):
        super().__init__(title="Cryptocurrency Price Setup")
        self.wizard = wizard
        self.config = config
        
        self.crypto_input = discord.ui.TextInput(
            label="Cryptocurrency Symbol",
            placeholder="e.g., SOL, BTC, ETH, DOGE...",
            style=discord.TextStyle.short,
            required=True,
            max_length=10
        )
        self.add_item(self.crypto_input)
    
    async def on_submit(self, interaction: discord.Interaction):
        self.config.crypto_symbol = self.crypto_input.value.upper()
        await self.wizard.next_step(interaction, self.config)

class ConfigurationWizard:
    """Main configuration wizard class"""
    
    def __init__(self, bot, guild_config_db):
        self.bot = bot
        self.guild_config_db = guild_config_db
        self.active_wizards: Dict[int, WizardConfiguration] = {}
    
    async def start_wizard(self, interaction: discord.Interaction):
        """Start the configuration wizard"""
        guild_id = interaction.guild.id
        user_id = interaction.user.id
        
        # Check if user has permission to configure the bot
        if not interaction.user.guild_permissions.manage_guild:
            embed = discord.Embed(
                title="❌ Permission Denied",
                description="You need 'Manage Server' permission to configure the bot.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Create new wizard configuration
        config = WizardConfiguration(guild_id, user_id)
        self.active_wizards[user_id] = config
        
        # Show welcome step
        await self.show_step(interaction, config)
    
    async def show_step(self, interaction: discord.Interaction, config: WizardConfiguration):
        """Show current wizard step"""
        embed = self.get_step_embed(config)
        view = ConfigWizardView(self, config)
        
        if interaction.response.is_done():
            await interaction.edit_original_response(embed=embed, view=view)
        else:
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    def get_step_embed(self, config: WizardConfiguration) -> discord.Embed:
        """Get embed for current wizard step"""
        if config.current_step == WizardStep.WELCOME:
            return discord.Embed(
                title="🚀 Bot Configuration Wizard",
                description=(
                    "Welcome to the personalized bot setup! This wizard will guide you through configuring:\n\n"
                    "🛡️ **Star Citizen Verification**\n"
                    "🌍 **City Monitoring System**\n"
                    "📋 **Server Name Features**\n"
                    "🔔 **Notification Channels**\n"
                    "💎 **Premium Features**\n\n"
                    "Click 'Start Setup' to begin the guided configuration."
                ),
                color=0x00ff00
            )
        
        elif config.current_step == WizardStep.VERIFICATION_SETUP:
            return discord.Embed(
                title="🛡️ Star Citizen Verification",
                description=(
                    "Do you want to enable Star Citizen organization verification?\n\n"
                    "**Features:**\n"
                    "• Verify members belong to your organization\n"
                    "• Automatic role assignment for verified members\n"
                    "• RSI profile integration\n"
                    "• Organization member tracking\n\n"
                    "This feature helps maintain organization exclusivity and member verification."
                ),
                color=0x0099ff
            )
        
        elif config.current_step == WizardStep.MONITORING_SETUP:
            return discord.Embed(
                title="🌍 City Monitoring System",
                description=(
                    "Enable the Star Citizen city monitoring system?\n\n"
                    "**Features:**\n"
                    "• Live weather updates from major cities\n"
                    "• Real-time city status monitoring\n"
                    "• Beautiful weather displays with emojis\n"
                    "• Automatic rotation between cities\n\n"
                    "The monitoring will be set up in this channel."
                ),
                color=0x00ccff
            )
        
        elif config.current_step == WizardStep.SERVER_NAMES:
            return discord.Embed(
                title="📋 Server Name Features",
                description=(
                    "Configure dynamic server name features?\n\n"
                    "**Available Options:**\n"
                    "• Server name rotation\n"
                    "• Live cryptocurrency prices in server name\n"
                    "• Custom server name templates\n"
                    "• Scheduled name changes\n\n"
                    "Server names can display live data like SOL, BTC, ETH prices."
                ),
                color=0xff6600
            )
        
        elif config.current_step == WizardStep.NOTIFICATIONS:
            return discord.Embed(
                title="🔔 Notification Channels",
                description=(
                    "Set up notification channels for updates?\n\n"
                    "**Notifications Include:**\n"
                    "• Star Citizen game status updates\n"
                    "• Server maintenance notifications\n"
                    "• Bot system alerts\n"
                    "• Feature announcements\n\n"
                    "This channel will be used for important updates."
                ),
                color=0x9900ff
            )
        
        elif config.current_step == WizardStep.PREMIUM_FEATURES:
            return discord.Embed(
                title="💎 Premium Features",
                description=(
                    "Explore premium features available for your server!\n\n"
                    "**Premium Includes:**\n"
                    "• Advanced casino systems\n"
                    "• Cryptocurrency gifting\n"
                    "• Custom AI art generation\n"
                    "• Priority support\n"
                    "• Extended monitoring features\n\n"
                    "Premium licenses can be purchased through Discord's store."
                ),
                color=0xffd700
            )
        
        elif config.current_step == WizardStep.SUMMARY:
            return self.get_summary_embed(config)
        
        return discord.Embed(title="Configuration Wizard", color=0x0099ff)
    
    def get_summary_embed(self, config: WizardConfiguration) -> discord.Embed:
        """Get configuration summary embed"""
        embed = discord.Embed(
            title="📋 Configuration Summary",
            description="Review your bot configuration before applying:",
            color=0x00ff00
        )
        
        # Verification
        verification_status = "✅ Enabled" if config.verification_enabled else "❌ Disabled"
        verification_details = f"\nOrganization: {config.required_org}" if config.required_org else ""
        embed.add_field(
            name="🛡️ Star Citizen Verification",
            value=f"{verification_status}{verification_details}",
            inline=False
        )
        
        # Monitoring
        monitoring_status = "✅ Enabled" if config.city_monitoring_enabled else "❌ Disabled"
        monitoring_details = f"\nChannel: <#{config.monitoring_channel}>" if config.monitoring_channel else ""
        embed.add_field(
            name="🌍 City Monitoring",
            value=f"{monitoring_status}{monitoring_details}",
            inline=False
        )
        
        # Server Names
        server_names_status = "✅ Enabled" if config.server_name_rotation else "❌ Disabled"
        crypto_details = f"\nCrypto: {config.crypto_symbol}" if config.crypto_symbol else ""
        embed.add_field(
            name="📋 Server Names",
            value=f"{server_names_status}{crypto_details}",
            inline=False
        )
        
        # Notifications
        notifications_status = "✅ Enabled" if config.notifications_channel else "❌ Disabled"
        notifications_details = f"\nChannel: <#{config.notifications_channel}>" if config.notifications_channel else ""
        embed.add_field(
            name="🔔 Notifications",
            value=f"{notifications_status}{notifications_details}",
            inline=False
        )
        
        return embed
    
    async def next_step(self, interaction: discord.Interaction, config: WizardConfiguration):
        """Move to next wizard step"""
        current_steps = list(WizardStep)
        current_index = current_steps.index(config.current_step)
        
        if current_index < len(current_steps) - 1:
            config.current_step = current_steps[current_index + 1]
            await self.show_step(interaction, config)
        else:
            config.completed = True
            await self.complete_wizard(interaction, config)
    
    async def handle_verification_setup(self, interaction: discord.Interaction, config: WizardConfiguration):
        """Handle verification setup with modal"""
        modal = OrganizationModal(self, config)
        await interaction.response.send_modal(modal)
    
    async def handle_server_names_setup(self, interaction: discord.Interaction, config: WizardConfiguration):
        """Handle server names setup"""
        config.server_name_rotation = True
        config.crypto_prices = True
        modal = CryptoPriceModal(self, config)
        await interaction.response.send_modal(modal)
    
    async def show_premium_features(self, interaction: discord.Interaction):
        """Show detailed premium features"""
        embed = discord.Embed(
            title="💎 Premium Features Details",
            description="Unlock advanced functionality for your Star Citizen community:",
            color=0xffd700
        )
        
        embed.add_field(
            name="🎰 Advanced Casino System",
            value="• Stake.com style lootboxes\n• Cryptocurrency rewards\n• Advanced betting games",
            inline=False
        )
        
        embed.add_field(
            name="🎨 AI Art Generation",
            value="• Custom Star Citizen artwork\n• DALL-E 3 integration\n• Personalized ship designs",
            inline=False
        )
        
        embed.add_field(
            name="🔔 Enhanced Monitoring",
            value="• Real-time game status\n• Ship price tracking\n• Market notifications",
            inline=False
        )
        
        embed.add_field(
            name="💰 Pricing",
            value="Premium licenses available through Discord store\nOneTime purchase with lifetime access",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def apply_configuration(self, interaction: discord.Interaction, config: WizardConfiguration):
        """Apply the wizard configuration"""
        try:
            # Apply verification settings
            if config.verification_enabled and config.required_org:
                await self.setup_verification(config.guild_id, config.required_org)
            
            # Apply monitoring settings
            if config.city_monitoring_enabled and config.monitoring_channel:
                await self.setup_monitoring(config.guild_id, config.monitoring_channel)
            
            # Apply server name settings
            if config.server_name_rotation and config.crypto_symbol:
                await self.setup_server_names(config.guild_id, config.crypto_symbol)
            
            # Apply notification settings
            if config.notifications_channel:
                await self.setup_notifications(config.guild_id, config.notifications_channel)
            
            # Configuration complete
            embed = discord.Embed(
                title="✅ Configuration Applied Successfully!",
                description=(
                    "Your bot has been configured according to your preferences.\n\n"
                    "**What's Next?**\n"
                    "• Use `/help` to see available commands\n"
                    "• Check your configured channels for updates\n"
                    "• Invite members to start using verification\n"
                    "• Consider premium features for advanced functionality"
                ),
                color=0x00ff00
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Clean up wizard
            if config.user_id in self.active_wizards:
                del self.active_wizards[config.user_id]
                
        except Exception as e:
            logger.error(f"Error applying configuration: {e}")
            embed = discord.Embed(
                title="❌ Configuration Error",
                description=f"There was an error applying your configuration: {e}",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
    
    async def complete_wizard(self, interaction: discord.Interaction, config: WizardConfiguration):
        """Complete the wizard"""
        config.current_step = WizardStep.COMPLETE
        await self.apply_configuration(interaction, config)
    
    async def setup_verification(self, guild_id: int, required_org: str):
        """Setup verification for guild"""
        try:
            # Update guild configuration
            await self.guild_config_db.update_guild_config(
                guild_id,
                verification_enabled=True,
                required_organization=required_org
            )
            logger.info(f"Verification enabled for guild {guild_id} with org {required_org}")
        except Exception as e:
            logger.error(f"Error setting up verification: {e}")
            raise
    
    async def setup_monitoring(self, guild_id: int, channel_id: int):
        """Setup city monitoring for guild"""
        try:
            # Import and access city monitor from bot module
            import sys
            bot_module = sys.modules.get('bot')
            if bot_module and hasattr(bot_module, 'city_monitor') and bot_module.city_monitor:
                await bot_module.city_monitor.enable_monitoring_for_guild(guild_id, channel_id)
                logger.info(f"City monitoring enabled for guild {guild_id} in channel {channel_id}")
        except Exception as e:
            logger.error(f"Error setting up monitoring: {e}")
            raise
    
    async def setup_server_names(self, guild_id: int, crypto_symbol: str):
        """Setup server names with crypto prices"""
        try:
            # Enable server name rotation with crypto prices
            from utils.server_name_manager import ServerNameManager
            server_manager = ServerNameManager(self.bot, self.guild_config_db)
            
            # Configure crypto price template
            template = f"🚀 {{guild_name}} • {crypto_symbol.lower()} {{{crypto_symbol.lower()}_price}}"
            await server_manager.add_server_name(guild_id, template, True)
            
            logger.info(f"Server names enabled for guild {guild_id} with {crypto_symbol} prices")
        except Exception as e:
            logger.error(f"Error setting up server names: {e}")
            raise
    
    async def setup_notifications(self, guild_id: int, channel_id: int):
        """Setup notifications channel"""
        try:
            # Setup update notifications channel
            await self.guild_config_db.set_updates_channel(guild_id, channel_id)
            logger.info(f"Notifications channel set for guild {guild_id}: {channel_id}")
        except Exception as e:
            logger.error(f"Error setting up notifications: {e}")
            raise

# Global wizard instance
config_wizard = None

def setup_config_wizard(bot, guild_config_db):
    """Setup the configuration wizard"""
    global config_wizard
    config_wizard = ConfigurationWizard(bot, guild_config_db)
    return config_wizard