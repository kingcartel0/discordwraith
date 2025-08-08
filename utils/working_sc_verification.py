"""
Working Star Citizen Verification System - Built from scratch
Simple, reliable verification using RSI handle validation and profile checking
"""

import discord
import aiohttp
import asyncio
import random
import string
import logging
import re
import psycopg2
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
import os
import time # Import time module

logger = logging.getLogger(__name__)

class WorkingSCVerifier:
    """Simple, working Star Citizen verification system"""

    def __init__(self):
        self.session = None
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }

    async def get_session(self):
        """Get or create aiohttp session"""
        if not self.session or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(headers=self.headers, timeout=timeout)
        return self.session

    async def validate_rsi_handle(self, handle: str) -> bool:
        """Check if RSI handle exists by accessing the profile page"""
        try:
            session = await self.get_session()
            url = f"https://robertsspaceindustries.com/citizens/{handle}"

            async with session.get(url) as response:
                if response.status == 200:
                    text = await response.text()
                    # Check if profile exists (not a 404 page)
                    return "Page not found" not in text and "This page does not exist" not in text
                return False
        except Exception as e:
            logger.error(f"Error validating RSI handle {handle}: {e}")
            return False

    async def get_profile_data(self, handle: str) -> Optional[Dict[str, Any]]:
        """Get basic profile data from RSI profile"""
        try:
            session = await self.get_session()
            url = f"https://robertsspaceindustries.com/citizens/{handle}"

            async with session.get(url) as response:
                if response.status != 200:
                    return None

                html = await response.text()

                # Extract basic profile info using simple string parsing
                profile_data = {
                    'handle': handle,
                    'exists': True,
                    'verified': False
                }

                # Check for enlisted date pattern
                if "Enlisted" in html:
                    enlisted_match = re.search(r'Enlisted\s*([A-Z][a-z]{2}\s+\d{1,2},\s+\d{4})', html)
                    if enlisted_match:
                        date_str = enlisted_match.group(1)
                        try:
                            # Parse the date and convert to Unix timestamp for Discord
                            dt = datetime.strptime(date_str, '%b %d, %Y')
                            unix_timestamp = int(dt.timestamp())
                            profile_data['enlisted'] = f"<t:{unix_timestamp}:d>"
                            profile_data['enlisted_raw'] = date_str
                            profile_data['enlisted_unix'] = unix_timestamp
                            profile_data['enlisted_date'] = date_str  # Also set enlisted_date for consistency
                            print(f"✅ Parsed enlisted date: {date_str} → Unix: {unix_timestamp}")
                        except Exception as e:
                            print(f"❌ Date parsing error: {e}")
                            # Fallback to original date string if parsing fails
                            profile_data['enlisted'] = date_str
                            profile_data['enlisted_raw'] = date_str
                            profile_data['enlisted_date'] = date_str
                            # Use Star Citizen announcement date as fallback instead of current time
                            profile_data['enlisted_unix'] = int(datetime(2012, 10, 10).timestamp())
                    else:
                        # No enlisted date found, set fallback
                        profile_data['enlisted'] = 'Unknown'
                        profile_data['enlisted_raw'] = 'Unknown'
                        profile_data['enlisted_date'] = 'Unknown'
                        profile_data['enlisted_unix'] = int(datetime(2012, 10, 10).timestamp())

                # Check for display name
                display_match = re.search(r'<div[^>]*class="info"[^>]*>.*?<p[^>]*class="entry"[^>]*>(.*?)</p>', html, re.DOTALL)
                if display_match:
                    profile_data['display_name'] = display_match.group(1).strip()
                else:
                    profile_data['display_name'] = "Unknown" # Default if not found

                # Extract avatar/profile image URL
                avatar_patterns = [
                    r'<div[^>]*class="thumb"[^>]*>.*?<img[^>]*src="([^"]*)"',
                    r'<img[^>]*class="thumb"[^>]*src="([^"]*)"',
                    r'<div[^>]*class="avatar"[^>]*>.*?<img[^>]*src="([^"]*)"',
                    r'class="image"[^>]*>.*?<img[^>]*src="([^"]*)"'
                ]

                for pattern in avatar_patterns:
                    avatar_match = re.search(pattern, html, re.DOTALL | re.IGNORECASE)
                    if avatar_match:
                        avatar_url = avatar_match.group(1)
                        # Make sure it's a full URL
                        if avatar_url.startswith('/'):
                            avatar_url = f"https://robertsspaceindustries.com{avatar_url}"
                        profile_data['avatar_url'] = avatar_url
                        break
                else:
                    profile_data['avatar_url'] = None # Default if not found

                return profile_data

        except Exception as e:
            logger.error(f"Error getting profile data for {handle}: {e}")
            return None

    async def check_verification_code(self, handle: str, verification_code: str) -> bool:
        """Check if verification code is present in RSI profile bio"""
        try:
            session = await self.get_session()
            url = f"https://robertsspaceindustries.com/citizens/{handle}"

            async with session.get(url) as response:
                if response.status != 200:
                    return False

                html = await response.text()
                # Look for verification code in the HTML
                return verification_code in html

        except Exception as e:
            logger.error(f"Error checking verification code for {handle}: {e}")
            return False

    async def close(self):
        """Close aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()

class VerificationDatabase:
    """Simple database operations for verification"""

    def __init__(self):
        self.db_url = os.getenv('DATABASE_URL')

    def store_verification(self, user_id: int, handle: str, verification_code: str) -> bool:
        """Store verification attempt in database"""
        try:
            conn = psycopg2.connect(self.db_url)
            cur = conn.cursor()

            # Create table if not exists
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sc_verifications (
                    user_id BIGINT PRIMARY KEY,
                    rsi_handle TEXT NOT NULL,
                    verification_code TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT NOW(),
                    verified BOOLEAN DEFAULT FALSE,
                    verified_at TIMESTAMP NULL
                )
            """)

            # Store verification attempt
            cur.execute("""
                INSERT INTO sc_verifications (user_id, rsi_handle, verification_code)
                VALUES (%s, %s, %s)
                ON CONFLICT (user_id)
                DO UPDATE SET 
                    rsi_handle = EXCLUDED.rsi_handle,
                    verification_code = EXCLUDED.verification_code,
                    created_at = NOW(),
                    verified = FALSE,
                    verified_at = NULL
            """, (user_id, handle, verification_code))

            conn.commit()
            conn.close()
            return True

        except Exception as e:
            logger.error(f"Error storing verification: {e}")
            return False

    def complete_verification(self, user_id: int, handle: Optional[str] = None) -> bool: # Added optional handle parameter
        """Mark verification as completed"""
        try:
            conn = psycopg2.connect(self.db_url)
            cur = conn.cursor()

            query = "UPDATE sc_verifications SET verified = TRUE, verified_at = NOW() WHERE user_id = %s"
            params = [user_id]

            if handle:
                query += " AND rsi_handle = %s"
                params.append(handle)

            cur.execute(query, tuple(params))
            conn.commit()
            conn.close()
            return True

        except Exception as e:
            logger.error(f"Error completing verification: {e}")
            return False

    def get_guild_verification_role(self, guild_id: int) -> Optional[int]:
        """Get verification role ID for guild"""
        try:
            conn = psycopg2.connect(self.db_url)
            cur = conn.cursor()

            cur.execute("""
                SELECT verification_role_id 
                FROM guild_config 
                WHERE guild_id = %s
            """, (guild_id,))

            result = cur.fetchone()
            conn.close()

            return result[0] if result and result[0] else None

        except Exception as e:
            logger.error(f"Error getting guild verification role: {e}")
            return None

    def get_verification(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get verification data for user"""
        try:
            conn = psycopg2.connect(self.db_url)
            cur = conn.cursor()

            cur.execute("""
                SELECT rsi_handle, verification_code, created_at, verified, verified_at
                FROM sc_verifications 
                WHERE user_id = %s
            """, (user_id,))

            result = cur.fetchone()
            conn.close()

            if result:
                return {
                    'rsi_handle': result[0],
                    'verification_code': result[1],
                    'created_at': result[2],
                    'verified': result[3],
                    'verified_at': result[4]
                }
            return None

        except Exception as e:
            logger.error(f"Error getting verification: {e}")
            return None

    def set_guild_organization(self, guild_id: int, organization: str, role_id: Optional[int] = None) -> bool:
        """Set organization for guild"""
        try:
            conn = psycopg2.connect(self.db_url)
            cur = conn.cursor()

            # Create guild config table if not exists
            cur.execute("""
                CREATE TABLE IF NOT EXISTS guild_config (
                    guild_id BIGINT PRIMARY KEY,
                    organization TEXT,
                    verification_role_id BIGINT,
                    force_nicknames BOOLEAN DEFAULT FALSE,
                    nickname_format TEXT DEFAULT '{username} [{rsi_handle}]',
                    created_at TIMESTAMP DEFAULT NOW(),
                    updated_at TIMESTAMP DEFAULT NOW()
                )
            """)

            # Store guild organization settings
            cur.execute("""
                INSERT INTO guild_config (guild_id, organization, verification_role_id)
                VALUES (%s, %s, %s)
                ON CONFLICT (guild_id)
                DO UPDATE SET 
                    organization = EXCLUDED.organization,
                    verification_role_id = EXCLUDED.verification_role_id,
                    updated_at = NOW()
            """, (guild_id, organization, role_id))

            conn.commit()
            conn.close()
            return True

        except Exception as e:
            logger.error(f"Error setting guild organization: {e}")
            return False

    def get_guild_organization(self, guild_id: int) -> Optional[Dict[str, Any]]:
        """Get organization settings for guild"""
        try:
            conn = psycopg2.connect(self.db_url)
            cur = conn.cursor()

            cur.execute("""
                SELECT organization, verification_role_id
                FROM guild_config 
                WHERE guild_id = %s
            """, (guild_id,))

            result = cur.fetchone()
            conn.close()

            if result:
                return {
                    'organization': result[0],
                    'verification_role_id': result[1]
                }
            return None

        except Exception as e:
            logger.error(f"Error getting guild organization: {e}")
            return None

    def set_guild_verification_role(self, guild_id: int, role_id: int) -> bool:
        """Set verification role for guild"""
        try:
            conn = psycopg2.connect(self.db_url)
            cur = conn.cursor()

            # Create table if needed
            cur.execute("""
                CREATE TABLE IF NOT EXISTS guild_config (
                    guild_id BIGINT PRIMARY KEY,
                    organization TEXT,
                    verification_role_id BIGINT,
                    force_nicknames BOOLEAN DEFAULT FALSE,
                    nickname_format TEXT DEFAULT '{username} [{rsi_handle}]',
                    created_at TIMESTAMP DEFAULT NOW(),
                    updated_at TIMESTAMP DEFAULT NOW()
                )
            """)

            # Update verification role
            cur.execute("""
                INSERT INTO guild_config (guild_id, verification_role_id)
                VALUES (%s, %s)
                ON CONFLICT (guild_id)
                DO UPDATE SET 
                    verification_role_id = EXCLUDED.verification_role_id,
                    updated_at = NOW()
            """, (guild_id, role_id))

            conn.commit()
            conn.close()
            return True

        except Exception as e:
            logger.error(f"Error setting guild verification role: {e}")
            return False

    def set_forced_nickname_settings(self, guild_id: int, enabled: bool, format_string: str) -> bool:
        """Set forced nickname settings for guild"""
        try:
            conn = psycopg2.connect(self.db_url)
            cur = conn.cursor()

            # Create table if needed
            cur.execute("""
                CREATE TABLE IF NOT EXISTS guild_config (
                    guild_id BIGINT PRIMARY KEY,
                    organization TEXT,
                    verification_role_id BIGINT,
                    force_nicknames BOOLEAN DEFAULT FALSE,
                    nickname_format TEXT DEFAULT '{username} [{rsi_handle}]',
                    created_at TIMESTAMP DEFAULT NOW(),
                    updated_at TIMESTAMP DEFAULT NOW()
                )
            """)

            # Update nickname settings
            cur.execute("""
                INSERT INTO guild_config (guild_id, force_nicknames, nickname_format)
                VALUES (%s, %s, %s)
                ON CONFLICT (guild_id)
                DO UPDATE SET 
                    force_nicknames = EXCLUDED.force_nicknames,
                    nickname_format = EXCLUDED.nickname_format,
                    updated_at = NOW()
            """, (guild_id, enabled, format_string))

            conn.commit()
            conn.close()
            return True

        except Exception as e:
            logger.error(f"Error setting forced nickname settings: {e}")
            return False

class SCVerificationView(discord.ui.View):
    """Main verification view with start button"""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="🚀 Start Verification", 
        style=discord.ButtonStyle.primary,
        custom_id="sc_start_verification"
    )
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start verification process"""
        modal = SCVerificationModal()
        await interaction.response.send_modal(modal)

class SCVerificationModal(discord.ui.Modal):
    """Modal for RSI handle input"""

    def __init__(self):
        super().__init__(title="Star Citizen Verification")

        self.rsi_handle = discord.ui.TextInput(
            label="RSI Handle",
            placeholder="Enter your RSI handle (e.g., YourHandle)",
            max_length=50,
            required=True
        )
        self.add_item(self.rsi_handle)

    async def on_submit(self, interaction: discord.Interaction):
        """Handle RSI handle submission"""
        await interaction.response.defer(ephemeral=True)

        handle = self.rsi_handle.value.strip()
        verifier = WorkingSCVerifier()
        db = VerificationDatabase()

        try:
            # Validate handle exists
            if not await verifier.validate_rsi_handle(handle):
                await interaction.followup.send(
                    f"❌ RSI handle `{handle}` not found. Please check spelling and try again.",
                    ephemeral=True
                )
                return

            # Generate verification code
            verification_code = f"CARTEL-{''.join(random.choices(string.digits, k=8))}"

            # Store in database
            if not db.store_verification(interaction.user.id, handle, verification_code):
                await interaction.followup.send(
                    "❌ Database error. Please try again later.",
                    ephemeral=True
                )
                return

            # Create instructions embed
            embed = discord.Embed(
                title="🚀 Star Citizen Verification",
                description=f"**RSI Handle:** `{handle}`\n\nFollow these steps to complete verification:",
                color=0x00d4ff
            )

            embed.add_field(
                name="📋 Step 1: Add Verification Code",
                value=f"1. Go to [your RSI profile](https://robertsspaceindustries.com/citizens/{handle})\n"
                      f"2. Click 'Edit' on your profile\n"
                      f"3. Add this code to your **Bio/Description**:\n```{verification_code}```\n"
                      f"4. Save your profile",
                inline=False
            )

            embed.add_field(
                name="📋 Step 2: Complete Verification",
                value="Click the button below after adding the code to your profile",
                inline=False
            )

            embed.add_field(
                name="⏰ Important",
                value="• Code expires in 30 minutes\n• Profile changes may take a few minutes to appear",
                inline=False
            )

            embed.set_footer(text="CARTEL • Star Citizen Verification")
            embed.set_thumbnail(url="https://i.ibb.co/jkpkXfjt/000000.png")

            view = SCVerificationCompleteView(handle, verification_code)
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)

        except Exception as e:
            logger.error(f"Error in verification modal: {e}")
            await interaction.followup.send("❌ Verification error. Please try again.", ephemeral=True)
        finally:
            await verifier.close()

