#!/usr/bin/env python3
"""
Emergency Command Integration Fix - Resolve "Unknown Integration" errors
"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging
import os
from dotenv import load_dotenv

load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot setup with all required intents
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True
intents.voice_states = True

bot = commands.Bot(command_prefix='!emergency_', intents=intents)

@bot.event
async def on_ready():
    """Bot ready event - force command sync"""
    logger.info(f"✅ Emergency fix bot connected as {bot.user}")
    logger.info(f"Connected to {len(bot.guilds)} guilds")
    
    # Force sync critical commands
    try:
        # Register leaderboard commands directly
        @bot.tree.command(name="mystats", description="View your ranking statistics")
        async def mystats(interaction: discord.Interaction):
            """Emergency mystats command"""
            try:
                await interaction.response.defer()
                
                from utils.simple_ranking_system import get_simple_ranking_system
                ranking_system = get_simple_ranking_system(bot)
                
                # Get user rank data
                user_data = await ranking_system.get_user_stats(
                    interaction.user.id, interaction.guild.id
                )
                
                if user_data:
                    rank_info = ranking_system.get_rank_by_points(user_data['total_points'])
                    
                    embed = discord.Embed(
                        title=f"📊 {interaction.user.display_name}'s Stats",
                        color=int(rank_info['color'].replace('#', ''), 16)
                    )
                    
                    embed.add_field(
                        name="🏆 Current Rank",
                        value=f"{rank_info['emoji']} {rank_info['name']}",
                        inline=True
                    )
                    
                    embed.add_field(
                        name="⭐ Total Points",
                        value=f"{user_data['total_points']:,}",
                        inline=True
                    )
                    
                    embed.add_field(
                        name="📈 Rank Position",
                        value=f"#{user_data.get('position', 'N/A')}",
                        inline=True
                    )
                    
                    await interaction.followup.send(embed=embed)
                else:
                    embed = discord.Embed(
                        title="📊 Your Stats",
                        description="No ranking data found. Start chatting to earn points!",
                        color=0x95a5a6
                    )
                    await interaction.followup.send(embed=embed)
                    
            except Exception as e:
                logger.error(f"Error in mystats: {e}")
                await interaction.followup.send("❌ Error retrieving stats", ephemeral=True)
        
        @bot.tree.command(name="verify", description="Verify your Star Citizen account")
        @app_commands.describe(rsi_handle="Your RSI handle")
        async def verify(interaction: discord.Interaction, rsi_handle: str):
            """Emergency verify command"""
            try:
                await interaction.response.defer()
                
                from utils.sc_verifier import StarCitizenVerifier
                verifier = StarCitizenVerifier()
                
                # Start verification process
                result = await verifier.verify_user(interaction.user.id, rsi_handle)
                
                if result['success']:
                    embed = discord.Embed(
                        title="✅ Verification Successful",
                        description=f"RSI Handle: {rsi_handle}",
                        color=0x00ff00
                    )
                else:
                    embed = discord.Embed(
                        title="❌ Verification Failed",
                        description=result.get('error', 'Unknown error'),
                        color=0xff0000
                    )
                
                await interaction.followup.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error in verify: {e}")
                await interaction.followup.send("❌ Error during verification", ephemeral=True)
        
        @bot.tree.command(name="verification-panel", description="Create verification panel")
        @app_commands.default_permissions(administrator=True)
        async def verification_panel(interaction: discord.Interaction):
            """Emergency verification panel command"""
            try:
                await interaction.response.defer()
                
                embed = discord.Embed(
                    title="🚀 Star Citizen Verification",
                    description="Verify your RSI account to access exclusive features",
                    color=0x00d4ff
                )
                
                embed.add_field(
                    name="🔗 How to Verify:",
                    value="Use the `/verify` command with your RSI handle",
                    inline=False
                )
                
                await interaction.followup.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error in verification-panel: {e}")
                await interaction.followup.send("❌ Error creating panel", ephemeral=True)
        
        @bot.tree.command(name="leaderboard", description="View community leaderboard")
        async def leaderboard(interaction: discord.Interaction):
            """Emergency leaderboard command"""
            try:
                await interaction.response.defer()
                
                from utils.simple_ranking_system import get_simple_ranking_system
                ranking_system = get_simple_ranking_system(bot)
                
                # Get leaderboard data
                leaderboard_data = await ranking_system.get_leaderboard(interaction.guild.id, 10)
                
                embed = discord.Embed(
                    title="🏆 Community Leaderboard",
                    description="Top members ranked by activity",
                    color=0xFFD700
                )
                
                if leaderboard_data:
                    leaderboard_text = []
                    medals = ["🥇", "🥈", "🥉"] + ["🏅"] * 7
                    
                    for i, user_data in enumerate(leaderboard_data[:10]):
                        user = interaction.guild.get_member(user_data['user_id'])
                        if user:
                            rank_info = user_data['rank_info']
                            medal = medals[i] if i < len(medals) else "🏅"
                            
                            leaderboard_text.append(
                                f"{medal} **#{user_data['position']}** {user.display_name}\n"
                                f"   {rank_info['emoji']} {rank_info['name']} • {user_data['total_points']:,} pts"
                            )
                    
                    if leaderboard_text:
                        embed.add_field(
                            name="🎯 Top Rankings",
                            value="\n".join(leaderboard_text[:5]),
                            inline=False
                        )
                else:
                    embed.add_field(
                        name="📊 Getting Started",
                        value="No rankings yet! Start chatting to earn points.",
                        inline=False
                    )
                
                await interaction.followup.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error in leaderboard: {e}")
                await interaction.followup.send("❌ Error retrieving leaderboard", ephemeral=True)
        
        # Force sync commands
        synced = await bot.tree.sync()
        logger.info(f"✅ Emergency sync complete: {len(synced)} commands")
        
        # Also try guild-specific sync for main guild
        try:
            guild_id = 872042429472178208  # CARTEL guild
            guild = bot.get_guild(guild_id)
            if guild:
                guild_synced = await bot.tree.sync(guild=guild)
                logger.info(f"✅ Guild sync complete: {len(guild_synced)} commands for {guild.name}")
        except Exception as e:
            logger.warning(f"Guild sync failed: {e}")
        
    except Exception as e:
        logger.error(f"❌ Emergency command sync failed: {e}")

async def main():
    """Run the emergency fix"""
    try:
        DISCORD_BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN')
        if not DISCORD_BOT_TOKEN:
            logger.error("❌ DISCORD_BOT_TOKEN not found")
            return
        
        logger.info("🚨 Starting emergency command integration fix...")
        await bot.start(DISCORD_BOT_TOKEN)
        
    except Exception as e:
        logger.error(f"❌ Emergency fix failed: {e}")
    finally:
        await bot.close()

if __name__ == "__main__":
    asyncio.run(main())