#!/usr/bin/env python3
"""
Clean Leaderboard Commands with Custom Ranking Integration
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class LeaderboardCommands(commands.Cog):
    def __init__(self, bot, leaderboard_system=None):
        self.bot = bot
        self.leaderboard = leaderboard_system

    @app_commands.command(name="leaderboard", description="View the community leaderboard")
    async def leaderboard(self, interaction: discord.Interaction):
        """Display leaderboard with beautiful formatting"""
        try:
            await interaction.response.defer()
            
            # Get real leaderboard data from simple ranking system
            from utils.simple_ranking_system import get_simple_ranking_system
            ranking_system = get_simple_ranking_system(self.bot)
            
            # Get real leaderboard data
            leaderboard_data = await ranking_system.get_leaderboard(interaction.guild.id, 10)
            
            embed = discord.Embed(
                title="🏆 Community Leaderboard",
                description="Top members ranked by activity and engagement",
                color=0xFFD700
            )
            
            if leaderboard_data:
                leaderboard_text = []
                medal_emojis = ["🥇", "🥈", "🥉"] + ["🏅"] * 7
                
                for i, user_data in enumerate(leaderboard_data[:10]):
                    user = interaction.guild.get_member(user_data['user_id'])
                    if user:
                        rank_info = user_data['rank_info']
                        emoji = medal_emojis[i] if i < len(medal_emojis) else "🏅"
                        
                        leaderboard_text.append(
                            f"{emoji} **#{user_data['position']}** {user.display_name}\n"
                            f"   {rank_info['emoji']} {rank_info['name']} • {user_data['total_points']:,} pts"
                        )
                
                if leaderboard_text:
                    # Split into multiple fields if too long
                    field_content = "\n".join(leaderboard_text[:5])
                    embed.add_field(
                        name="🎯 Top 5 Rankings",
                        value=field_content,
                        inline=False
                    )
                    
                    if len(leaderboard_text) > 5:
                        field_content2 = "\n".join(leaderboard_text[5:10])
                        embed.add_field(
                            name="⭐ Next 5 Rankings",
                            value=field_content2,
                            inline=False
                        )
                else:
                    embed.add_field(
                        name="📊 Getting Started",
                        value="No rankings yet! Start chatting and join voice channels to earn points.",
                        inline=False
                    )
            else:
                embed.add_field(
                    name="📊 Getting Started",
                    value="No activity tracked yet! Start earning points by:\n• Sending messages (1 point each)\n• Joining voice channels (2 points per minute)",
                    inline=False
                )
            
            embed.add_field(
                name="🎮 Ranking System",
                value="🆕 Newcomer → 👤 Member → ⚡ Active → 🌟 Contributor → 🔥 Veteran → 💎 Elite → 👑 Legend → 🏆 Master → 🎯 Grandmaster → ⭐ Champion",
                inline=False
            )
            
            embed.set_footer(text="🎯 Earn points: 1 per message, 2 per voice minute • Use /mystats to see your progress")
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in leaderboard command: {e}")
            await interaction.followup.send("❌ Error retrieving leaderboard", ephemeral=True)

    @app_commands.command(name="mystats", description="View your personal statistics and rankings")
    async def mystats(self, interaction: discord.Interaction):
        """Show user's personal stats"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Get real user stats from simple ranking system
            from utils.simple_ranking_system import get_simple_ranking_system
            ranking_system = get_simple_ranking_system(self.bot)
            
            user_data = await ranking_system.get_user_rank_data(interaction.guild.id, interaction.user.id)
            
            if user_data:
                rank_info = user_data['rank_info']
                next_rank = user_data.get('next_rank')
                
                embed = discord.Embed(
                    title=f"📊 {interaction.user.display_name}'s Rank Card",
                    description=f"{rank_info['emoji']} **{rank_info['name']}** (Level {rank_info['level']})",
                    color=int(rank_info['color'][1:], 16)
                )
                
                # Main stats
                embed.add_field(
                    name="🏆 Total Achievement",
                    value=f"**{user_data['total_points']:,} Points**\n📈 Rank #{user_data['rank_position']}",
                    inline=True
                )
                
                # Activity stats
                embed.add_field(
                    name="📊 Activity Stats",
                    value=f"💬 {user_data['total_messages']:,} Messages\n🎤 {user_data['total_voice_minutes']:,} Voice Minutes",
                    inline=True
                )
                
                # Progress to next rank
                if next_rank:
                    progress_text = f"Next: {next_rank['emoji']} **{next_rank['name']}**\n🎯 {next_rank['points_needed']:,} points needed"
                else:
                    progress_text = "🎉 **Maximum Rank Achieved!**\n👑 You've reached Champion status!"
                
                embed.add_field(
                    name="⬆️ Rank Progress",
                    value=progress_text,
                    inline=False
                )
                
                # Generate and attach rank card image
                rank_card = await ranking_system.create_rank_card(interaction.user, interaction.guild.id, user_data)
                if rank_card:
                    embed.set_image(url=f"attachment://{rank_card.filename}")
                    await interaction.followup.send(embed=embed, file=rank_card, ephemeral=True)
                    return
                    
            else:
                embed = discord.Embed(
                    title=f"📊 {interaction.user.display_name}'s Stats",
                    description="🆕 New to the community!",
                    color=0x95a5a6
                )
                
                embed.add_field(
                    name="🎯 Getting Started",
                    value="Start earning points by:\n• Sending messages (1 point each)\n• Joining voice channels (2 points per minute)",
                    inline=False
                )
                
                embed.add_field(
                    name="🏆 Ranking System",
                    value="🆕 Newcomer (0 pts) → 👤 Member (100 pts) → ⚡ Active (500 pts) → 🌟 Contributor (1K pts)",
                    inline=False
                )
            
            embed.set_footer(text="Stats track your community engagement and activity")
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in mystats command: {e}")
            await interaction.followup.send("❌ Error retrieving your stats", ephemeral=True)

    @app_commands.command(name="setup-leaderboard", description="Configure leaderboard system (Admin only)")
    @app_commands.default_permissions(administrator=True)
    async def setup_leaderboard(self, interaction: discord.Interaction):
        """Setup leaderboard configuration"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            embed = discord.Embed(
                title="⚙️ Leaderboard Configuration",
                description="Leaderboard system is automatically active with the following features:",
                color=0x7289DA
            )
            
            embed.add_field(
                name="🎯 Point System",
                value="• 1 point per message sent\n• 2 points per minute in voice chat\n• Automatic rank progression",
                inline=False
            )
            
            embed.add_field(
                name="🏆 Ranking Levels",
                value="10 ranks from Newcomer to Champion\nCustom rank cards with images\nAutomatic rank up celebrations",
                inline=False
            )
            
            embed.add_field(
                name="📊 Available Commands",
                value="/leaderboard - View community rankings\n/mystats - View personal rank card",
                inline=False
            )
            
            embed.set_footer(text="System is active and tracking user activity automatically")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in setup-leaderboard command: {e}")
            await interaction.followup.send("❌ Error setting up leaderboard", ephemeral=True)

    @app_commands.command(name="add-prize", description="Add a prize to the prize store (Admin only)")
    @app_commands.default_permissions(administrator=True)
    async def add_prize(self, interaction: discord.Interaction):
        """Add prize to store"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            embed = discord.Embed(
                title="🎁 Prize System",
                description="Prize system placeholder - can be enhanced with specific rewards",
                color=0xFFD700
            )
            
            embed.add_field(
                name="Future Features",
                value="• Point-based prize redemption\n• Custom rewards\n• Role assignments\n• Special perks",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in add-prize command: {e}")
            await interaction.followup.send("❌ Error adding prize", ephemeral=True)

    @app_commands.command(name="prize-store", description="View available prizes")
    async def prize_store(self, interaction: discord.Interaction):
        """View prize store"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            embed = discord.Embed(
                title="🛍️ Prize Store",
                description="Prize store coming soon! Keep earning points to unlock rewards.",
                color=0xFFD700
            )
            
            embed.add_field(
                name="Current Status",
                value="Store is being prepared with exciting rewards!\nKeep climbing the ranks to earn redemption points.",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in prize-store command: {e}")
            await interaction.followup.send("❌ Error accessing prize store", ephemeral=True)

async def setup(bot):
    """Setup function for the cog"""
    await bot.add_cog(LeaderboardCommands(bot))