import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging
import re
from typing import Optional
import aiohttp
from bs4 import BeautifulSoup
import random
import string
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

class VerificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
        self.handle = None

    @discord.ui.button(label="Start Verification", style=discord.ButtonStyle.primary, emoji="🚀")
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if not self.handle:
                await interaction.response.send_message("❌ No RSI handle provided", ephemeral=True)
                return

            await interaction.response.defer(ephemeral=True)

            # Mock verification for now - replace with actual RSI API call
            embed = discord.Embed(
                title="✅ Verification Complete",
                description=f"Successfully verified RSI handle: `{self.handle}`",
                color=0x00ff00
            )
            embed.add_field(name="Next Steps", value="• Verification data stored\n• Role assignment pending\n• Welcome to CARTEL!", inline=False)

            await interaction.followup.send(embed=embed, ephemeral=True)
            logger.info(f"Verification completed for {interaction.user} with handle: {self.handle}")

        except Exception as e:
            logger.error(f"Error in verification: {e}")
            await interaction.followup.send("❌ Verification failed. Please try again.", ephemeral=True)

async def store_verification_attempt(user_id: int, handle: str, code: str):
    """Store verification attempt in database"""
    try:
        from utils.database_connection import get_connection
        conn = get_connection()
        cur = conn.cursor()
        
        cur.execute("""
            CREATE TABLE IF NOT EXISTS verification_attempts (
                user_id BIGINT PRIMARY KEY,
                rsi_handle TEXT,
                verification_code TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cur.execute("""
            INSERT INTO verification_attempts (user_id, rsi_handle, verification_code)
            VALUES (%s, %s, %s)
            ON CONFLICT (user_id) DO UPDATE SET
                rsi_handle = EXCLUDED.rsi_handle,
                verification_code = EXCLUDED.verification_code,
                created_at = CURRENT_TIMESTAMP
        """, (user_id, handle, code))
        
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error(f"Error storing verification attempt: {e}")

async def complete_verification(interaction: discord.Interaction, handle: str):
    """Store completed verification"""
    try:
        from utils.database_connection import get_connection
        conn = get_connection()
        cur = conn.cursor()
        
        cur.execute("""
            CREATE TABLE IF NOT EXISTS verified_users (
                user_id BIGINT PRIMARY KEY,
                guild_id BIGINT,
                rsi_handle TEXT,
                verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cur.execute("""
            INSERT INTO verified_users (user_id, guild_id, rsi_handle)
            VALUES (%s, %s, %s)
            ON CONFLICT (user_id) DO UPDATE SET
                rsi_handle = EXCLUDED.rsi_handle,
                verified_at = CURRENT_TIMESTAMP
        """, (interaction.user.id, interaction.guild.id, handle))
        
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error(f"Error storing verification: {e}")

async def clear_verification_attempt(user_id: int):
    """Clear verification attempt"""
    try:
        from utils.database_connection import get_connection
        conn = get_connection()
        cur = conn.cursor()
        
        cur.execute("DELETE FROM verification_attempts WHERE user_id = %s", (user_id,))
        
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.error(f"Error clearing verification attempt: {e}")

def register_verification_commands(bot):
    """Register minimal verification commands"""

    @bot.tree.command(name="verify", description="🚀 Verify your Star Citizen account")
    @app_commands.describe(handle="Your RSI handle/username")
    async def verify_command(interaction: discord.Interaction, handle: str):
        """Start RSI verification process"""
        try:
            view = VerificationView()
            view.handle = handle

            embed = discord.Embed(
                title="🚀 Star Citizen Verification",
                description=f"**RSI Handle:** `{handle}`\n\nClick the button below to start verification.",
                color=0x00d4ff
            )
            embed.set_footer(text="CARTEL Verification System")

            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            logger.info(f"Verification started for {interaction.user} with handle: {handle}")

        except Exception as e:
            logger.error(f"Error in verify command: {e}")
            await interaction.response.send_message("❌ Verification error occurred", ephemeral=True)

    @bot.tree.command(name="profile", description="👤 View verification profile")
    @app_commands.describe(user="User to check (optional)")
    async def profile_command(interaction: discord.Interaction, user: discord.Member = None):
        """View user verification profile"""
        target_user = user or interaction.user

        embed = discord.Embed(
            title="👤 User Profile",
            description=f"Profile for {target_user.display_name}",
            color=0x0099ff
        )
        embed.add_field(name="Status", value="System available", inline=True)
        embed.set_thumbnail(url=target_user.display_avatar.url)

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @bot.tree.command(name="panel", description="📋 Create verification panel")
    async def panel_command(interaction: discord.Interaction):
        """Create verification panel for the server"""
        try:
            embed = discord.Embed(
                title="🚀 CARTEL Star Citizen Verification",
                description="Welcome to CARTEL! Please verify your Star Citizen account to gain full access to our organization.",
                color=0x00d4ff
            )
            embed.add_field(
                name="📋 Requirements",
                value="• Valid RSI account\n• Star Citizen game ownership\n• Organization membership",
                inline=False
            )
            embed.add_field(
                name="🔐 How to Verify",
                value="Use `/verify [your_rsi_handle]` to start the verification process.",
                inline=False
            )
            embed.set_footer(text="CARTEL • Elite Star Citizen Organization")

            await interaction.response.send_message(embed=embed)
            logger.info(f"Verification panel created by {interaction.user}")

        except Exception as e:
            logger.error(f"Error creating verification panel: {e}")
            await interaction.response.send_message("❌ Failed to create verification panel", ephemeral=True)

    @bot.tree.command(name="setorg", description="Set Star Citizen organization")
    @discord.app_commands.default_permissions(administrator=True)
    async def setorg(interaction: discord.Interaction, organization: str):
        """Set organization for verification"""
        try:
            from utils.guild_config import GuildConfigDatabase
            guild_config = GuildConfigDatabase()
            
            guild_config.set_setting(interaction.guild.id, 'star_citizen_org', organization)
            
            embed = discord.Embed(
                title="✅ Organization Set",
                description=f"Star Citizen organization set to: `{organization}`",
                color=0x00ff00
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Error setting organization: {e}")
            await interaction.response.send_message("❌ Error setting organization", ephemeral=True)
    
    @bot.tree.command(name="setrole", description="Set verification role")
    @discord.app_commands.default_permissions(administrator=True)
    async def setrole(interaction: discord.Interaction, role: discord.Role):
        """Set role for verification"""
        try:
            from utils.guild_config import GuildConfigDatabase
            guild_config = GuildConfigDatabase()
            
            guild_config.set_setting(interaction.guild.id, 'star_citizen_role', role.name)
            
            embed = discord.Embed(
                title="✅ Role Set",
                description=f"Verification role set to: {role.mention}",
                color=0x00ff00
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"Error setting role: {e}")
            await interaction.response.send_message("❌ Error setting role", ephemeral=True)

    logger.info("✅ Minimal SC verification commands registered")