class SCVerificationCompleteView(discord.ui.View):
    """View for completing verification"""

    def __init__(self, handle: str, verification_code: str):
        super().__init__(timeout=1800)  # 30 minutes
        self.handle = handle
        self.verification_code = verification_code

    @discord.ui.button(
        label="✅ Complete Verification",
        style=discord.ButtonStyle.success,
        custom_id="sc_complete_verification"
    )
    async def complete_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Complete the verification process"""
        await interaction.response.defer(ephemeral=True)

        verifier = WorkingSCVerifier()
        db = VerificationDatabase()

        try:
            # Check if code is in profile
            if await verifier.check_verification_code(self.handle, self.verification_code):
                # Mark as verified
                if db.complete_verification(interaction.user.id, self.handle): # Pass handle to complete_verification
                    # Get verified role if it exists
                    if interaction.guild:
                        verified_role = discord.utils.get(interaction.guild.roles, name="Verified")
                        if verified_role:
                            try:
                                member = interaction.guild.get_member(interaction.user.id)
                                if member:
                                    await member.add_roles(verified_role)
                            except:
                                pass  # Role assignment failed, but verification still succeeded

                    # Success embed
                    embed = discord.Embed(
                        title="✅ Verification Complete!",
                        description=f"Successfully verified RSI handle: **{self.handle}**",
                        color=0x00ff00
                    )
                    embed.add_field(
                        name="🎉 Welcome!",
                        value="You now have access to verified member features.",
                        inline=False
                    )
                    embed.set_thumbnail(url="https://i.ibb.co/jkpkXfjt/000000.png")

                    await interaction.followup.send(embed=embed, ephemeral=True)
                else:
                    await interaction.followup.send("❌ Database error during verification.", ephemeral=True)
            else:
                await interaction.followup.send(
                    f"❌ Verification code not found in your RSI profile.\n"
                    f"Make sure you added `{self.verification_code}` to your bio and saved the changes.",
                    ephemeral=True
                )

        except Exception as e:
            logger.error(f"Error completing verification: {e}")
            await interaction.followup.send("❌ Verification error. Please try again.", ephemeral=True)
        finally:
            await verifier.close()

def setup_sc_verification_commands(bot):
    """Setup Star Citizen verification commands"""

    @bot.tree.command(name="sc-verify", description="🚀 Verify your Star Citizen account")
    async def sc_verify(interaction: discord.Interaction):
        """Start Star Citizen verification"""
        embed = discord.Embed(
            title="🚀 Star Citizen Verification",
            description="Verify your RSI handle to get access to verified member features.",
            color=0x00d4ff
        )
        embed.add_field(
            name="📋 How it works",
            value="1. Click 'Start Verification'\n2. Enter your RSI handle\n3. Add verification code to your RSI profile\n4. Complete verification",
            inline=False
        )
        embed.set_thumbnail(url="https://i.ibb.co/jkpkXfjt/000000.png")

        view = SCVerificationView()
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @bot.tree.command(name="sc-status", description="📊 Check your verification status")
    async def sc_status(interaction: discord.Interaction):
        """Check verification status"""
        db = VerificationDatabase()
        verification = db.get_verification(interaction.user.id)

        if verification:
            embed = discord.Embed(
                title="📊 Verification Status",
                color=0x00ff00 if verification['verified'] else 0xffaa00
            )
            embed.add_field(name="RSI Handle", value=verification['rsi_handle'], inline=True)
            embed.add_field(name="Status", value="✅ Verified" if verification['verified'] else "⏳ Pending", inline=True)

            if verification['verified']:
                embed.add_field(name="Verified At", value=verification['verified_at'].strftime('%Y-%m-%d %H:%M UTC'), inline=False)
        else:
            embed = discord.Embed(
                title="📊 Verification Status",
                description="❌ Not verified. Use `/sc-verify` to start verification.",
                color=0xff4444
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    return True