"""
Debug commands to test background systems
"""
import discord
from discord.ext import commands
from discord import app_commands
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class DebugCommands(commands.Cog):
    """Debug commands for testing background systems"""
    
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="test-background", description="Test background systems (server rotation and city monitoring)")
    @app_commands.describe(system="Which system to test (all, server, city)")
    async def test_background(self, interaction: discord.Interaction, system: Optional[str] = "all"):
        """Test background systems manually"""
        
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Administrator permissions required", ephemeral=True)
            return
            
        await interaction.response.defer()
        
        results = []
        
        if system in ["all", "server"]:
            # Test server name rotation system
            try:
                from utils.server_name_manager import ServerNameManager
                from utils.guild_config import GuildConfigDatabase
                
                guild_config_db = GuildConfigDatabase()
                server_manager = ServerNameManager(self.bot, guild_config_db=guild_config_db)
                
                # Force start rotation system
                await server_manager.start_rotation_system()
                results.append("✅ Server rotation system: Started successfully")
                
                # Check if tasks are running
                if hasattr(server_manager, 'rotation_task') and server_manager.rotation_task:
                    results.append(f"✅ Rotation task: {server_manager.rotation_task}")
                if hasattr(server_manager, 'price_refresh_task') and server_manager.price_refresh_task:
                    results.append(f"✅ Price refresh task: {server_manager.price_refresh_task}")
                
            except Exception as e:
                results.append(f"❌ Server rotation system: {e}")
        
        if system in ["all", "city"]:
            # Test city monitoring system
            try:
                from utils.city_monitor import CityMonitor
                from utils.guild_config import GuildConfigDatabase
                
                guild_config_db = GuildConfigDatabase()
                city_monitor = CityMonitor(self.bot, guild_config_db)
                
                await city_monitor.start_monitoring()
                results.append("✅ City monitoring system: Started successfully")
                
            except Exception as e:
                results.append(f"❌ City monitoring system: {e}")
        
        # Format results
        embed = discord.Embed(
            title="🔧 Background System Test Results",
            description="\n".join(results),
            color=0x00ff00 if all("✅" in result for result in results) else 0xff0000
        )
        
        await interaction.followup.send(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(DebugCommands(bot))
    logger.info("Debug commands loaded successfully")