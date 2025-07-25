#!/usr/bin/env python3
"""
Setup updates channel command for configuring Star Citizen, Lunar Client, and Military flight notifications
"""

import discord
from discord.ext import commands
import psycopg2
from psycopg2.extras import RealDictCursor
import os
import logging

logger = logging.getLogger(__name__)

class UpdatesChannelSetup(commands.Cog):
    """Setup updates channel for notifications"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db_url = os.getenv('DATABASE_URL')
    
    def get_db_connection(self):
        return psycopg2.connect(self.db_url, cursor_factory=RealDictCursor)
    
    @discord.app_commands.command(name="setup-updates-channel", description="Configure channel for Star Citizen, Lunar Client, and Military flight updates")
    @discord.app_commands.describe(channel="Channel to receive updates")
    async def setup_updates_channel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        """Setup updates channel"""
        await interaction.response.defer()
        
        try:
            # Check permissions
            if not interaction.user.guild_permissions.manage_guild:
                await interaction.followup.send("❌ You need Manage Server permission to configure updates channel.", ephemeral=True)
                return
            
            # Store in database
            conn = self.get_db_connection()
            cur = conn.cursor()
            
            cur.execute("""
                INSERT INTO guild_configurations (guild_id, updates_channel_id, updated_at)
                VALUES (%s, %s, NOW())
                ON CONFLICT (guild_id) 
                DO UPDATE SET 
                    updates_channel_id = EXCLUDED.updates_channel_id,
                    updated_at = NOW()
            """, (interaction.guild.id, channel.id))
            
            conn.commit()
            cur.close()
            conn.close()
            
            # Send confirmation
            embed = discord.Embed(
                title="✅ Updates Channel Configured",
                description=f"All update notifications will be sent to {channel.mention}",
                color=0x00ff00
            )
            
            embed.add_field(
                name="🚀 Star Citizen Updates",
                value="• Comm-Link posts\n• Patch notes\n• Ship sales\n• Developer posts",
                inline=True
            )
            
            embed.add_field(
                name="🌙 Lunar Client Updates", 
                value="• New releases\n• Apollo updates\n• Blog posts\n• Version changes",
                inline=True
            )
            
            embed.add_field(
                name="✈️ Military Flight Activity",
                value="• Takeoffs & landings\n• Special operations\n• Military bases\n• Real-time tracking",
                inline=True
            )
            
            embed.set_footer(text="Updates will begin monitoring automatically")
            
            await interaction.followup.send(embed=embed)
            
            # Send test notification to verify channel works
            test_embed = discord.Embed(
                title="🔧 Update Channel Test",
                description="This channel is now configured for update notifications",
                color=0x5865f2
            )
            test_embed.set_footer(text="Active monitoring will begin within 15 minutes")
            
            await channel.send(embed=test_embed)
            
            logger.info(f"Updates channel configured for guild {interaction.guild.id}: {channel.id}")
            
        except Exception as e:
            logger.error(f"Error setting up updates channel: {e}")
            await interaction.followup.send("❌ Error configuring updates channel. Please try again.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(UpdatesChannelSetup(bot))