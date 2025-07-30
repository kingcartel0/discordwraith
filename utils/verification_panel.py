"""
Star Citizen Verification Panel - Original Implementation
Complete verification system with RSI profile verification and CARTEL PMC organization membership check
"""

import discord
from discord.ext import commands
import logging
import asyncio
import random
import string
from typing import Optional, Dict, Any
from utils.sc_verifier import StarCitizenVerifier
import psycopg2
from psycopg2.extras import RealDictCursor
import os

logger = logging.getLogger(__name__)

class VerificationPanelView(discord.ui.View):
    """Verification panel view with buttons for RSI profile verification"""
    
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(
        label="🚀 Start Verification", 
        style=discord.ButtonStyle.primary,
        custom_id="start_verification"
    )
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start the RSI profile verification process"""
        await interaction.response.send_modal(VerificationModal())
    
    @discord.ui.button(
        label="🔗 CARTEL PMC Org", 
        style=discord.ButtonStyle.link,
        url="https://robertsspaceindustries.com/orgs/CARTEL"
    )
    async def cartel_org_link(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Link to CARTEL PMC organization page - this is handled by Discord"""
        pass

class VerificationModal(discord.ui.Modal):
    """Modal for RSI handle input"""
    
    def __init__(self):
        super().__init__(title="🚀 Star Citizen Verification")
        
        self.rsi_handle = discord.ui.TextInput(
            label="RSI Handle",
            placeholder="Enter your RSI handle (e.g. YourHandle)",
            max_length=50,
            required=True
        )
        self.add_item(self.rsi_handle)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle RSI handle submission"""
        await interaction.response.defer(ephemeral=True)
        
        rsi_handle = self.rsi_handle.value.strip()
        
        try:
            # Generate verification code
            verification_code = f"CARTEL-{''.join(random.choices(string.digits, k=10))}"
            
            # Store verification attempt in database
            await store_verification_attempt(interaction.user.id, rsi_handle, verification_code)
            
            # Create profile confirmation view
            view = ProfileConfirmationView(rsi_handle, verification_code)
            
            embed = discord.Embed(
                title="🚀 Star Citizen Verification",
                description=f"**RSI Handle:** `{rsi_handle}`",
                color=0x00d4ff
            )
            
            embed.add_field(
                name="📋 Verification Steps",
                value=f"1. Visit your [RSI Profile](https://robertsspaceindustries.com/citizens/{rsi_handle})\n"
                      f"2. Edit your profile and add this code to your **biography**:\n"
                      f"```{verification_code}```\n"
                      f"3. Save your profile changes\n"
                      f"4. Return here and click **Verify Profile**",
                inline=False
            )
            
            embed.add_field(
                name="🏢 Organization Requirement",
                value="You must be a member of **CARTEL PMC** organization to complete verification.\n"
                      "[Join CARTEL PMC](https://robertsspaceindustries.com/orgs/CARTEL)",
                inline=False
            )
            
            embed.add_field(
                name="⏰ Important Notes",
                value="• Code expires in 30 minutes\n"
                      "• Profile changes may take a few minutes to sync\n"
                      "• Organization membership is required",
                inline=False
            )
            
            embed.set_footer(text="CARTEL • Star Citizen Verification System")
            embed.set_thumbnail(url="https://cdn.discordapp.com/attachments/1328948377810894858/1328948583967666227/star-citizen-logo.png")
            
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in verification modal: {e}")
            await interaction.followup.send("❌ Error starting verification process. Please try again.", ephemeral=True)

class ProfileConfirmationView(discord.ui.View):
    """View for profile verification confirmation"""
    
    def __init__(self, rsi_handle: str, verification_code: str):
        super().__init__(timeout=1800)  # 30 minute timeout
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
    
    @discord.ui.button(
        label="✅ Verify Profile", 
        style=discord.ButtonStyle.success,
        custom_id="verify_profile"
    )
    async def verify_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Verify RSI profile and organization membership"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            verifier = StarCitizenVerifier()
            
            # Step 1: Check if verification code is in profile biography
            logger.info(f"Checking profile biography for {self.rsi_handle}")
            bio_check = await verifier.check_profile_biography(self.rsi_handle, self.verification_code)
            
            if not bio_check:
                embed = discord.Embed(
                    title="❌ Verification Code Not Found",
                    description=f"Could not find verification code in your RSI profile biography.",
                    color=0xff0000
                )
                
                embed.add_field(
                    name="🔍 Please Check",
                    value=f"1. Visit [your RSI profile](https://robertsspaceindustries.com/citizens/{self.rsi_handle})\n"
                          f"2. Ensure this code is in your biography: `{self.verification_code}`\n"
                          f"3. Save changes and wait 2-3 minutes\n"
                          f"4. Try verification again",
                    inline=False
                )
                
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Step 2: Check CARTEL organization membership
            logger.info(f"Checking CARTEL membership for {self.rsi_handle}")
            is_member = await verifier.verify_membership(self.rsi_handle, "CARTEL")
            
            if not is_member:
                embed = discord.Embed(
                    title="❌ Organization Membership Required",
                    description="You must be a member of CARTEL PMC to complete verification.",
                    color=0xff0000
                )
                
                embed.add_field(
                    name="🏢 Join CARTEL PMC",
                    value="[Apply to CARTEL PMC](https://robertsspaceindustries.com/orgs/CARTEL)\n"
                          "After joining, wait a few minutes and try verification again.",
                    inline=False
                )
                
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Step 3: Verification successful - assign role and store in database
            await complete_verification(interaction, self.rsi_handle)
            
            # Clear verification attempt
            await clear_verification_attempt(interaction.user.id)
            
            embed = discord.Embed(
                title="✅ Verification Successful",
                description=f"Welcome to CARTEL, Citizen `{self.rsi_handle}`!",
                color=0x00ff00
            )
            
            embed.add_field(
                name="🎉 Access Granted",
                value="• Star Citizen role assigned\n"
                      "• Premium features unlocked\n"
                      "• Organization channels accessible",
                inline=False
            )
            
            embed.set_footer(text="CARTEL • Welcome Aboard!")
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in profile verification: {e}")
            embed = discord.Embed(
                title="❌ Verification Error",
                description="An error occurred during verification. Please try again in a few minutes.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
    
    @discord.ui.button(
        label="🔗 Open RSI Profile", 
        style=discord.ButtonStyle.link,
        url="https://robertsspaceindustries.com"
    )
    async def open_rsi_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Dynamic link to user's RSI profile"""
        button.url = f"https://robertsspaceindustries.com/citizens/{self.rsi_handle}"

