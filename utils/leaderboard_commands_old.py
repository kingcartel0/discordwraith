#!/usr/bin/env python3
"""
Leaderboard Commands - Slash commands for managing and viewing leaderboards
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class LeaderboardCommands(commands.Cog):
    def __init__(self, bot, leaderboard_system):
        self.bot = bot
        self.leaderboard = leaderboard_system
    
    @app_commands.command(name="leaderboard", description="View current leaderboard standings")
    async def leaderboard(self, interaction: discord.Interaction):
        """Display leaderboard with beautiful formatting"""
        try:
            await interaction.response.defer()
            
            # Get real leaderboard data from custom ranking system
            from utils.custom_ranking_system import get_ranking_system
            ranking_system = get_ranking_system(self.bot)
            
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
            await interaction.followup.send("❌ Error displaying leaderboard", ephemeral=True)
    
    @app_commands.command(name="mystats", description="View your personal statistics and rankings")
    async def mystats(self, interaction: discord.Interaction):
        """Show user's personal stats"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Get real user stats from custom ranking system
            from utils.custom_ranking_system import get_ranking_system
            ranking_system = get_ranking_system(self.bot)
            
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
    @app_commands.describe(
        gold_message_role="Role for gold message winners",
        silver_message_role="Role for silver message winners", 
        bronze_message_role="Role for bronze message winners",
        gold_voice_role="Role for gold voice winners",
        silver_voice_role="Role for silver voice winners",
        bronze_voice_role="Role for bronze voice winners"
    )
    @app_commands.default_permissions(administrator=True)
    async def setup_leaderboard(self, interaction: discord.Interaction,
                               gold_message_role: Optional[discord.Role] = None,
                               silver_message_role: Optional[discord.Role] = None,
                               bronze_message_role: Optional[discord.Role] = None,
                               gold_voice_role: Optional[discord.Role] = None,
                               silver_voice_role: Optional[discord.Role] = None,
                               bronze_voice_role: Optional[discord.Role] = None):
        """Setup leaderboard roles and configuration"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Configure roles
            role_configs = [
                ("gold", "messages", gold_message_role),
                ("silver", "messages", silver_message_role),
                ("bronze", "messages", bronze_message_role),
                ("gold", "voice", gold_voice_role),
                ("silver", "voice", silver_voice_role),
                ("bronze", "voice", bronze_voice_role)
            ]
            
            configured_roles = []
            
            for medal_type, category, role in role_configs:
                if role:
                    await self.leaderboard.db.execute("""
                        INSERT INTO leaderboard_roles (guild_id, role_type, category, role_id)
                        VALUES ($1, $2, $3, $4)
                        ON CONFLICT (guild_id, role_type, category)
                        DO UPDATE SET role_id = $4
                    """, interaction.guild.id, medal_type, category, role.id)
                    
                    configured_roles.append(f"{medal_type.capitalize()} {category}: {role.mention}")
            
            embed = discord.Embed(
                title="✅ Leaderboard System Configured",
                description="Daily leaderboard roles have been set up successfully!",
                color=0x00ff41
            )
            
            if configured_roles:
                embed.add_field(
                    name="🏆 Configured Roles",
                    value="\n".join(configured_roles),
                    inline=False
                )
            
            embed.add_field(
                name="ℹ️ How it works",
                value="• Daily at midnight UTC, winners get medals and roles\n"
                      "• Previous day's role holders lose their roles\n"
                      "• Users earn points: 1 per message, 2 per voice minute\n"
                      "• Medal rewards: Gold 50pts, Silver 30pts, Bronze 10pts",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in setup-leaderboard command: {e}")
            await interaction.followup.send("❌ Error configuring leaderboard system", ephemeral=True)
    
    @app_commands.command(name="add-prize", description="Add a prize to the leaderboard store (Admin only)")
    @app_commands.describe(
        name="Name of the prize",
        description="Description of the prize",
        points_cost="Points required to redeem",
        prize_type="Type of prize"
    )
    @app_commands.choices(prize_type=[
        app_commands.Choice(name="Discord Nitro", value="nitro"),
        app_commands.Choice(name="Server Currency", value="currency"),
        app_commands.Choice(name="Special Role", value="role"),
        app_commands.Choice(name="Custom Reward", value="custom")
    ])
    @app_commands.default_permissions(administrator=True)
    async def add_prize(self, interaction: discord.Interaction,
                       name: str, description: str, points_cost: int,
                       prize_type: str, prize_value: str = ""):
        """Add a new prize to the leaderboard store"""
        try:
            await self.leaderboard.db.execute("""
                INSERT INTO leaderboard_prizes 
                (guild_id, prize_name, prize_description, prize_type, prize_value, required_points)
                VALUES ($1, $2, $3, $4, $5, $6)
            """, interaction.guild.id, name, description, prize_type, prize_value, points_cost)
            
            embed = discord.Embed(
                title="🎁 Prize Added Successfully",
                description=f"**{name}** has been added to the leaderboard store!",
                color=0x00ff41
            )
            
            embed.add_field(name="Description", value=description, inline=False)
            embed.add_field(name="Cost", value=f"{points_cost:,} points", inline=True)
            embed.add_field(name="Type", value=prize_type.capitalize(), inline=True)
            
            if prize_value:
                embed.add_field(name="Value", value=prize_value, inline=True)
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error adding prize: {e}")
            await interaction.response.send_message("❌ Error adding prize", ephemeral=True)
    
    @app_commands.command(name="prize-store", description="View available prizes and redeem with points")
    async def prize_store(self, interaction: discord.Interaction):
        """Display the prize store and allow redemption"""
        try:
            # Get available prizes
            prizes = await self.leaderboard.db.fetch("""
                SELECT id, prize_name, prize_description, prize_type, required_points
                FROM leaderboard_prizes
                WHERE guild_id = $1 AND is_active = TRUE
                ORDER BY required_points ASC
            """, interaction.guild.id)
            
            # Get user's points
            user_stats = await self.leaderboard.get_user_stats(interaction.guild.id, interaction.user.id)
            user_points = user_stats.get('total_points', 0)
            
            embed = discord.Embed(
                title="🏪 Leaderboard Prize Store",
                description=f"Your Points: **{user_points:,}**",
                color=0x7289DA
            )
            
            if not prizes:
                embed.add_field(
                    name="No Prizes Available",
                    value="Check back later for exciting rewards!",
                    inline=False
                )
            else:
                for prize in prizes[:10]:  # Show first 10 prizes
                    affordable = "✅" if user_points >= prize['required_points'] else "❌"
                    
                    embed.add_field(
                        name=f"{affordable} {prize['prize_name']}",
                        value=f"{prize['prize_description']}\n**Cost:** {prize['required_points']:,} points",
                        inline=True
                    )
            
            # Create redeem button
            view = PrizeStoreView(self.leaderboard, prizes, user_points)
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error displaying prize store: {e}")
            await interaction.response.send_message("❌ Error loading prize store", ephemeral=True)

class PrizeStoreView(discord.ui.View):
    def __init__(self, leaderboard_system, prizes, user_points):
        super().__init__(timeout=300)
        self.leaderboard = leaderboard_system
        self.prizes = prizes
        self.user_points = user_points
        
        # Add dropdown with affordable prizes
        affordable_prizes = [p for p in prizes if user_points >= p['required_points']]
        if affordable_prizes:
            self.add_item(PrizeSelectDropdown(self.leaderboard, affordable_prizes))
    
    @discord.ui.button(label="Refresh Points", style=discord.ButtonStyle.secondary, emoji="🔄")
    async def refresh_points(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Refresh user's current points"""
        try:
            user_stats = await self.leaderboard.get_user_stats(interaction.guild.id, interaction.user.id)
            new_points = user_stats.get('total_points', 0)
            
            embed = discord.Embed(
                title="🔄 Points Refreshed",
                description=f"Your current points: **{new_points:,}**",
                color=0x00ff41
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            await interaction.response.send_message("❌ Error refreshing points", ephemeral=True)

class PrizeSelectDropdown(discord.ui.Select):
    def __init__(self, leaderboard_system, prizes):
        self.leaderboard = leaderboard_system
        
        options = [
            discord.SelectOption(
                label=prize['prize_name'][:100],
                description=f"{prize['required_points']:,} points - {prize['prize_description'][:50]}",
                value=str(prize['id'])
            )
            for prize in prizes[:25]  # Max 25 options
        ]
        
        super().__init__(placeholder="Select a prize to redeem...", options=options)
    
    async def callback(self, interaction: discord.Interaction):
        """Handle prize redemption"""
        try:
            prize_id = int(self.values[0])
            
            # Get prize details
            prize = await self.leaderboard.db.fetchrow("""
                SELECT * FROM leaderboard_prizes WHERE id = $1
            """, prize_id)
            
            if not prize:
                await interaction.response.send_message("❌ Prize not found", ephemeral=True)
                return
            
            # Check user has enough points
            user_stats = await self.leaderboard.get_user_stats(interaction.guild.id, interaction.user.id)
            user_points = user_stats.get('total_points', 0)
            
            if user_points < prize['required_points']:
                await interaction.response.send_message(
                    f"❌ Insufficient points! You need {prize['required_points']:,} points but only have {user_points:,}",
                    ephemeral=True
                )
                return
            
            # Process redemption
            await self.leaderboard.db.execute("""
                INSERT INTO prize_redemptions (guild_id, user_id, prize_id, points_spent)
                VALUES ($1, $2, $3, $4)
            """, interaction.guild.id, interaction.user.id, prize_id, prize['required_points'])
            
            # Deduct points
            await self.leaderboard.db.execute("""
                UPDATE user_points 
                SET total_points = total_points - $1
                WHERE guild_id = $2 AND user_id = $3
            """, prize['required_points'], interaction.guild.id, interaction.user.id)
            
            embed = discord.Embed(
                title="🎉 Prize Redeemed Successfully!",
                description=f"You've successfully redeemed **{prize['prize_name']}**!",
                color=0x00ff41
            )
            
            embed.add_field(name="Prize", value=prize['prize_description'], inline=False)
            embed.add_field(name="Points Spent", value=f"{prize['required_points']:,}", inline=True)
            embed.add_field(name="Remaining Points", value=f"{user_points - prize['required_points']:,}", inline=True)
            
            embed.set_footer(text="An admin will contact you shortly to deliver your prize!")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Notify admins
            admin_embed = discord.Embed(
                title="🎁 Prize Redemption Alert",
                description=f"{interaction.user.mention} redeemed **{prize['prize_name']}**",
                color=0xff9900
            )
            admin_embed.add_field(name="User", value=f"{interaction.user.display_name} ({interaction.user.id})", inline=True)
            admin_embed.add_field(name="Prize", value=prize['prize_description'], inline=True)
            admin_embed.add_field(name="Points", value=f"{prize['required_points']:,}", inline=True)
            
            # Send to admins or log channel
            for channel in interaction.guild.text_channels:
                if 'admin' in channel.name.lower() or 'log' in channel.name.lower():
                    try:
                        await channel.send(embed=admin_embed)
                        break
                    except:
                        continue
            
        except Exception as e:
            logger.error(f"Error processing prize redemption: {e}")
            await interaction.response.send_message("❌ Error processing redemption", ephemeral=True)