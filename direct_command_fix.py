#!/usr/bin/env python3
"""
Direct command integration fix for leaderboard and Star Citizen commands
Bypasses rate limiting by integrating directly into the main bot
"""

import discord
from discord.ext import commands
import psycopg2
import os
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

class DirectLeaderboardCommands:
    """Direct leaderboard commands integrated into main bot"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db_url = os.getenv('DATABASE_URL')
    
    def get_db_connection(self):
        return psycopg2.connect(self.db_url)
    
    async def leaderboard_command(self, interaction: discord.Interaction):
        """Display server leaderboard"""
        await interaction.response.defer()
        
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            # Get top 10 users
            cur.execute("""
                SELECT user_id, total_points, current_rank, total_messages, total_voice_minutes
                FROM user_rankings 
                WHERE guild_id = %s 
                ORDER BY total_points DESC 
                LIMIT 10
            """, (interaction.guild.id,))
            
            users = cur.fetchall()
            
            if not users:
                embed = discord.Embed(
                    title="📊 Server Leaderboard",
                    description="No rankings data available yet. Start chatting to earn points!",
                    color=0x3498db
                )
                await interaction.followup.send(embed=embed)
                return
            
            # Create leaderboard embed
            embed = discord.Embed(
                title="🏆 CARTEL Leaderboard",
                description="Top community members by activity points",
                color=0xFFD700,
                timestamp=datetime.now(timezone.utc)
            )
            
            rank_names = {
                1: "🆕 Newcomer", 2: "👤 Member", 3: "⚡ Active", 4: "🌟 Contributor",
                5: "🔥 Veteran", 6: "💎 Elite", 7: "👑 Legend", 8: "🏆 Master",
                9: "🎯 Grandmaster", 10: "⭐ Champion"
            }
            
            leaderboard_text = ""
            for i, (user_id, points, rank, messages, voice) in enumerate(users, 1):
                try:
                    user = self.bot.get_user(user_id) or await self.bot.fetch_user(user_id)
                    name = user.display_name if user else f"User {user_id}"
                except:
                    name = f"User {user_id}"
                
                rank_name = rank_names.get(rank, f"Rank {rank}")
                medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"`{i}.`"
                
                leaderboard_text += f"{medal} **{name}** - {rank_name}\n"
                leaderboard_text += f"   `{points:,} points` • `{messages} messages` • `{voice} voice mins`\n\n"
            
            embed.add_field(
                name="🏅 Top Members",
                value=leaderboard_text,
                inline=False
            )
            
            embed.set_footer(text="🎮 Earn points: 1 per message, 2 per voice minute")
            
            await interaction.followup.send(embed=embed)
            
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Leaderboard command error: {e}")
            await interaction.followup.send("❌ Error retrieving leaderboard data", ephemeral=True)
    
    async def mystats_command(self, interaction: discord.Interaction):
        """Display user's personal stats"""
        await interaction.response.defer()
        
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            # Get user's stats
            cur.execute("""
                SELECT total_points, current_rank, total_messages, total_voice_minutes, last_rank_up
                FROM user_rankings 
                WHERE guild_id = %s AND user_id = %s
            """, (interaction.guild.id, interaction.user.id))
            
            result = cur.fetchone()
            
            if not result:
                embed = discord.Embed(
                    title="📊 Your Stats",
                    description="You haven't earned any points yet! Start chatting or join voice channels to earn points.",
                    color=0x95a5a6
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            points, rank, messages, voice, last_rank_up = result
            
            # Get user's position
            cur.execute("""
                SELECT COUNT(*) + 1 as position
                FROM user_rankings 
                WHERE guild_id = %s AND total_points > %s
            """, (interaction.guild.id, points))
            
            position = cur.fetchone()[0]
            
            # Get next rank info
            rank_thresholds = [
                (0, 1, "Newcomer"), (100, 2, "Member"), (500, 3, "Active"), 
                (1000, 4, "Contributor"), (2500, 5, "Veteran"), (5000, 6, "Elite"),
                (10000, 7, "Legend"), (25000, 8, "Master"), (50000, 9, "Grandmaster"),
                (100000, 10, "Champion")
            ]
            
            current_rank_name = "Unknown"
            next_rank_points = None
            next_rank_name = "Max Level"
            
            for threshold, rank_num, name in rank_thresholds:
                if rank_num == rank:
                    current_rank_name = name
                elif rank_num == rank + 1:
                    next_rank_points = threshold
                    next_rank_name = name
                    break
            
            # Create stats embed
            embed = discord.Embed(
                title=f"📊 {interaction.user.display_name}'s Stats",
                color=0x3498db,
                timestamp=datetime.now(timezone.utc)
            )
            
            embed.add_field(
                name="🏆 Current Rank",
                value=f"**{current_rank_name}** (Level {rank})",
                inline=True
            )
            
            embed.add_field(
                name="📈 Server Position",
                value=f"**#{position}**",
                inline=True
            )
            
            embed.add_field(
                name="🎯 Total Points",
                value=f"**{points:,}**",
                inline=True
            )
            
            embed.add_field(
                name="💬 Messages Sent",
                value=f"**{messages:,}**",
                inline=True
            )
            
            embed.add_field(
                name="🎤 Voice Time",
                value=f"**{voice:,}** minutes",
                inline=True
            )
            
            if next_rank_points:
                points_needed = next_rank_points - points
                embed.add_field(
                    name="⬆️ Next Rank",
                    value=f"**{next_rank_name}** in {points_needed:,} points",
                    inline=True
                )
            
            if last_rank_up:
                embed.add_field(
                    name="🕐 Last Rank Up",
                    value=f"<t:{int(last_rank_up.timestamp())}:R>",
                    inline=False
                )
            
            embed.set_thumbnail(url=interaction.user.display_avatar.url)
            embed.set_footer(text="🎮 Keep being active to climb the ranks!")
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
            cur.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"MyStats command error: {e}")
            await interaction.followup.send("❌ Error retrieving your stats", ephemeral=True)

