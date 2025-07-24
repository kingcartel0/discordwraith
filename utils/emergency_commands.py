#!/usr/bin/env python3
"""
Emergency Management Commands - Manual control over all bot systems
Allows force restart, status checking, and emergency recovery
"""
import asyncio
import logging
import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional, Literal
import psutil
from datetime import datetime

logger = logging.getLogger(__name__)

class EmergencyCommands(commands.Cog):
    """Emergency system management commands"""
    
    def __init__(self, bot):
        self.bot = bot
        
    @app_commands.command(name="emergency-status", description="Get comprehensive bot system status")
    @app_commands.describe(detailed="Show detailed system information")
    async def emergency_status(self, interaction: discord.Interaction, detailed: Optional[bool] = False):
        """Get emergency system status"""
        
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Administrator permissions required", ephemeral=True)
            return
            
        await interaction.response.defer()
        
        try:
            # System resources
            memory = psutil.virtual_memory()
            cpu = psutil.cpu_percent(interval=1)
            
            # Bot info
            guild_count = len(self.bot.guilds)
            latency = round(self.bot.latency * 1000, 2)
            
            # Background systems status
            systems_status = []
            
            # Check server name manager
            if hasattr(self.bot, 'server_name_manager'):
                server_manager = self.bot.server_name_manager
                if hasattr(server_manager, 'rotation_task') and not server_manager.rotation_task.done():
                    systems_status.append("✅ Server Name Rotation: Active")
                else:
                    systems_status.append("❌ Server Name Rotation: Inactive")
            else:
                systems_status.append("❌ Server Name Manager: Not Found")
                
            # Check city monitor
            if hasattr(self.bot, 'postgresql_city_monitor'):
                city_monitor = self.bot.postgresql_city_monitor
                if hasattr(city_monitor, 'running') and city_monitor.running:
                    systems_status.append("✅ City Monitoring: Active")
                else:
                    systems_status.append("❌ City Monitoring: Inactive")
            else:
                systems_status.append("❌ City Monitor: Not Found")
                
            # Check health monitor
            if hasattr(self.bot, 'system_health_monitor'):
                health_monitor = self.bot.system_health_monitor
                if health_monitor.monitoring_active:
                    systems_status.append("✅ Health Monitor: Active")
                else:
                    systems_status.append("❌ Health Monitor: Inactive")
            else:
                systems_status.append("❌ Health Monitor: Not Found")
                
            # Create status embed
            embed = discord.Embed(
                title="🚨 Emergency System Status",
                color=0x00ff00 if all("✅" in status for status in systems_status) else 0xff0000,
                timestamp=datetime.now()
            )
            
            embed.add_field(
                name="🤖 Bot Status",
                value=f"Guilds: {guild_count}\nLatency: {latency}ms\nUptime: {self._get_uptime()}",
                inline=True
            )
            
            embed.add_field(
                name="💻 System Resources",
                value=f"CPU: {cpu}%\nMemory: {memory.percent}%\nAvailable: {memory.available / 1024**3:.1f}GB",
                inline=True
            )
            
            embed.add_field(
                name="🔧 Background Systems",
                value="\n".join(systems_status),
                inline=False
            )
            
            if detailed and hasattr(self.bot, 'system_health_monitor'):
                health_report = await self.bot.system_health_monitor.get_health_report()
                embed.add_field(
                    name="📊 Detailed Health",
                    value=f"Active Tasks: {health_report.get('active_tasks', 0)}\nFailed Tasks: {health_report.get('failed_tasks', 0)}\nTotal Monitored: {health_report.get('total_monitored_tasks', 0)}",
                    inline=False
                )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in emergency status: {e}")
            await interaction.followup.send(f"❌ Error getting system status: {e}")
            
    @app_commands.command(name="emergency-restart", description="Force restart a specific system")
    @app_commands.describe(
        system="System to restart",
        force="Force restart even if system appears healthy"
    )
    async def emergency_restart(
        self, 
        interaction: discord.Interaction, 
        system: Literal["server-rotation", "city-monitor", "health-monitor", "all"], 
        force: Optional[bool] = False
    ):
        """Force restart emergency systems"""
        
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Administrator permissions required", ephemeral=True)
            return
            
        await interaction.response.defer()
        
        try:
            results = []
            
            if system in ["server-rotation", "all"]:
                result = await self._restart_server_rotation()
                results.append(f"🔄 Server Rotation: {result}")
                
            if system in ["city-monitor", "all"]:
                result = await self._restart_city_monitor()
                results.append(f"🌍 City Monitor: {result}")
                
            if system in ["health-monitor", "all"]:
                result = await self._restart_health_monitor()
                results.append(f"🏥 Health Monitor: {result}")
                
            embed = discord.Embed(
                title="🔄 Emergency Restart Results",
                description="\n".join(results),
                color=0x00ff00,
                timestamp=datetime.now()
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in emergency restart: {e}")
            await interaction.followup.send(f"❌ Error during restart: {e}")
            
    @app_commands.command(name="emergency-force-refresh", description="Force refresh prices and city data")
    async def emergency_force_refresh(self, interaction: discord.Interaction):
        """Force refresh all data immediately"""
        
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Administrator permissions required", ephemeral=True)
            return
            
        await interaction.response.defer()
        
        try:
            results = []
            
            # Force price refresh
            if hasattr(self.bot, 'server_name_manager'):
                try:
                    await self.bot.server_name_manager.refresh_server_names()
                    results.append("✅ Price refresh completed")
                except Exception as e:
                    results.append(f"❌ Price refresh failed: {e}")
            else:
                results.append("❌ Server name manager not found")
                
            # Force city rotation
            if hasattr(self.bot, 'postgresql_city_monitor'):
                try:
                    success = await self.bot.postgresql_city_monitor.rotate_to_next_city()
                    if success:
                        results.append("✅ City rotation completed")
                    else:
                        results.append("❌ City rotation failed")
                except Exception as e:
                    results.append(f"❌ City rotation error: {e}")
            else:
                results.append("❌ City monitor not found")
                
            embed = discord.Embed(
                title="⚡ Force Refresh Results",
                description="\n".join(results),
                color=0x00ff00,
                timestamp=datetime.now()
            )
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in force refresh: {e}")
            await interaction.followup.send(f"❌ Error during force refresh: {e}")
            
    async def _restart_server_rotation(self) -> str:
        """Restart server rotation system"""
        try:
            if hasattr(self.bot, 'server_name_manager'):
                await self.bot.server_name_manager.start_rotation_system()
                return "✅ Restarted successfully"
            else:
                # Create new instance
                from utils.server_name_manager import ServerNameManager
                from utils.guild_config import GuildConfigDatabase
                
                guild_config_db = GuildConfigDatabase()
                server_manager = ServerNameManager(self.bot, guild_config_db=guild_config_db)
                await server_manager.start_rotation_system()
                self.bot.server_name_manager = server_manager
                return "✅ Created and started new instance"
        except Exception as e:
            return f"❌ Failed: {e}"
            
    async def _restart_city_monitor(self) -> str:
        """Restart city monitoring system"""
        try:
            if hasattr(self.bot, 'postgresql_city_monitor'):
                await self.bot.postgresql_city_monitor.start_monitoring()
                return "✅ Restarted successfully"
            else:
                # Create new instance
                from utils.postgresql_city_monitor import PostgreSQLCityMonitor
                
                city_monitor = PostgreSQLCityMonitor(self.bot)
                await city_monitor.start_monitoring()
                self.bot.postgresql_city_monitor = city_monitor
                return "✅ Created and started new instance"
        except Exception as e:
            return f"❌ Failed: {e}"
            
    async def _restart_health_monitor(self) -> str:
        """Restart health monitoring system"""
        try:
            if hasattr(self.bot, 'system_health_monitor'):
                self.bot.system_health_monitor.monitoring_active = False
                await asyncio.sleep(1)
                
            # Create new instance
            from utils.system_health_monitor import SystemHealthMonitor
            from utils.guild_config import GuildConfigDatabase
            
            guild_config_db = GuildConfigDatabase()
            health_monitor = SystemHealthMonitor(self.bot, guild_config_db)
            await health_monitor.start_monitoring()
            self.bot.system_health_monitor = health_monitor
            return "✅ Restarted successfully"
        except Exception as e:
            return f"❌ Failed: {e}"
            
    def _get_uptime(self) -> str:
        """Get bot uptime"""
        try:
            import time
            uptime_seconds = time.time() - self.bot.start_time if hasattr(self.bot, 'start_time') else 0
            hours = int(uptime_seconds // 3600)
            minutes = int((uptime_seconds % 3600) // 60)
            return f"{hours}h {minutes}m"
        except:
            return "Unknown"

async def setup(bot):
    """Setup emergency commands cog"""
    await bot.add_cog(EmergencyCommands(bot))
    logger.info("Emergency management commands loaded")