async def store_verification_attempt(user_id: int, rsi_handle: str, verification_code: str):
    """Store verification attempt in database"""
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cur = conn.cursor()
        
        cur.execute("""
            INSERT INTO verification_attempts (user_id, rsi_handle, verification_code, created_at)
            VALUES (%s, %s, %s, NOW())
            ON CONFLICT (user_id) DO UPDATE SET
                rsi_handle = EXCLUDED.rsi_handle,
                verification_code = EXCLUDED.verification_code,
                created_at = EXCLUDED.created_at
        """, (user_id, rsi_handle, verification_code))
        
        conn.commit()
        cur.close()
        conn.close()
        
    except Exception as e:
        logger.error(f"Error storing verification attempt: {e}")

async def clear_verification_attempt(user_id: int):
    """Clear verification attempt from database"""
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cur = conn.cursor()
        
        cur.execute("DELETE FROM verification_attempts WHERE user_id = %s", (user_id,))
        
        conn.commit()
        cur.close()
        conn.close()
        
    except Exception as e:
        logger.error(f"Error clearing verification attempt: {e}")

async def complete_verification(interaction: discord.Interaction, rsi_handle: str):
    """Complete verification by assigning role and storing in database"""
    try:
        # Get guild configuration for role name
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cur = conn.cursor(cursor_factory=RealDictCursor)
        
        cur.execute("SELECT verified_role_name FROM guild_config WHERE guild_id = %s", (interaction.guild_id,))
        config = cur.fetchone()
        
        if config and config['verified_role_name']:
            # Find and assign the role
            role = discord.utils.get(interaction.guild.roles, name=config['verified_role_name'])
            if role:
                await interaction.user.add_roles(role)
                logger.info(f"Assigned {role.name} to {interaction.user}")
        
        # Store verified user in database
        cur.execute("""
            INSERT INTO verified_users (user_id, guild_id, rsi_handle, verified_at)
            VALUES (%s, %s, %s, NOW())
            ON CONFLICT (user_id, guild_id) DO UPDATE SET
                rsi_handle = EXCLUDED.rsi_handle,
                verified_at = EXCLUDED.verified_at
        """, (interaction.user.id, interaction.guild_id, rsi_handle))
        
        conn.commit()
        cur.close()
        conn.close()
        
    except Exception as e:
        logger.error(f"Error completing verification: {e}")