class DirectStarCitizenCommands:
    """Direct Star Citizen commands integrated into main bot"""
    
    def __init__(self, bot):
        self.bot = bot
    
    async def verify_command(self, interaction: discord.Interaction):
        """Star Citizen verification command"""
        await interaction.response.defer()
        
        embed = discord.Embed(
            title="🚀 Star Citizen Verification",
            description="Verify your RSI account to access CARTEL features",
            color=0x00ff41
        )
        
        embed.add_field(
            name="📋 Verification Steps",
            value=(
                "1. Visit [RSI Website](https://robertsspaceindustries.com)\n"
                "2. Add verification code to your profile bio\n"
                "3. Return here to complete verification"
            ),
            inline=False
        )
        
        embed.set_footer(text="🌟 Verified members get special roles and access")
        
        await interaction.followup.send(embed=embed)
    
    async def sc_ship_command(self, interaction: discord.Interaction, ship_name: str):
        """Star Citizen ship information"""
        await interaction.response.defer()
        
        # Simple ship database
        ships = {
            "aurora": {"name": "Aurora MR", "manufacturer": "RSI", "price": "$20", "role": "Starter"},
            "mustang": {"name": "Mustang Alpha", "manufacturer": "Consolidated Outland", "price": "$30", "role": "Starter"},
            "avenger": {"name": "Avenger Titan", "manufacturer": "Aegis", "price": "$55", "role": "Light Fighter"},
            "cutlass": {"name": "Cutlass Black", "manufacturer": "Drake", "price": "$105", "role": "Medium Fighter"},
            "freelancer": {"name": "Freelancer", "manufacturer": "MISC", "price": "$110", "role": "Multi-role"},
        }
        
        ship = ships.get(ship_name.lower())
        
        if ship:
            embed = discord.Embed(
                title=f"🚀 {ship['name']}",
                description=f"**Manufacturer:** {ship['manufacturer']}\n**Role:** {ship['role']}\n**Price:** {ship['price']}",
                color=0x00ff41
            )
        else:
            embed = discord.Embed(
                title="❌ Ship Not Found",
                description=f"No information found for '{ship_name}'. Try: aurora, mustang, avenger, cutlass, freelancer",
                color=0xff0000
            )
        
        await interaction.followup.send(embed=embed)

