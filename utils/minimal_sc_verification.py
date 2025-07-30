
import discord
import asyncio
import logging
import random
import string
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

class MinimalVerificationPanel(discord.ui.View):
    """Minimal Star Citizen verification panel"""
    
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(
        label="🚀 Verify Star Citizen Account", 
        style=discord.ButtonStyle.primary,
        custom_id="start_verification"
    )
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start verification process"""
        modal = RSIHandleModal()
        await interaction.response.send_modal(modal)

class RSIHandleModal(discord.ui.Modal):
    """Modal for RSI handle input"""
    
    def __init__(self):
        super().__init__(title="Star Citizen Verification")
        
        self.rsi_handle = discord.ui.TextInput(
            label="RSI Handle/Username",
            placeholder="Enter your RSI handle...",
            required=True,
            max_length=50
        )
        self.add_item(self.rsi_handle)
    
    async def on_submit(self, interaction: discord.Interaction):
        """Handle RSI handle submission"""
        await interaction.response.defer(ephemeral=True)
        
        handle = self.rsi_handle.value.strip()
        
        try:
            # Import verification system
            from utils.sc_verifier import StarCitizenVerifier
            verifier = StarCitizenVerifier()
            
            # Get profile information
            profile_info = await verifier.get_profile_info(handle)
            
            if not profile_info:
                embed = discord.Embed(
                    title="❌ Profile Not Found",
                    description=f"Could not find RSI profile for handle: `{handle}`",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Show profile confirmation
            view = ProfileConfirmationView(handle, profile_info)
            embed = create_profile_embed(handle, profile_info)
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in verification: {e}")
            embed = discord.Embed(
                title="❌ Error",
                description="Unable to verify profile. Please try again later.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

class ProfileConfirmationView(discord.ui.View):
    """View for profile confirmation"""
    
    def __init__(self, rsi_handle: str, profile_info: dict):
        super().__init__(timeout=300)
        self.rsi_handle = rsi_handle
        self.profile_info = profile_info
    
    @discord.ui.button(label="✅ Yes, this is me", style=discord.ButtonStyle.success)
    async def confirm_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm profile and generate verification code"""
        await interaction.response.defer(ephemeral=True)
        
        # Generate verification code
        verification_code = f"CARTEL-{''.join(random.choices(string.digits, k=10))}"
        
        # Store verification attempt
        await store_verification_attempt(interaction.user.id, self.rsi_handle, verification_code)
        
        # Show verification code instructions
        view = CodeVerificationView(self.rsi_handle, verification_code)
        embed = create_code_embed(self.rsi_handle, verification_code)
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)
    
    @discord.ui.button(label="❌ This is not me", style=discord.ButtonStyle.secondary)
    async def deny_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle profile denial"""
        modal = RSIHandleModal()
        await interaction.response.send_modal(modal)

class CodeVerificationView(discord.ui.View):
    """View for code verification"""
    
    def __init__(self, rsi_handle: str, verification_code: str):
        super().__init__(timeout=1800)  # 30 minutes
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
    
    @discord.ui.button(label="🔍 Complete Verification", style=discord.ButtonStyle.success)
    async def complete_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Complete the verification process"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            from utils.sc_verifier import StarCitizenVerifier
            from utils.guild_config import GuildConfigDatabase
            
            verifier = StarCitizenVerifier()
            guild_config = GuildConfigDatabase()
            
            # Get guild settings
            org_name = guild_config.get_setting(interaction.guild.id, 'star_citizen_org', 'CARTEL')
            role_name = guild_config.get_setting(interaction.guild.id, 'star_citizen_role', 'Star Citizen')
            
            # Check verification code in biography
            bio_check = await verifier.check_profile_biography(self.rsi_handle, self.verification_code)
            if not bio_check:
                embed = discord.Embed(
                    title="❌ Code Not Found",
                    description="Verification code not found in your RSI biography.",
                    color=0xff0000
                )
                embed.add_field(
                    name="📝 Instructions",
                    value=f"1. Go to [RSI Profile Settings](https://robertsspaceindustries.com/account/settings)\n"
                          f"2. Add this code to your biography: `{self.verification_code}`\n"
                          f"3. Save changes and try again",
                    inline=False
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Check organization membership
            org_check = await verifier.verify_membership(self.rsi_handle, org_name)
            if not org_check:
                embed = discord.Embed(
                    title="❌ Not Organization Member",
                    description=f"You are not a member of the {org_name} organization.",
                    color=0xff0000
                )
                embed.add_field(
                    name="🏢 Join Organization",
                    value=f"Visit the [organization page](https://robertsspaceindustries.com/orgs/{org_name}) and join before verifying.",
                    inline=False
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Get role
            role = discord.utils.get(interaction.guild.roles, name=role_name)
            if not role:
                embed = discord.Embed(
                    title="❌ Role Not Found",
                    description=f"Role '{role_name}' not found. Contact administrators.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Assign role
            await interaction.user.add_roles(role)
            
            # Update nickname
            try:
                display_name = self.rsi_handle
                if len(display_name) <= 32:
                    await interaction.user.edit(nick=display_name)
            except:
                pass  # Ignore nickname errors
            
            # Store verification
            await complete_verification(interaction, self.rsi_handle)
            
            # Clear verification attempt
            await clear_verification_attempt(interaction.user.id)
            
            # Success message
            embed = discord.Embed(
                title="✅ Verification Complete",
                description=f"Welcome, Citizen `{self.rsi_handle}`!",
                color=0x00ff00
            )
            embed.add_field(
                name="🎉 Access Granted",
                value=f"• {role_name} role assigned\n• Nickname updated\n• Organization verified",
                inline=False
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error in verification completion: {e}")
            embed = discord.Embed(
                title="❌ Verification Error",
                description="An error occurred. Please try again later.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)

def create_profile_embed(handle: str, profile_info: dict) -> discord.Embed:
    """Create profile confirmation embed"""
    embed = discord.Embed(
        title="🚀 Profile Found",
        description="Is this your Star Citizen profile?",
        color=0x00d4ff
    )
    
    embed.add_field(
        name="👤 Display Name",
        value=profile_info.get('display_name', 'N/A'),
        inline=True
    )
    
    embed.add_field(
        name="🔗 RSI Handle",
        value=f"`{handle}`",
        inline=True
    )
    
    if profile_info.get('enlisted_date'):
        embed.add_field(
            name="📅 Enlisted",
            value=profile_info['enlisted_date'],
            inline=True
        )
    
    if profile_info.get('avatar_url'):
        embed.set_thumbnail(url=profile_info['avatar_url'])
    
    embed.set_footer(text="Confirm this is your profile to continue")
    return embed

def create_code_embed(handle: str, code: str) -> discord.Embed:
    """Create verification code embed"""
    embed = discord.Embed(
        title="📝 Add Verification Code",
        description="Add this code to your RSI profile biography:",
        color=0xffa500
    )
    
    embed.add_field(
        name="🔑 Verification Code",
        value=f"```{code}```",
        inline=False
    )
    
    embed.add_field(
        name="📋 Instructions",
        value="1. Go to [RSI Profile Settings](https://robertsspaceindustries.com/account/settings)\n"
              "2. Click 'Edit Profile'\n"
              "3. Add the code above to your biography\n"
              "4. Save changes\n"
              "5. Click 'Complete Verification' below",
        inline=False
    )
    
    embed.set_footer(text="Code expires in 30 minutes")
    return embed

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
    """Register verification commands"""
    
    @bot.tree.command(name="verification-panel", description="Create Star Citizen verification panel")
    @discord.app_commands.default_permissions(administrator=True)
    async def verification_panel(interaction: discord.Interaction):
        """Create verification panel"""
        embed = discord.Embed(
            title="🚀 Star Citizen Verification",
            description="Verify your Star Citizen account to access exclusive features.",
            color=0x00d4ff
        )
        
        view = MinimalVerificationPanel()
        await interaction.response.send_message(embed=embed, view=view)
    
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
