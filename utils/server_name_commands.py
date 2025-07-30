"""
Server Name Management Commands - Original Sophisticated System
Provides slash commands for managing server name rotation and price refresh intervals
"""

import discord
from discord.ext import commands
from discord import app_commands
import logging

logger = logging.getLogger(__name__)

def setup_server_name_commands(bot):
    """Setup server name management commands"""
    try:
        
        @bot.tree.command(name="server-names", description="🏷️ Manage server name rotation")
        @app_commands.describe(
            action="Action to perform",
            name="Server name (for add/remove actions, optional)",
            interval="Rotation interval in hours (for interval action, optional)"
        )
        @app_commands.choices(action=[
            app_commands.Choice(name="Add Name", value="add"),
            app_commands.Choice(name="Remove Name", value="remove"),
            app_commands.Choice(name="List Names", value="list"),
            app_commands.Choice(name="Status", value="status"),
            app_commands.Choice(name="Set Interval", value="interval"),
            app_commands.Choice(name="Start Rotation", value="start"),
            app_commands.Choice(name="Stop Rotation", value="stop")
        ])
        @app_commands.default_permissions(administrator=True)
        async def server_names(
            interaction: discord.Interaction, 
            action: app_commands.Choice[str],
            name: str = None,
            interval: int = None
        ):
            """Manage server name rotation system"""
            
            # Get server name manager from bot
            server_name_manager = getattr(bot, 'server_name_manager', None)
            if not server_name_manager:
                await interaction.response.send_message("❌ Server name manager not available", ephemeral=True)
                return
            
            guild_id = interaction.guild_id
            
            if action.value == "add":
                if not name:
                    await interaction.response.send_message("❌ Please provide a name to add", ephemeral=True)
                    return
                    
                success = server_name_manager.add_server_name(guild_id, name, interaction.user.id)
                if success:
                    embed = discord.Embed(
                        title="✅ Server Name Added",
                        description=f"Added `{name}` to rotation list",
                        color=0x00ff00
                    )
                else:
                    embed = discord.Embed(
                        title="❌ Failed to Add",
                        description=f"Could not add `{name}` to rotation list",
                        color=0xff0000
                    )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            elif action.value == "remove":
                if not name:
                    await interaction.response.send_message("❌ Please provide a name to remove", ephemeral=True)
                    return
                    
                success = server_name_manager.remove_server_name(guild_id, name)
                if success:
                    embed = discord.Embed(
                        title="✅ Server Name Removed",
                        description=f"Removed `{name}` from rotation list",
                        color=0x00ff00
                    )
                else:
                    embed = discord.Embed(
                        title="❌ Failed to Remove",
                        description=f"Could not remove `{name}` from rotation list",
                        color=0xff0000
                    )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            elif action.value == "list":
                names = server_name_manager.get_guild_names(guild_id)
                embed = discord.Embed(
                    title="🏷️ Server Names",
                    color=0x0099ff
                )
                
                if names:
                    config = server_name_manager.get_guild_config(guild_id)
                    current_index = config.get('current_name_index', 0)
                    
                    name_list = []
                    for i, name in enumerate(names):
                        status = " (CURRENT)" if i == current_index else ""
                        name_list.append(f"{i+1}. {name}{status}")
                    
                    embed.description = "\n".join(name_list)
                    embed.add_field(
                        name="📊 Status", 
                        value=f"Total: {len(names)} names", 
                        inline=True
                    )
                else:
                    embed.description = "No server names configured"
                    
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            elif action.value == "status":
                config = server_name_manager.get_guild_config(guild_id)
                names = server_name_manager.get_guild_names(guild_id)
                
                embed = discord.Embed(
                    title="📊 Server Name Rotation Status",
                    color=0x0099ff
                )
                
                enabled = config.get('rotation_enabled', False)
                interval_hours = config.get('rotation_interval_hours', 1)
                current_index = config.get('current_name_index', 0)
                last_rotation = config.get('last_rotation', 'Never')
                
                embed.add_field(name="🔄 Rotation", value="Enabled" if enabled else "Disabled", inline=True)
                embed.add_field(name="⏰ Interval", value=f"{interval_hours} hours", inline=True)
                embed.add_field(name="📝 Total Names", value=str(len(names)), inline=True)
                embed.add_field(name="📍 Current Index", value=str(current_index), inline=True)
                embed.add_field(name="🕐 Last Rotation", value=str(last_rotation)[:19] if last_rotation != 'Never' else 'Never', inline=True)
                
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            elif action.value == "interval":
                if not interval or interval < 1:
                    await interaction.response.send_message("❌ Please provide a valid interval (1+ hours)", ephemeral=True)
                    return
                    
                success = server_name_manager.update_rotation_interval(guild_id, interval)
                if success:
                    embed = discord.Embed(
                        title="✅ Interval Updated",
                        description=f"Rotation interval set to {interval} hours",
                        color=0x00ff00
                    )
                else:
                    embed = discord.Embed(
                        title="❌ Failed to Update",
                        description="Could not update rotation interval",
                        color=0xff0000
                    )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            elif action.value == "start":
                success = server_name_manager.enable_rotation(guild_id)
                if success:
                    embed = discord.Embed(
                        title="✅ Rotation Started",
                        description="Server name rotation has been enabled",
                        color=0x00ff00
                    )
                else:
                    embed = discord.Embed(
                        title="❌ Failed to Start",
                        description="Could not start rotation (check if names are configured)",
                        color=0xff0000
                    )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            elif action.value == "stop":
                success = server_name_manager.disable_rotation(guild_id)
                if success:
                    embed = discord.Embed(
                        title="✅ Rotation Stopped",
                        description="Server name rotation has been disabled",
                        color=0x00ff00
                    )
                else:
                    embed = discord.Embed(
                        title="❌ Failed to Stop",
                        description="Could not stop rotation",
                        color=0xff0000
                    )
                await interaction.response.send_message(embed=embed, ephemeral=True)

        @bot.tree.command(name="price-refresh", description="💰 Manage price refresh settings")
        @app_commands.describe(
            action="Action to perform",
            interval="Refresh interval in minutes"
        )
        @app_commands.choices(action=[
            app_commands.Choice(name="Set Interval", value="interval"),
            app_commands.Choice(name="Status", value="status"),
            app_commands.Choice(name="Enable", value="enable"),
            app_commands.Choice(name="Disable", value="disable"),
            app_commands.Choice(name="Refresh Now", value="refresh")
        ])
        @app_commands.default_permissions(administrator=True)
        async def price_refresh(
            interaction: discord.Interaction,
            action: app_commands.Choice[str],
            interval: int = None
        ):
            """Manage cryptocurrency price refresh system"""
            
            server_name_manager = getattr(bot, 'server_name_manager', None)
            if not server_name_manager:
                await interaction.response.send_message("❌ Server name manager not available", ephemeral=True)
                return
            
            guild_id = interaction.guild_id
            
            if action.value == "interval":
                if not interval or interval < 60:
                    await interaction.response.send_message("❌ Please provide a valid interval (60+ minutes)", ephemeral=True)
                    return
                    
                success = server_name_manager.update_price_refresh_interval(guild_id, interval)
                if success:
                    embed = discord.Embed(
                        title="✅ Price Refresh Interval Updated",
                        description=f"Price refresh interval set to {interval} minutes",
                        color=0x00ff00
                    )
                else:
                    embed = discord.Embed(
                        title="❌ Failed to Update",
                        description="Could not update price refresh interval",
                        color=0xff0000
                    )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            elif action.value == "status":
                config = server_name_manager.get_guild_config(guild_id)
                
                embed = discord.Embed(
                    title="💰 Price Refresh Status",
                    color=0x0099ff
                )
                
                enabled = config.get('price_refresh_enabled', False)
                interval_minutes = config.get('price_refresh_interval_minutes', 180)
                last_refresh = config.get('last_price_refresh', 'Never')
                
                embed.add_field(name="💰 Price Refresh", value="Enabled" if enabled else "Disabled", inline=True)
                embed.add_field(name="⏰ Interval", value=f"{interval_minutes} minutes", inline=True)
                embed.add_field(name="🕐 Last Refresh", value=str(last_refresh)[:19] if last_refresh != 'Never' else 'Never', inline=True)
                
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            elif action.value == "enable":
                success = server_name_manager.enable_price_refresh(guild_id)
                if success:
                    embed = discord.Embed(
                        title="✅ Price Refresh Enabled",
                        description="Cryptocurrency price refresh has been enabled",
                        color=0x00ff00
                    )
                else:
                    embed = discord.Embed(
                        title="❌ Failed to Enable",
                        description="Could not enable price refresh",
                        color=0xff0000
                    )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            elif action.value == "disable":
                success = server_name_manager.disable_price_refresh(guild_id)
                if success:
                    embed = discord.Embed(
                        title="✅ Price Refresh Disabled",
                        description="Cryptocurrency price refresh has been disabled",
                        color=0x00ff00
                    )
                else:
                    embed = discord.Embed(
                        title="❌ Failed to Disable",
                        description="Could not disable price refresh",
                        color=0xff0000
                    )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                
            elif action.value == "refresh":
                await interaction.response.defer(ephemeral=True)
                success = await server_name_manager.force_price_refresh(guild_id)
                if success:
                    embed = discord.Embed(
                        title="✅ Price Refreshed",
                        description="Cryptocurrency prices have been refreshed and server name updated",
                        color=0x00ff00
                    )
                else:
                    embed = discord.Embed(
                        title="❌ Refresh Failed",
                        description="Could not refresh prices",
                        color=0xff0000
                    )
                await interaction.followup.send(embed=embed, ephemeral=True)

        logger.info("✅ Server name management commands registered successfully")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to setup server name commands: {e}")
        return False