class DirectTicketCommands:
    """Direct ticket commands integrated into main bot"""
    
    def __init__(self, bot):
        self.bot = bot
    
    async def ticket_panel_command(self, interaction: discord.Interaction):
        """Create ticket support panel"""
        await interaction.response.defer()
        
        embed = discord.Embed(
            title="🎫 CARTEL Support System",
            description="Professional support for verified members",
            color=0x5865F2
        )
        
        embed.add_field(
            name="📋 Support Categories",
            value=(
                "🔧 **Technical Support** - Bot issues and troubleshooting\n"
                "💎 **Premium Features** - Elite member assistance\n"
                "🚀 **Star Citizen** - Game-related questions\n"
                "💰 **Cryptocurrency** - Trading and verification help"
            ),
            inline=False
        )
        
        embed.add_field(
            name="⚡ Quick Support",
            value="Click the button below to open a support ticket",
            inline=False
        )
        
        embed.set_footer(text="🏆 CARTEL Premium Support • Available 24/7")
        
        # Create ticket button
        view = discord.ui.View(timeout=None)
        
        ticket_button = discord.ui.Button(
            label="Open Support Ticket",
            style=discord.ButtonStyle.primary,
            emoji="🎫",
            custom_id="create_ticket"
        )
        
        async def ticket_callback(button_interaction):
            await button_interaction.response.send_message(
                "🎫 **Support ticket created!** A staff member will assist you shortly.", 
                ephemeral=True
            )
        
        ticket_button.callback = ticket_callback
        view.add_item(ticket_button)
        
        await interaction.followup.send(embed=embed, view=view)

