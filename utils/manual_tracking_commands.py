#!/usr/bin/env python3
"""
Manual tracking test commands for immediate testing and verification
"""

import discord
from discord.ext import commands
from discord import app_commands
import aiohttp
import logging
from datetime import datetime, timezone
import psycopg2
from psycopg2.extras import RealDictCursor
import os

logger = logging.getLogger(__name__)

class ManualTrackingCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.database_url = os.environ.get('DATABASE_URL')

    @app_commands.command(name="test-sc-tracking", description="Test Star Citizen update tracking system")
    async def test_sc_tracking(self, interaction: discord.Interaction):
        """Test Star Citizen tracking system"""
        await interaction.response.defer()
        
        try:
            # Get update channel for this guild
            channel_id = await self.get_updates_channel(interaction.guild.id)
            if not channel_id:
                await interaction.followup.send("❌ No updates channel configured. Use `/setupdateschannel` first.")
                return
            
            channel = self.bot.get_channel(channel_id)
            if not channel:
                await interaction.followup.send("❌ Updates channel not found or bot lacks access.")
                return
            
            # Test GitHub Star Citizen releases
            async with aiohttp.ClientSession() as session:
                url = 'https://api.github.com/repos/starcitizen-api/api/releases'
                async with session.get(url, timeout=30) as response:
                    if response.status == 200:
                        releases = await response.json()
                        
                        if releases:
                            latest = releases[0]
                            
                            embed = discord.Embed(
                                title="🚀 Star Citizen API Update Detected",
                                description=f"**{latest['name']}** - Testing tracking system functionality",
                                url=latest['html_url'],
                                color=0x00b4d8,
                                timestamp=datetime.fromisoformat(latest['created_at'].replace('Z', '+00:00'))
                            )
                            
                            embed.add_field(
                                name="📝 Release Notes",
                                value=latest.get('body', 'No description available')[:500] + ("..." if len(latest.get('body', '')) > 500 else ""),
                                inline=False
                            )
                            
                            embed.set_footer(text="🎯 Manual Tracking Test - CARTEL Bot")
                            
                            await channel.send(embed=embed)
                            await interaction.followup.send(f"✅ Test Star Citizen update sent to {channel.mention}")
                        else:
                            await interaction.followup.send("⚠️ No Star Citizen releases found.")
                    else:
                        await interaction.followup.send(f"❌ GitHub API returned {response.status}")
                        
        except Exception as e:
            logger.error(f"Error in test SC tracking: {e}")
            await interaction.followup.send(f"❌ Error testing SC tracking: {str(e)}")

    @app_commands.command(name="test-lunar-tracking", description="Test Lunar Client update tracking system")
    async def test_lunar_tracking(self, interaction: discord.Interaction):
        """Test Lunar Client tracking system"""
        await interaction.response.defer()
        
        try:
            # Get update channel for this guild
            channel_id = await self.get_updates_channel(interaction.guild.id)
            if not channel_id:
                await interaction.followup.send("❌ No updates channel configured. Use `/setupdateschannel` first.")
                return
            
            channel = self.bot.get_channel(channel_id)
            if not channel:
                await interaction.followup.send("❌ Updates channel not found or bot lacks access.")
                return
            
            # Test Lunar Client GitHub releases
            async with aiohttp.ClientSession() as session:
                headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
                url = 'https://api.github.com/repos/LunarClient/Apollo/releases'
                
                async with session.get(url, headers=headers, timeout=30) as response:
                    if response.status == 200:
                        releases = await response.json()
                        
                        if releases:
                            latest = releases[0]
                            
                            embed = discord.Embed(
                                title="🌙 Lunar Client Update Detected",
                                description=f"**{latest['name']}** - Testing tracking system functionality",
                                url=latest['html_url'],
                                color=0x5865f2,
                                timestamp=datetime.fromisoformat(latest['created_at'].replace('Z', '+00:00'))
                            )
                            
                            embed.add_field(
                                name="📝 Release Notes",
                                value=latest.get('body', 'No description available')[:500] + ("..." if len(latest.get('body', '')) > 500 else ""),
                                inline=False
                            )
                            
                            embed.set_footer(text="🎯 Manual Tracking Test - CARTEL Bot")
                            
                            await channel.send(embed=embed)
                            await interaction.followup.send(f"✅ Test Lunar Client update sent to {channel.mention}")
                        else:
                            await interaction.followup.send("⚠️ No Lunar Client releases found.")
                    else:
                        await interaction.followup.send(f"❌ GitHub API returned {response.status}")
                        
        except Exception as e:
            logger.error(f"Error in test Lunar tracking: {e}")
            await interaction.followup.send(f"❌ Error testing Lunar tracking: {str(e)}")

    @app_commands.command(name="tracking-status", description="Check tracking system status and configuration")
    async def tracking_status(self, interaction: discord.Interaction):
        """Check tracking system status"""
        await interaction.response.defer()
        
        try:
            # Check if updates channel is configured
            channel_id = await self.get_updates_channel(interaction.guild.id)
            
            embed = discord.Embed(
                title="📊 Tracking System Status",
                color=0x00ff00 if channel_id else 0xff0000,
                timestamp=datetime.now(timezone.utc)
            )
            
            if channel_id:
                channel = self.bot.get_channel(channel_id)
                embed.add_field(
                    name="✅ Updates Channel",
                    value=f"{channel.mention} ({channel_id})" if channel else f"⚠️ Channel {channel_id} not accessible",
                    inline=False
                )
            else:
                embed.add_field(
                    name="❌ Updates Channel",
                    value="No updates channel configured. Use `/setupdateschannel` to set one.",
                    inline=False
                )
            
            # Check tracking systems status
            sc_tracker = getattr(self.bot, 'sc_update_tracker', None)
            lunar_tracker = getattr(self.bot, 'enhanced_lunar_tracker', None)
            
            embed.add_field(
                name="🚀 Star Citizen Tracker",
                value="🟢 Active" if sc_tracker and sc_tracker.running else "🔴 Inactive",
                inline=True
            )
            
            embed.add_field(
                name="🌙 Lunar Client Tracker",
                value="🟢 Active" if lunar_tracker and lunar_tracker.monitoring else "🔴 Inactive",
                inline=True
            )
            
            embed.add_field(
                name="📡 Test Commands",
                value="Use `/test-sc-tracking` and `/test-lunar-tracking` to verify notifications",
                inline=False
            )
            
            embed.set_footer(text="🔍 CARTEL Bot Tracking Status")
            
            await interaction.followup.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error in tracking status: {e}")
            await interaction.followup.send(f"❌ Error checking tracking status: {str(e)}")

    async def get_updates_channel(self, guild_id: int) -> int:
        """Get updates channel ID for a guild"""
        try:
            conn = psycopg2.connect(self.database_url)
            cur = conn.cursor()
            
            cur.execute("""
                SELECT updates_channel_id 
                FROM guild_configs 
                WHERE guild_id = %s AND updates_channel_id IS NOT NULL
            """, (guild_id,))
            
            result = cur.fetchone()
            cur.close()
            conn.close()
            
            return int(result[0]) if result and result[0] else None
            
        except Exception as e:
            logger.error(f"Error getting updates channel: {e}")
            return None

async def setup(bot):
    await bot.add_cog(ManualTrackingCommands(bot))