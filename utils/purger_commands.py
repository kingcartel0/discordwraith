"""
AutoPurger Commands - Bundled message deletion functionality
"""

import discord
from discord.ext import commands
from utils.auto_purger import AutoPurger, PurgeMode, FilterType
import asyncio

class PurgerView(discord.ui.View):
    def __init__(self, purger_system, channel_id, guild_id):
        super().__init__(timeout=300)
        self.purger_system = purger_system
        self.channel_id = channel_id
        self.guild_id = guild_id
    
    @discord.ui.button(label="🔧 Setup Auto Purge", style=discord.ButtonStyle.primary)
    async def setup_purger(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = PurgerSetupModal(self.purger_system, self.channel_id, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="🗑️ Manual Purge", style=discord.ButtonStyle.secondary)
    async def manual_purge(self, interaction: discord.Interaction, button: discord.ui.Button):
        modal = ManualPurgeModal(self.purger_system, self.channel_id, self.guild_id)
        await interaction.response.send_modal(modal)
    
    @discord.ui.button(label="⏹️ Stop Auto Purge", style=discord.ButtonStyle.danger)
    async def stop_purger(self, interaction: discord.Interaction, button: discord.ui.Button):
        success = await self.purger_system.stop_purger(self.channel_id)
        
        if success:
            embed = discord.Embed(
                title="✅ Auto Purge Stopped",
                description="Auto purge has been stopped in this channel.",
                color=discord.Color.green()
            )
        else:
            embed = discord.Embed(
                title="❌ No Auto Purge Active",
                description="No active auto purge found in this channel.",
                color=discord.Color.red()
            )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @discord.ui.button(label="📊 Purge Stats", style=discord.ButtonStyle.secondary)
    async def purge_stats(self, interaction: discord.Interaction, button: discord.ui.Button):
        stats = await self.purger_system.get_purger_stats(self.channel_id)
        
        embed = discord.Embed(
            title="📊 Purge Statistics",
            color=discord.Color.blue()
        )
        
        if stats:
            embed.add_field(
                name="Auto Purged Messages",
                value=f"{stats.get('auto_purged_messages', 0):,}",
                inline=True
            )
            embed.add_field(
                name="Manual Purge Sessions",
                value=f"{stats.get('manual_purge_sessions', 0):,}",
                inline=True
            )
            embed.add_field(
                name="Manual Purged Messages",
                value=f"{stats.get('manual_purged_messages', 0):,}",
                inline=True
            )
            
            if stats.get('last_auto_purge'):
                embed.add_field(
                    name="Last Auto Purge",
                    value=f"<t:{int(stats['last_auto_purge'].timestamp())}:R>",
                    inline=True
                )
            
            if stats.get('last_manual_purge'):
                embed.add_field(
                    name="Last Manual Purge",
                    value=f"<t:{int(stats['last_manual_purge'].timestamp())}:R>",
                    inline=True
                )
        else:
            embed.description = "No purge activity recorded for this channel."
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

class PurgerSetupModal(discord.ui.Modal):
    def __init__(self, purger_system, channel_id, guild_id):
        super().__init__(title="Setup Auto Purge")
        self.purger_system = purger_system
        self.channel_id = channel_id
        self.guild_id = guild_id
    
    delete_after = discord.ui.TextInput(
        label="Delete After (seconds)",
        placeholder="300",
        default="300",
        max_length=6,
        required=True
    )
    
    purge_mode = discord.ui.TextInput(
        label="Mode (sequential/interval)",
        placeholder="sequential",
        default="sequential",
        max_length=20,
        required=True
    )
    
    filters = discord.ui.TextInput(
        label="Filters (comma-separated)",
        placeholder="bots,attachments,links",
        style=discord.TextStyle.paragraph,
        max_length=500,
        required=False
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            delete_after_seconds = int(self.delete_after.value)
            
            # Parse purge mode
            mode_str = self.purge_mode.value.lower()
            if mode_str == "sequential":
                mode = PurgeMode.SEQUENTIAL
            elif mode_str == "interval":
                mode = PurgeMode.INTERVAL
            else:
                mode = PurgeMode.SEQUENTIAL
            
            # Parse filters
            filters_dict = {}
            if self.filters.value:
                filter_list = [f.strip().lower() for f in self.filters.value.split(",")]
                for filter_name in filter_list:
                    if filter_name in ["bots", "attachments", "embeds", "links", "mentions", "emojis", "pinned"]:
                        filters_dict[filter_name] = {"enabled": True}
            
            # If no filters specified, default to all messages
            if not filters_dict:
                filters_dict = {"content": {"enabled": True, "keywords": []}}
            
            success = await self.purger_system.setup_purger(
                channel_id=self.channel_id,
                guild_id=self.guild_id,
                purge_mode=mode,
                delete_after_seconds=delete_after_seconds,
                filters=filters_dict,
                user_id=interaction.user.id
            )
            
            if success:
                embed = discord.Embed(
                    title="✅ Auto Purge Setup Complete",
                    description="Auto purge has been configured and started.",
                    color=discord.Color.green()
                )
                embed.add_field(name="Delete After", value=f"{delete_after_seconds} seconds", inline=True)
                embed.add_field(name="Mode", value=mode.value.title(), inline=True)
                embed.add_field(name="Filters", value=", ".join(filters_dict.keys()) if filters_dict else "All messages", inline=True)
            else:
                embed = discord.Embed(
                    title="❌ Setup Failed",
                    description="Failed to setup auto purge. Please try again.",
                    color=discord.Color.red()
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Input",
                description="Please enter a valid number for delete time.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description=f"An error occurred: {str(e)}",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)

class ManualPurgeModal(discord.ui.Modal):
    def __init__(self, purger_system, channel_id, guild_id):
        super().__init__(title="Manual Purge Messages")
        self.purger_system = purger_system
        self.channel_id = channel_id
        self.guild_id = guild_id
    
    amount = discord.ui.TextInput(
        label="Number of Messages to Delete",
        placeholder="100",
        default="100",
        max_length=4,
        required=True
    )
    
    filters = discord.ui.TextInput(
        label="Filters (optional)",
        placeholder="bots,attachments,links",
        max_length=500,
        required=False
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        try:
            amount = int(self.amount.value)
            
            # Limit to 1000 messages max
            if amount > 1000:
                amount = 1000
            
            # Parse filters
            filters_dict = {}
            if self.filters.value:
                filter_list = [f.strip().lower() for f in self.filters.value.split(",")]
                for filter_name in filter_list:
                    if filter_name in ["bots", "attachments", "embeds", "links", "mentions", "emojis", "pinned"]:
                        filters_dict[filter_name] = {"enabled": True}
            
            # Defer response as this might take a while
            await interaction.response.defer(ephemeral=True)
            
            # Get channel
            channel = interaction.guild.get_channel(self.channel_id)
            if not channel:
                embed = discord.Embed(
                    title="❌ Channel Not Found",
                    description="Could not find the channel to purge.",
                    color=discord.Color.red()
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Perform manual purge
            deleted_count = await self.purger_system.manual_purge(
                channel=channel,
                amount=amount,
                filters=filters_dict if filters_dict else None,
                user_id=interaction.user.id
            )
            
            embed = discord.Embed(
                title="✅ Manual Purge Complete",
                description=f"Successfully deleted {deleted_count:,} messages.",
                color=discord.Color.green()
            )
            embed.add_field(name="Requested", value=f"{amount:,} messages", inline=True)
            embed.add_field(name="Deleted", value=f"{deleted_count:,} messages", inline=True)
            
            if filters_dict:
                embed.add_field(name="Filters Applied", value=", ".join(filters_dict.keys()), inline=True)
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except ValueError:
            embed = discord.Embed(
                title="❌ Invalid Input",
                description="Please enter a valid number of messages to delete.",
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

async def setup_purger_commands(bot):
    """Setup auto purger commands"""
    
    # Initialize purger system
    purger_system = AutoPurger(bot)
    await purger_system.load_active_purgers()
    
    # Note: Message event listener will be integrated into main bot.py on_message handler
    
    @bot.tree.command(name="purge", description="Interactive message deletion with enhanced UI")
    async def purge_command(interaction: discord.Interaction):
        """Interactive message deletion with enhanced UI"""
        
        # Check permissions
        if not interaction.user.guild_permissions.manage_messages:
            embed = discord.Embed(
                title="❌ Insufficient Permissions",
                description="You need the **Manage Messages** permission to use purge commands.",
                color=discord.Color.red()
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Import the enhanced UI
        from utils.purger_ui_views import PurgerMainView, create_purger_embed
        
        # Create the enhanced control panel
        view = PurgerMainView(purger_system, interaction.guild.id)
        embed = create_purger_embed()
        
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
    
    return purger_system