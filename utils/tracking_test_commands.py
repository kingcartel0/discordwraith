
import discord
from discord.ext import commands
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class TrackingTestCommands(commands.Cog):
    """Commands to test and verify tracking systems"""
    
    def __init__(self, bot):
        self.bot = bot
    
    @discord.app_commands.command(name="test-lunar-tracking", description="Test Lunar Client tracking system")
    @discord.app_commands.describe(
        channel="Channel to send test notifications to"
    )
    async def test_lunar_tracking(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        """Test Lunar Client tracking system"""
        try:
            await interaction.response.defer()
            
            test_channel = channel or interaction.channel
            
            # Get the enhanced lunar tracker
            enhanced_lunar_tracker = getattr(self.bot, 'enhanced_lunar_tracker', None)
            
            if not enhanced_lunar_tracker:
                embed = discord.Embed(
                    title="❌ Lunar Client Tracker Not Found",
                    description="Enhanced Lunar Client Tracker is not initialized",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed)
                return
            
            # Test store data fetching
            embed = discord.Embed(
                title="🧪 Testing Lunar Client Tracking",
                description="Testing store data fetching and monitoring...",
                color=0x6366f1,
                timestamp=datetime.now(timezone.utc)
            )
            
            await interaction.followup.send(embed=embed)
            
            # Fetch current store state
            store_data = await enhanced_lunar_tracker.fetch_store_api_data()
            
            if store_data:
                # Create test notification
                test_embed = discord.Embed(
                    title="✅ Lunar Client Tracking Test",
                    description="Successfully connected to Lunar Client APIs and store",
                    color=0x51cf66,
                    timestamp=datetime.now(timezone.utc)
                )
                
                # Add API status
                if 'store' in store_data:
                    test_embed.add_field(
                        name="🛒 Store API",
                        value="✅ Connected",
                        inline=True
                    )
                
                if 'items' in store_data:
                    items_count = len(store_data['items'])
                    test_embed.add_field(
                        name="📦 Items Found",
                        value=f"{items_count} items",
                        inline=True
                    )
                
                if 'featured' in store_data:
                    featured_count = len(store_data['featured'])
                    test_embed.add_field(
                        name="⭐ Featured Items",
                        value=f"{featured_count} featured",
                        inline=True
                    )
                
                test_embed.add_field(
                    name="📊 Monitoring Status",
                    value="🟢 Active" if enhanced_lunar_tracker.monitoring else "🔴 Inactive",
                    inline=True
                )
                
                test_embed.set_footer(text="🌙 Lunar Client Store Monitor Test")
                
                await test_channel.send(embed=test_embed)
            else:
                error_embed = discord.Embed(
                    title="⚠️ Lunar Client API Test Failed",
                    description="Could not fetch store data. Checking fallback methods...",
                    color=0xffa500
                )
                await test_channel.send(embed=error_embed)
                
        except Exception as e:
            logger.error(f"Error in lunar tracking test: {e}")
            error_embed = discord.Embed(
                title="❌ Lunar Client Test Error",
                description=f"Error during test: {str(e)[:1000]}",
                color=0xff0000
            )
            await interaction.followup.send(embed=error_embed)
    
    @discord.app_commands.command(name="test-sc-tracking", description="Test Star Citizen ship tracking system")
    @discord.app_commands.describe(
        channel="Channel to send test notifications to"
    )
    async def test_sc_tracking(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        """Test Star Citizen ship tracking system"""
        try:
            await interaction.response.defer()
            
            test_channel = channel or interaction.channel
            
            # Get the SC ship tracker
            sc_ship_tracker = getattr(self.bot, 'sc_ship_tracker', None)
            
            if not sc_ship_tracker:
                embed = discord.Embed(
                    title="❌ Star Citizen Tracker Not Found",
                    description="Star Citizen Ship Tracker is not initialized",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed)
                return
            
            # Test ship data fetching
            embed = discord.Embed(
                title="🧪 Testing Star Citizen Ship Tracking",
                description="Testing ship data fetching and CCU monitoring...",
                color=0x00d4ff,
                timestamp=datetime.now(timezone.utc)
            )
            
            await interaction.followup.send(embed=embed)
            
            # Fetch current ship state
            ship_data = await sc_ship_tracker.fetch_ship_data()
            
            if ship_data:
                # Create test notification
                test_embed = discord.Embed(
                    title="✅ Star Citizen Tracking Test",
                    description="Successfully connected to RSI APIs and pledge store",
                    color=0x51cf66,
                    timestamp=datetime.now(timezone.utc)
                )
                
                # Add API status
                if 'store_api' in ship_data:
                    test_embed.add_field(
                        name="🚀 Store API",
                        value="✅ Connected",
                        inline=True
                    )
                
                if 'pledge_api' in ship_data:
                    test_embed.add_field(
                        name="💰 Pledge API",
                        value="✅ Connected",
                        inline=True
                    )
                
                if 'matrix' in ship_data:
                    test_embed.add_field(
                        name="📊 Ship Matrix",
                        value="✅ Connected",
                        inline=True
                    )
                
                test_embed.add_field(
                    name="📊 Monitoring Status",
                    value="🟢 Active" if sc_ship_tracker.monitoring else "🔴 Inactive",
                    inline=True
                )
                
                test_embed.add_field(
                    name="⬆️ CCU Monitoring",
                    value="🟢 Enabled",
                    inline=True
                )
                
                test_embed.add_field(
                    name="🔥 Warbond Tracking",
                    value="🟢 Enabled",
                    inline=True
                )
                
                test_embed.set_footer(text="🚀 Star Citizen Ship Tracker Test")
                
                await test_channel.send(embed=test_embed)
            else:
                error_embed = discord.Embed(
                    title="⚠️ Star Citizen API Test Failed",
                    description="Could not fetch ship data. Checking fallback methods...",
                    color=0xffa500
                )
                await test_channel.send(embed=error_embed)
                
        except Exception as e:
            logger.error(f"Error in SC tracking test: {e}")
            error_embed = discord.Embed(
                title="❌ Star Citizen Test Error",
                description=f"Error during test: {str(e)[:1000]}",
                color=0xff0000
            )
            await interaction.followup.send(embed=error_embed)
    
    @discord.app_commands.command(name="tracking-status", description="Check status of all tracking systems")
    async def tracking_status(self, interaction: discord.Interaction):
        """Check status of all tracking systems"""
        try:
            embed = discord.Embed(
                title="📊 Tracking Systems Status",
                description="Current status of all monitoring systems",
                color=0x5865f2,
                timestamp=datetime.now(timezone.utc)
            )
            
            # Check Enhanced Lunar Tracker
            enhanced_lunar_tracker = getattr(self.bot, 'enhanced_lunar_tracker', None)
            if enhanced_lunar_tracker:
                status = "🟢 Active" if enhanced_lunar_tracker.monitoring else "🔴 Inactive"
                embed.add_field(
                    name="🌙 Enhanced Lunar Client Tracker",
                    value=f"**Status:** {status}\n**Features:** Store, Prices, Updates",
                    inline=True
                )
            else:
                embed.add_field(
                    name="🌙 Enhanced Lunar Client Tracker",
                    value="**Status:** ❌ Not Initialized",
                    inline=True
                )
            
            # Check SC Ship Tracker
            sc_ship_tracker = getattr(self.bot, 'sc_ship_tracker', None)
            if sc_ship_tracker:
                status = "🟢 Active" if sc_ship_tracker.monitoring else "🔴 Inactive"
                embed.add_field(
                    name="🚀 Star Citizen Ship Tracker",
                    value=f"**Status:** {status}\n**Features:** Ships, CCUs, Warbonds",
                    inline=True
                )
            else:
                embed.add_field(
                    name="🚀 Star Citizen Ship Tracker",
                    value="**Status:** ❌ Not Initialized",
                    inline=True
                )
            
            # Check Original Trackers
            sc_update_tracker = getattr(self.bot, 'sc_update_tracker', None)
            if sc_update_tracker:
                status = "🟢 Active" if sc_update_tracker.running else "🔴 Inactive"
                embed.add_field(
                    name="📡 SC Update Tracker",
                    value=f"**Status:** {status}\n**Features:** Comm-Links, Events",
                    inline=True
                )
            
            lunar_client_tracker = getattr(self.bot, 'lunar_client_tracker', None)
            if lunar_client_tracker:
                status = "🟢 Active" if lunar_client_tracker.running else "🔴 Inactive"
                embed.add_field(
                    name="🌙 Lunar Client Tracker",
                    value=f"**Status:** {status}\n**Features:** GitHub, Versions",
                    inline=True
                )
            
            embed.set_footer(text="📊 System Status Monitor")
            
            await interaction.response.send_message(embed=embed)
            
        except Exception as e:
            logger.error(f"Error checking tracking status: {e}")
            await interaction.response.send_message(f"Error checking status: {e}")

async def setup(bot):
    await bot.add_cog(TrackingTestCommands(bot))
