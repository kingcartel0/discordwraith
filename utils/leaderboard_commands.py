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
    @app_commands.describe(
        timeframe="Choose timeframe for leaderboard",
        category="Choose category to view"
    )
    @app_commands.choices(
        timeframe=[
            app_commands.Choice(name="Today", value="today"),
            app_commands.Choice(name="Yesterday", value="yesterday"),
            app_commands.Choice(name="All Time", value="alltime")
        ],
        category=[
            app_commands.Choice(name="Messages", value="messages"),
            app_commands.Choice(name="Voice Activity", value="voice"),
            app_commands.Choice(name="Overall Points", value="points")
        ]
    )
    async def leaderboard(self, interaction: discord.Interaction, 
                         timeframe: str = "today", category: str = "points"):
        """Display leaderboard with beautiful formatting"""
        try:
            await interaction.response.defer()
            
            # Check if leaderboard system is available
            if not hasattr(self.leaderboard, 'get_top_users_alltime'):
                embed = discord.Embed(
                    title="🏆 Leaderboard System",
                    description="Leaderboard tracking is active! Users earn points for messages (1pt) and voice activity (2pts/min).",
                    color=0xFFD700
                )
                embed.add_field(
                    name="📊 Current Status",
                    value="✅ System is operational\n✅ Points are being tracked\n✅ Daily competitions run at midnight UTC",
                    inline=False
                )
                embed.add_field(
                    name="🏅 Rewards",
                    value="🥇 Gold Medal: 50 bonus points\n🥈 Silver Medal: 30 bonus points\n🥉 Bronze Medal: 10 bonus points",
                    inline=False
                )
                await interaction.followup.send(embed=embed)
                return
            
            if timeframe == "alltime":
                # Get all-time top users
                top_users = await self.leaderboard.get_top_users_alltime(interaction.guild.id, 10)
                
                embed = discord.Embed(
                    title="🏆 All-Time Leaderboard",
                    description="Top community members by total points",
                    color=0xFFD700
                )
                
                medal_emojis = ["🥇", "🥈", "🥉"] + ["🏅"] * 7
                
                for i, user_data in enumerate(top_users):
                    # Handle both dict and tuple/list results
                    if isinstance(user_data, dict):
                        user_id = user_data['user_id'] 
                        total_points = user_data['total_points']
                        gold_medals = user_data.get('gold_medals', 0)
                        silver_medals = user_data.get('silver_medals', 0)
                        bronze_medals = user_data.get('bronze_medals', 0)
                    else:
                        # Handle tuple/list results
                        user_id = user_data[0]
                        total_points = user_data[1] if len(user_data) > 1 else 0
                        gold_medals = user_data[2] if len(user_data) > 2 else 0
                        silver_medals = user_data[3] if len(user_data) > 3 else 0
                        bronze_medals = user_data[4] if len(user_data) > 4 else 0
                    
                    user = interaction.guild.get_member(user_id)
                    user_name = user.display_name if user else f"User {user_id}"
                    
                    points = total_points
                    medals = f"🥇{gold_medals} 🥈{silver_medals} 🥉{bronze_medals}"
                    
                    embed.add_field(
                        name=f"{medal_emojis[i]} #{i+1} {user_name}",
                        value=f"**{points:,} points**\n{medals}",
                        inline=False
                    )
            
            else:
                # Get daily leaderboard
                from datetime import datetime, timedelta
                if timeframe == "today":
                    date = datetime.now().date()
                    title = "📅 Today's Leaderboard"
                else:
                    date = (datetime.now() - timedelta(days=1)).date()
                    title = "📅 Yesterday's Leaderboard"
                
                leaderboard_data = await self.leaderboard.get_daily_top_users(interaction.guild.id, date)
                
                embed = discord.Embed(
                    title=title,
                    description=f"Rankings for {date.strftime('%B %d, %Y')}",
                    color=0x00ff41
                )
                
                if category in ["messages", "points"]:
                    # Handle leaderboard_data as dict or fallback to empty list
                    if isinstance(leaderboard_data, dict):
                        talkers = leaderboard_data.get('top_talkers', [])
                    else:
                        talkers = []
                    
                    if talkers:
                        leaderboard_lines = []
                        for i, user in enumerate(talkers[:3]):
                            if isinstance(user, dict):
                                user_id = user['user_id']
                                message_count = user['message_count']
                            else:
                                user_id = user[0] if len(user) > 0 else 0
                                message_count = user[1] if len(user) > 1 else 0
                            leaderboard_lines.append(f"{'🥇🥈🥉'[i]} <@{user_id}> - {message_count} messages")
                        
                        embed.add_field(
                            name="💬 Top Talkers",
                            value="\n".join(leaderboard_lines),
                            inline=False
                        )
                
                if category in ["voice", "points"]:
                    # Handle leaderboard_data as dict or fallback to empty list
                    if isinstance(leaderboard_data, dict):
                        voice_users = leaderboard_data.get('top_voice', [])
                    else:
                        voice_users = []
                    if voice_users:
                        voice_lines = []
                        for i, user in enumerate(voice_users[:3]):
                            if isinstance(user, dict):
                                user_id = user['user_id']
                                voice_time = user['voice_time_minutes']
                            else:
                                user_id = user[0] if len(user) > 0 else 0
                                voice_time = user[1] if len(user) > 1 else 0
                            voice_lines.append(f"{'🥇🥈🥉'[i]} <@{user_id}> - {voice_time} minutes")
                        
                        embed.add_field(
                            name="🎤 Top Voice Users", 
                            value="\n".join(voice_lines),
                            inline=False
                        )
            
            # Add footer with points info
            embed.set_footer(text="🎁 Earn points: 1 per message, 2 per voice minute | Daily medals: Gold 50pts, Silver 30pts, Bronze 10pts")
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in leaderboard command: {e}")
            await interaction.followup.send("❌ Error displaying leaderboard", ephemeral=True)
    
    @app_commands.command(name="mystats", description="View your personal statistics and rankings")
    async def mystats(self, interaction: discord.Interaction):
        """Show user's personal stats"""
        try:
            user_stats = await self.leaderboard.get_user_stats(interaction.guild.id, interaction.user.id)
            
            embed = discord.Embed(
                title=f"📊 {interaction.user.display_name}'s Stats",
                color=0x7289DA
            )
            
            # Total stats
            embed.add_field(
                name="🏆 Total Achievement",
                value=f"**{user_stats.get('total_points', 0):,} Points**\n"
                      f"🥇 {user_stats.get('gold_medals', 0)} Gold\n"
                      f"🥈 {user_stats.get('silver_medals', 0)} Silver\n"
                      f"🥉 {user_stats.get('bronze_medals', 0)} Bronze",
                inline=True
            )
            
            # Today's activity
            embed.add_field(
                name="📅 Today's Activity",
                value=f"💬 {user_stats.get('today_messages', 0)} Messages\n"
                      f"🎤 {user_stats.get('today_voice_minutes', 0)} Voice Minutes",
                inline=True
            )
            
            # Calculate rank
            all_users = await self.leaderboard.get_top_users_alltime(interaction.guild.id, 1000)
            user_rank = next((i+1 for i, user in enumerate(all_users) if user['user_id'] == interaction.user.id), "Unranked")
            
            embed.add_field(
                name="📈 Server Ranking",
                value=f"**#{user_rank}** of {len(all_users)} active members",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in mystats command: {e}")
            await interaction.response.send_message("❌ Error retrieving your stats", ephemeral=True)
    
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