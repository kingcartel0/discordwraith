#!/usr/bin/env python3
"""
Lunar Client Discord Views and Modals
"""

import discord
from typing import Optional
from utils.lunar_client_monitor import LunarClientMonitor

class LunarClientSettingsView(discord.ui.View):
    def __init__(self, lunar_monitor: LunarClientMonitor, guild_id: int):
        super().__init__(timeout=300)
        self.lunar_monitor = lunar_monitor
        self.guild_id = guild_id
        self.config = lunar_monitor.get_guild_config(guild_id)
    
    @discord.ui.button(label='🛒 Shop Updates', style=discord.ButtonStyle.secondary, custom_id='toggle_shop')
    async def toggle_shop_updates(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.defer(ephemeral=True)
            
            current_setting = self.config.get('shop_updates', True) if self.config else True
            new_setting = not current_setting
            
            success = self.lunar_monitor.toggle_update_type(self.guild_id, 'shop', new_setting)
            
            if success:
                self.config = self.lunar_monitor.get_guild_config(self.guild_id)
                status = "enabled" if new_setting else "disabled"
                button.style = discord.ButtonStyle.success if new_setting else discord.ButtonStyle.secondary
                
                embed = discord.Embed(
                    title="✅ Shop Updates Updated",
                    description=f"Shop updates are now **{status}**",
                    color=discord.Color.green()
                )
                
                await interaction.edit_original_response(embed=embed, view=self)
            else:
                embed = discord.Embed(
                    title="❌ Update Failed",
                    description="Failed to update shop updates setting",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"An error occurred: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label='🔄 Version Updates', style=discord.ButtonStyle.secondary, custom_id='toggle_version')
    async def toggle_version_updates(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.defer(ephemeral=True)
            
            current_setting = self.config.get('version_updates', True) if self.config else True
            new_setting = not current_setting
            
            success = self.lunar_monitor.toggle_update_type(self.guild_id, 'version', new_setting)
            
            if success:
                self.config = self.lunar_monitor.get_guild_config(self.guild_id)
                status = "enabled" if new_setting else "disabled"
                button.style = discord.ButtonStyle.success if new_setting else discord.ButtonStyle.secondary
                
                embed = discord.Embed(
                    title="✅ Version Updates Updated",
                    description=f"Version updates are now **{status}**",
                    color=discord.Color.green()
                )
                
                await interaction.edit_original_response(embed=embed, view=self)
            else:
                embed = discord.Embed(
                    title="❌ Update Failed",
                    description="Failed to update version updates setting",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"An error occurred: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label='📢 Announcements', style=discord.ButtonStyle.secondary, custom_id='toggle_announcements')
    async def toggle_announcement_updates(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.defer(ephemeral=True)
            
            current_setting = self.config.get('announcement_updates', True) if self.config else True
            new_setting = not current_setting
            
            success = self.lunar_monitor.toggle_update_type(self.guild_id, 'announcement', new_setting)
            
            if success:
                self.config = self.lunar_monitor.get_guild_config(self.guild_id)
                status = "enabled" if new_setting else "disabled"
                button.style = discord.ButtonStyle.success if new_setting else discord.ButtonStyle.secondary
                
                embed = discord.Embed(
                    title="✅ Announcements Updated",
                    description=f"Announcement updates are now **{status}**",
                    color=discord.Color.green()
                )
                
                await interaction.edit_original_response(embed=embed, view=self)
            else:
                embed = discord.Embed(
                    title="❌ Update Failed",
                    description="Failed to update announcement updates setting",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"An error occurred: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label='📰 News Updates', style=discord.ButtonStyle.secondary, custom_id='toggle_news')
    async def toggle_news_updates(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.defer(ephemeral=True)
            
            current_setting = self.config.get('news_updates', True) if self.config else True
            new_setting = not current_setting
            
            success = self.lunar_monitor.toggle_update_type(self.guild_id, 'news', new_setting)
            
            if success:
                self.config = self.lunar_monitor.get_guild_config(self.guild_id)
                status = "enabled" if new_setting else "disabled"
                button.style = discord.ButtonStyle.success if new_setting else discord.ButtonStyle.secondary
                
                embed = discord.Embed(
                    title="✅ News Updates Updated",
                    description=f"News updates are now **{status}**",
                    color=discord.Color.green()
                )
                
                await interaction.edit_original_response(embed=embed, view=self)
            else:
                embed = discord.Embed(
                    title="❌ Update Failed",
                    description="Failed to update news updates setting",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"An error occurred: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label='📊 Statistics', style=discord.ButtonStyle.primary, custom_id='view_stats')
    async def view_statistics(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.defer(ephemeral=True)
            
            stats = self.lunar_monitor.get_update_stats(self.guild_id)
            
            embed = discord.Embed(
                title="📊 Lunar Client Update Statistics",
                color=discord.Color.from_rgb(139, 69, 255),
                timestamp=discord.utils.utcnow()
            )
            
            embed.add_field(
                name="📈 Total Updates Tracked",
                value=f"{stats['total_updates']} updates",
                inline=True
            )
            
            if stats['by_type']:
                type_stats = "\n".join([
                    f"• {update_type.title()}: {count}"
                    for update_type, count in stats['by_type'].items()
                ])
                embed.add_field(
                    name="📋 By Type",
                    value=type_stats,
                    inline=True
                )
            
            if stats['recent']:
                recent_updates = "\n".join([
                    f"• {title[:30]}..."
                    for _, title, _ in stats['recent'][:5]
                ])
                embed.add_field(
                    name="🕒 Recent Updates",
                    value=recent_updates,
                    inline=False
                )
            
            embed.set_thumbnail(url="https://lunarclient.com/favicon.ico")
            embed.set_footer(text="Lunar Client Monitor Statistics")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"Failed to load statistics: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class LunarClientTestView(discord.ui.View):
    def __init__(self, lunar_monitor: LunarClientMonitor, guild_id: int):
        super().__init__(timeout=300)
        self.lunar_monitor = lunar_monitor
        self.guild_id = guild_id
    
    @discord.ui.button(label='🛒 Test Shop Update', style=discord.ButtonStyle.secondary, custom_id='test_shop')
    async def test_shop_update(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Create a test shop update embed
            embed = discord.Embed(
                title="🛒 Lunar Client Shop Update (TEST)",
                color=discord.Color.from_rgb(139, 69, 255),
                timestamp=discord.utils.utcnow()
            )
            
            embed.set_thumbnail(url="https://lunarclient.com/favicon.ico")
            
            embed.add_field(
                name="🆕 New Items",
                value="• **Galaxy Cloak** - 1,200 coins (Legendary)\n• **Neon Wings** - 800 coins (Epic)",
                inline=False
            )
            
            embed.add_field(
                name="🔄 Updated Items", 
                value="• **Dragon Armor** - Price reduced\n• **Fire Sword** - New variant added",
                inline=False
            )
            
            embed.set_footer(text="Lunar Client Shop Monitor (TEST)", icon_url="https://lunarclient.com/favicon.ico")
            
            config = self.lunar_monitor.get_guild_config(self.guild_id)
            if config and config.get('updates_channel_id'):
                guild = interaction.guild
                channel = guild.get_channel(config['updates_channel_id'])
                if channel:
                    await channel.send(embed=embed)
                    
                    success_embed = discord.Embed(
                        title="✅ Test Sent",
                        description=f"Test shop update sent to {channel.mention}",
                        color=discord.Color.green()
                    )
                    await interaction.followup.send(embed=success_embed, ephemeral=True)
                else:
                    error_embed = discord.Embed(
                        title="❌ Channel Not Found",
                        description="The configured updates channel could not be found",
                        color=discord.Color.red()
                    )
                    await interaction.followup.send(embed=error_embed, ephemeral=True)
            else:
                error_embed = discord.Embed(
                    title="❌ No Channel Configured",
                    description="Please configure an updates channel first",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=error_embed, ephemeral=True)
                
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"Failed to send test update: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label='🔥 Test Version Update', style=discord.ButtonStyle.secondary, custom_id='test_version')
    async def test_version_update(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Create a test version update embed
            embed = discord.Embed(
                title="🔥 Lunar Client Version Update (TEST)",
                description="**Version 1.21.0** is now available!",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            
            embed.set_thumbnail(url="https://lunarclient.com/favicon.ico")
            
            embed.add_field(
                name="📋 Changelog",
                value="• Added new cosmetics system\n• Fixed performance issues\n• Improved mod compatibility\n• Bug fixes and optimizations",
                inline=False
            )
            
            embed.add_field(
                name="⬇️ Download",
                value="[Download Now](https://lunarclient.com/download)",
                inline=False
            )
            
            embed.set_footer(text="Lunar Client Updates (TEST)", icon_url="https://lunarclient.com/favicon.ico")
            
            config = self.lunar_monitor.get_guild_config(self.guild_id)
            if config and config.get('updates_channel_id'):
                guild = interaction.guild
                channel = guild.get_channel(config['updates_channel_id'])
                if channel:
                    await channel.send(embed=embed)
                    
                    success_embed = discord.Embed(
                        title="✅ Test Sent",
                        description=f"Test version update sent to {channel.mention}",
                        color=discord.Color.green()
                    )
                    await interaction.followup.send(embed=success_embed, ephemeral=True)
                else:
                    error_embed = discord.Embed(
                        title="❌ Channel Not Found", 
                        description="The configured updates channel could not be found",
                        color=discord.Color.red()
                    )
                    await interaction.followup.send(embed=error_embed, ephemeral=True)
            else:
                error_embed = discord.Embed(
                    title="❌ No Channel Configured",
                    description="Please configure an updates channel first",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=error_embed, ephemeral=True)
                
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"Failed to send test update: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(label='📢 Test Announcement', style=discord.ButtonStyle.secondary, custom_id='test_announcement')
    async def test_announcement(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Create a test announcement embed
            embed = discord.Embed(
                title="📢 Summer Sale Event!",
                description="Get ready for the biggest Lunar Client sale of the year! Up to 50% off all cosmetics.",
                color=discord.Color.orange(),
                timestamp=discord.utils.utcnow()
            )
            
            embed.set_thumbnail(url="https://lunarclient.com/favicon.ico")
            
            embed.add_field(
                name="🎁 What's Included",
                value="• All cloaks and wings\n• Exclusive summer items\n• Limited-time bundles",
                inline=False
            )
            
            embed.add_field(
                name="🔗 Learn More",
                value="[View Full Announcement](https://lunarclient.com/announcements)",
                inline=False
            )
            
            embed.set_footer(text="Lunar Client Announcements (TEST)", icon_url="https://lunarclient.com/favicon.ico")
            
            config = self.lunar_monitor.get_guild_config(self.guild_id)
            if config and config.get('updates_channel_id'):
                guild = interaction.guild
                channel = guild.get_channel(config['updates_channel_id'])
                if channel:
                    await channel.send(embed=embed)
                    
                    success_embed = discord.Embed(
                        title="✅ Test Sent",
                        description=f"Test announcement sent to {channel.mention}",
                        color=discord.Color.green()
                    )
                    await interaction.followup.send(embed=success_embed, ephemeral=True)
                else:
                    error_embed = discord.Embed(
                        title="❌ Channel Not Found",
                        description="The configured updates channel could not be found",
                        color=discord.Color.red()
                    )
                    await interaction.followup.send(embed=error_embed, ephemeral=True)
            else:
                error_embed = discord.Embed(
                    title="❌ No Channel Configured",
                    description="Please configure an updates channel first",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=error_embed, ephemeral=True)
                
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"Failed to send test announcement: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.followup.send(embed=embed, ephemeral=True)