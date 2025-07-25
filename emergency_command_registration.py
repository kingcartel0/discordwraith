#!/usr/bin/env python3
"""
Emergency command registration for leaderboard and Star Citizen commands
"""

import discord
from discord.ext import commands
import asyncio
import os
import logging
import psycopg2
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LeaderboardCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db_url = os.getenv('DATABASE_URL')
    
    def get_db_connection(self):
        return psycopg2.connect(self.db_url)
    
    @discord.app_commands.command(name="leaderboard", description="Show the top users by points")
    async def leaderboard(self, interaction: discord.Interaction):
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
    
    @discord.app_commands.command(name="mystats", description="Show your personal ranking statistics")
    async def mystats(self, interaction: discord.Interaction):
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

class StarCitizenCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    @discord.app_commands.command(name="verify", description="Verify your Star Citizen account")
    async def verify(self, interaction: discord.Interaction):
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
    
    @discord.app_commands.command(name="sc-ship", description="Get information about Star Citizen ships")
    @discord.app_commands.describe(ship_name="Name of the ship to look up")
    async def sc_ship(self, interaction: discord.Interaction, ship_name: str):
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

async def main():
    """Register leaderboard and Star Citizen commands"""
    logger.info("🚀 Starting Emergency Command Registration...")
    
    intents = discord.Intents.default()
    intents.message_content = True
    
    bot = commands.Bot(command_prefix='!', intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"✅ Connected as {bot.user}")
        
        # Add command cogs
        await bot.add_cog(LeaderboardCommands(bot))
        await bot.add_cog(StarCitizenCommands(bot))
        
        logger.info("📊 Added leaderboard commands: /leaderboard, /mystats")
        logger.info("🚀 Added Star Citizen commands: /verify, /sc-ship")
        
        # Sync commands to specific guild
        guild_id = 872042429472178208  # CARTEL guild
        guild = bot.get_guild(guild_id)
        
        if guild:
            synced = await bot.tree.sync(guild=guild)
            logger.info(f"✅ Synced {len(synced)} commands to {guild.name}")
            
            # List synced commands
            for cmd in synced:
                logger.info(f"  - /{cmd.name}: {cmd.description}")
        
        # Also sync globally
        try:
            global_synced = await bot.tree.sync()
            logger.info(f"🌍 Synced {len(global_synced)} commands globally")
        except Exception as e:
            logger.error(f"Global sync failed: {e}")
        
        logger.info("✅ Emergency command registration complete!")
    
    await bot.start(os.getenv('DISCORD_TOKEN'))

if __name__ == "__main__":
    asyncio.run(main())