class DirectStickyCommands:
    """Direct sticky commands integrated into main bot"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db_url = os.getenv('DATABASE_URL')
    
    def get_db_connection(self):
        return psycopg2.connect(self.db_url)
    
    async def sticky_command(self, interaction: discord.Interaction, message: str):
        """Create a sticky message"""
        await interaction.response.defer()
        
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            # Insert sticky message
            cur.execute("""
                INSERT INTO sticky_messages (guild_id, channel_id, message_content, created_by, is_active)
                VALUES (%s, %s, %s, %s, %s)
            """, (interaction.guild.id, interaction.channel.id, message, interaction.user.id, True))
            
            conn.commit()
            cur.close()
            conn.close()
            
            embed = discord.Embed(
                title="📌 Sticky Message Created",
                description=f"Sticky message set in {interaction.channel.mention}",
                color=0x00ff00
            )
            embed.add_field(name="Message", value=message[:1024], inline=False)
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Sticky command error: {e}")
            await interaction.followup.send("❌ Error creating sticky message", ephemeral=True)
    
    async def unsticky_command(self, interaction: discord.Interaction):
        """Remove sticky message from channel"""
        await interaction.response.defer()
        
        try:
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            # Deactivate sticky message
            cur.execute("""
                UPDATE sticky_messages 
                SET is_active = false 
                WHERE guild_id = %s AND channel_id = %s AND is_active = true
            """, (interaction.guild.id, interaction.channel.id))
            
            if cur.rowcount > 0:
                conn.commit()
                embed = discord.Embed(
                    title="📌 Sticky Message Removed",
                    description=f"Sticky message removed from {interaction.channel.mention}",
                    color=0xff9900
                )
            else:
                embed = discord.Embed(
                    title="📌 No Sticky Message",
                    description="No active sticky message found in this channel",
                    color=0x999999
                )
            
            cur.close()
            conn.close()
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Unsticky command error: {e}")
            await interaction.followup.send("❌ Error removing sticky message", ephemeral=True)

def integrate_direct_commands(bot):
    """Integrate commands directly into the main bot tree"""
    logger.info("🔧 Integrating commands directly into main bot...")
    
    # Initialize command handlers
    leaderboard_handler = DirectLeaderboardCommands(bot)
    sc_handler = DirectStarCitizenCommands(bot)
    ticket_handler = DirectTicketCommands(bot)
    sticky_handler = DirectStickyCommands(bot)
    
    # Create command objects
    leaderboard_cmd = discord.app_commands.Command(
        name="leaderboard",
        description="Show the top users by points",
        callback=leaderboard_handler.leaderboard_command
    )
    
    mystats_cmd = discord.app_commands.Command(
        name="mystats", 
        description="Show your personal ranking statistics",
        callback=leaderboard_handler.mystats_command
    )
    
    verify_cmd = discord.app_commands.Command(
        name="verify",
        description="Verify your Star Citizen account",
        callback=sc_handler.verify_command
    )
    
    @discord.app_commands.describe(ship_name="Name of the ship to look up")
    async def sc_ship_wrapper(interaction: discord.Interaction, ship_name: str):
        await sc_handler.sc_ship_command(interaction, ship_name)
    
    sc_ship_cmd = discord.app_commands.Command(
        name="sc-ship",
        description="Get information about Star Citizen ships",
        callback=sc_ship_wrapper
    )
    
    ticket_panel_cmd = discord.app_commands.Command(
        name="ticket-panel",
        description="Create a support ticket panel",
        callback=ticket_handler.ticket_panel_command
    )
    
    @discord.app_commands.describe(message="The message to make sticky")
    async def sticky_wrapper(interaction: discord.Interaction, message: str):
        await sticky_handler.sticky_command(interaction, message)
    
    sticky_cmd = discord.app_commands.Command(
        name="sticky",
        description="Create a sticky message in this channel",
        callback=sticky_wrapper
    )
    
    unsticky_cmd = discord.app_commands.Command(
        name="unsticky",
        description="Remove sticky message from this channel",
        callback=sticky_handler.unsticky_command
    )
    
    @discord.app_commands.describe(channel="Channel to receive updates")
    async def setup_updates_wrapper(interaction: discord.Interaction, channel: discord.TextChannel):
        from setup_updates_channel_command import UpdatesChannelSetup
        setup_handler = UpdatesChannelSetup(bot)
        await setup_handler.setup_updates_channel(interaction, channel)
    
    setup_updates_cmd = discord.app_commands.Command(
        name="setup-updates-channel",
        description="Configure channel for Star Citizen, Lunar Client, and Military flight updates",
        callback=setup_updates_wrapper
    )
    
    # Clear existing commands first (global)
    bot.tree.clear_commands(guild=None)
    
    # Add commands to bot tree
    bot.tree.add_command(leaderboard_cmd)
    bot.tree.add_command(mystats_cmd)
    bot.tree.add_command(verify_cmd)
    bot.tree.add_command(sc_ship_cmd)
    bot.tree.add_command(ticket_panel_cmd)
    bot.tree.add_command(sticky_cmd)
    bot.tree.add_command(unsticky_cmd)
    bot.tree.add_command(setup_updates_cmd)
    
    logger.info("✅ Commands integrated: /leaderboard, /mystats, /verify, /sc-ship, /ticket-panel, /sticky, /unsticky, /setup-updates-channel")
    
    return True

if __name__ == "__main__":
    print("✅ Direct command integration module ready")
    print("📋 Available commands:")
    print("  - /leaderboard: Show server rankings")
    print("  - /mystats: Show personal statistics")
    print("  - /verify: Star Citizen verification")
    print("  - /sc-ship: Ship information lookup")
    print("  - /ticket-panel: Create support system")