def setup_verification_panel_command(bot):
    """Setup the verification panel command"""
    
    @bot.tree.command(name="verification-panel", description="🚀 Create Star Citizen verification panel")
    @discord.app_commands.default_permissions(administrator=True)
    async def verification_panel(interaction: discord.Interaction):
        """Create a comprehensive Star Citizen verification panel"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Create the main verification embed
            embed = discord.Embed(
                title="🚀 Star Citizen Verification",
                description="**Join the CARTEL PMC Organization and verify your Star Citizen account**",
                color=0x00d4ff
            )
            
            embed.add_field(
                name="🎯 Requirements",
                value="• Active Star Citizen account\n"
                      "• CARTEL PMC organization membership\n"
                      "• Valid RSI profile with public biography",
                inline=False
            )
            
            embed.add_field(
                name="🏆 Benefits",
                value="• Access to premium features\n"
                      "• Organization-specific channels\n"
                      "• Star Citizen community integration\n"
                      "• Exclusive lootbox rewards",
                inline=False
            )
            
            embed.add_field(
                name="📋 Process",
                value="1. Click **Start Verification** below\n"
                      "2. Enter your RSI handle\n"
                      "3. Add verification code to your RSI profile\n"
                      "4. Complete verification check",
                inline=False
            )
            
            embed.set_footer(
                text="CARTEL PMC • Star Citizen Organization • Verification Required"
            )
            
            embed.set_thumbnail(
                url="https://cdn.discordapp.com/attachments/1328948377810894858/1328948583967666227/star-citizen-logo.png"
            )
            
            embed.set_image(
                url="https://cdn.discordapp.com/attachments/1328948377810894858/1328948647389810688/cartel-banner.png"
            )
            
            # Create the verification panel view
            view = VerificationPanelView()
            
            await interaction.followup.send("✅ Verification panel created successfully!", ephemeral=True)
            await interaction.followup.send(embed=embed, view=view)
            
        except Exception as e:
            logger.error(f"Error creating verification panel: {e}")
            await interaction.followup.send("❌ Error creating verification panel", ephemeral=True)

def setup_verification_database():
    """Setup verification database tables"""
    try:
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cur = conn.cursor()
        
        # Create verification attempts table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS verification_attempts (
                user_id BIGINT PRIMARY KEY,
                rsi_handle VARCHAR(100),
                verification_code VARCHAR(50),
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        
        # Create index for cleanup
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_verification_attempts_created_at 
            ON verification_attempts(created_at)
        """)
        
        conn.commit()
        cur.close()
        conn.close()
        
        logger.info("✅ Verification database tables initialized")
        
    except Exception as e:
        logger.error(f"Error setting up verification database: {e}")

# Initialize database on import
asyncio.create_task(asyncio.to_thread(setup_verification_database))