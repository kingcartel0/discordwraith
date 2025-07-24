#!/usr/bin/env python3
"""
Star Citizen Commands Integration
Comprehensive command system for Star Citizen database
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging
from typing import Optional, Dict, Any
from utils.comprehensive_sc_database import ComprehensiveStarCitizenDatabase
from utils.sc_ship_tracker_enhanced import EnhancedSCShipTracker

logger = logging.getLogger(__name__)

class SCCommands:
    """Star Citizen command integration class"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = ComprehensiveStarCitizenDatabase(bot)
        self.tracker = EnhancedSCShipTracker(bot)
        
    def setup_commands(self):
        """Setup all Star Citizen commands"""
        
        @self.bot.tree.command(name="sc-ship", description="Get comprehensive Star Citizen ship information with authentic imagery")
        @app_commands.describe(ship_name="Name of the Star Citizen ship to look up")
        async def sc_ship_command(interaction: discord.Interaction, ship_name: str):
            """Get comprehensive ship information with authentic imagery"""
            await interaction.response.defer()
            
            try:
                # Get comprehensive ship data from database
                ship_data = await self.db.get_ship_with_images(ship_name)
                
                if not ship_data:
                    embed = discord.Embed(
                        title="🔍 Ship Not Found",
                        description=f"No ship found matching '{ship_name}'. Try checking the spelling or using a different name.",
                        color=0xff0000
                    )
                    await interaction.followup.send(embed=embed)
                    return
                
                # Create comprehensive ship embed with authentic data
                embed = await self.tracker.get_ship_update_embed(ship_data['name'], "ship_info")
                
                if embed:
                    await interaction.followup.send(embed=embed)
                else:
                    await interaction.followup.send("❌ Error creating ship information display")
                
                logger.info(f"Ship lookup for '{ship_name}' by {interaction.user}")
                
            except Exception as e:
                logger.error(f"Error in sc-ship command: {e}")
                await interaction.followup.send("❌ An error occurred while looking up ship information")
        
        @self.bot.tree.command(name="sc-database-status", description="Check Star Citizen database status and statistics")
        async def sc_database_status_command(interaction: discord.Interaction):
            """Check comprehensive SC database status"""
            await interaction.response.defer(ephemeral=True)
            
            try:
                import psycopg2
                from psycopg2.extras import RealDictCursor
                import os
                
                conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
                cur = conn.cursor(cursor_factory=RealDictCursor)
                
                # Get database statistics
                stats = {}
                
                # Ship count
                cur.execute("SELECT COUNT(*) as count FROM sc_ships_comprehensive")
                ship_result = cur.fetchone()
                stats['ships'] = ship_result['count'] if ship_result else 0
                
                # Manufacturer count
                cur.execute("SELECT COUNT(*) as count FROM sc_manufacturers_comprehensive")
                mfg_result = cur.fetchone()
                stats['manufacturers'] = mfg_result['count'] if mfg_result else 0
                
                # Image count
                cur.execute("SELECT COUNT(*) as count FROM sc_image_library")
                img_result = cur.fetchone()
                stats['images'] = img_result['count'] if img_result else 0
                
                # News count
                cur.execute("SELECT COUNT(*) as count FROM sc_news_comprehensive")
                news_result = cur.fetchone()
                stats['news'] = news_result['count'] if news_result else 0
                
                # Recent updates
                cur.execute("""
                    SELECT COUNT(*) as count FROM sc_ships_comprehensive 
                    WHERE last_updated > NOW() - INTERVAL '24 hours'
                """)
                recent_result = cur.fetchone()
                stats['recent_updates'] = recent_result['count'] if recent_result else 0
                
                cur.close()
                conn.close()
                
                embed = discord.Embed(
                    title="🚀 Star Citizen Database Status",
                    color=0x00d4ff,
                    timestamp=discord.utils.utcnow()
                )
                
                embed.add_field(
                    name="📊 Database Statistics",
                    value=f"🚢 **Ships:** {stats['ships']:,}\n"
                          f"🏭 **Manufacturers:** {stats['manufacturers']:,}\n"
                          f"🖼️ **Images:** {stats['images']:,}\n"
                          f"📰 **News Articles:** {stats['news']:,}",
                    inline=True
                )
                
                embed.add_field(
                    name="📈 Recent Activity",
                    value=f"🔄 **Updates (24h):** {stats['recent_updates']:,}\n"
                          f"🟢 **Database Status:** Online\n"
                          f"⚡ **Monitoring:** Active\n"
                          f"🔍 **Data Quality:** Authentic",
                    inline=True
                )
                
                embed.add_field(
                    name="🔧 System Features",
                    value="✅ Authentic RSI imagery\n"
                          "✅ Real-time price monitoring\n"
                          "✅ CCU tracking\n"
                          "✅ Warbond notifications\n"
                          "✅ Manufacturer logos\n"
                          "✅ Comprehensive specifications",
                    inline=False
                )
                
                embed.set_footer(
                    text="Enterprise-level Star Citizen database • Authentic RSI data",
                    icon_url="https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/71240/69ee8c96b4393004bac16ace63b22eef4b2bb15b.jpg"
                )
                
                await interaction.followup.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error in sc-database-status command: {e}")
                await interaction.followup.send("❌ Error accessing database status")
        
        @self.bot.tree.command(name="sc-manufacturer", description="Get Star Citizen manufacturer information with authentic branding")
        @app_commands.describe(manufacturer="Name of the Star Citizen manufacturer")
        async def sc_manufacturer_command(interaction: discord.Interaction, manufacturer: str):
            """Get comprehensive manufacturer information"""
            await interaction.response.defer()
            
            try:
                import psycopg2
                from psycopg2.extras import RealDictCursor
                import os
                
                conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
                cur = conn.cursor(cursor_factory=RealDictCursor)
                
                # Get manufacturer data
                cur.execute("""
                    SELECT * FROM sc_manufacturers_comprehensive 
                    WHERE name ILIKE %s OR code ILIKE %s
                    LIMIT 1
                """, (f"%{manufacturer}%", f"%{manufacturer}%"))
                
                manufacturer_data = cur.fetchone()
                
                if not manufacturer_data:
                    embed = discord.Embed(
                        title="🔍 Manufacturer Not Found",
                        description=f"No manufacturer found matching '{manufacturer}'.",
                        color=0xff0000
                    )
                    await interaction.followup.send(embed=embed)
                    return
                
                # Get ships by this manufacturer
                cur.execute("""
                    SELECT name, price_usd, availability_status FROM sc_ships_comprehensive 
                    WHERE manufacturer ILIKE %s 
                    ORDER BY price_usd DESC NULLS LAST 
                    LIMIT 5
                """, (f"%{manufacturer_data['name']}%",))
                
                ships = cur.fetchall()
                cur.close()
                conn.close()
                
                # Create manufacturer embed
                embed = discord.Embed(
                    title=f"🏭 {manufacturer_data['name']}",
                    description=manufacturer_data.get('description', 'Premier spacecraft manufacturer'),
                    color=0x00d4ff,
                    timestamp=discord.utils.utcnow()
                )
                
                # Company info
                company_info = []
                if manufacturer_data.get('code'):
                    company_info.append(f"**Code:** {manufacturer_data['code']}")
                if manufacturer_data.get('headquarters'):
                    company_info.append(f"**HQ:** {manufacturer_data['headquarters']}")
                if manufacturer_data.get('founded'):
                    company_info.append(f"**Founded:** {manufacturer_data['founded']}")
                if manufacturer_data.get('ceo'):
                    company_info.append(f"**CEO:** {manufacturer_data['ceo']}")
                
                if company_info:
                    embed.add_field(
                        name="🏢 Company Information",
                        value="\n".join(company_info),
                        inline=True
                    )
                
                # Featured ships
                if ships:
                    ship_list = []
                    for ship in ships:
                        price_str = f" (${ship['price_usd']:,.0f})" if ship['price_usd'] else ""
                        status_emoji = {
                            'Available': '✅',
                            'Limited': '⚠️',
                            'CCU Only': '🔄',
                            'Unavailable': '❌'
                        }.get(ship['availability_status'], '📊')
                        ship_list.append(f"{status_emoji} **{ship['name']}**{price_str}")
                    
                    embed.add_field(
                        name="🚢 Featured Ships",
                        value="\n".join(ship_list),
                        inline=True
                    )
                
                # Set manufacturer logo if available
                if manufacturer_data.get('logo_url'):
                    embed.set_thumbnail(url=manufacturer_data['logo_url'])
                
                # Set banner if available
                if manufacturer_data.get('banner_image_url'):
                    embed.set_image(url=manufacturer_data['banner_image_url'])
                
                embed.set_footer(
                    text="Star Citizen Manufacturer Database • Authentic RSI data"
                )
                
                await interaction.followup.send(embed=embed)
                
                logger.info(f"Manufacturer lookup for '{manufacturer}' by {interaction.user}")
                
            except Exception as e:
                logger.error(f"Error in sc-manufacturer command: {e}")
                await interaction.followup.send("❌ Error looking up manufacturer information")
        
        @self.bot.tree.command(name="verify", description="Verify your Star Citizen organization membership")
        @app_commands.describe(rsi_handle="Your Star Citizen RSI handle (e.g., CitizenName)")
        async def verify_command(interaction: discord.Interaction, rsi_handle: str):
            """Verify Star Citizen organization membership"""
            await interaction.response.defer(ephemeral=True)
            
            try:
                from utils.sc_verifier import StarCitizenVerifier
                verifier = StarCitizenVerifier()
                
                # First, fetch their profile to show them details for confirmation
                profile_url = f"https://robertsspaceindustries.com/citizens/{rsi_handle}"
                
                # Try to get basic profile information
                try:
                    profile_info = await verifier.get_citizen_basic_info(rsi_handle)
                    if not profile_info:
                        embed = discord.Embed(
                            title="❌ RSI Handle Not Found",
                            description=f"Could not find a Star Citizen citizen with handle `{rsi_handle}`. Please check the spelling and try again.",
                            color=0xff0000
                        )
                        await interaction.followup.send(embed=embed, ephemeral=True)
                        return
                        
                    # Show profile details for confirmation
                    embed = discord.Embed(
                        title="🚀 Confirm Your Star Citizen Profile",
                        description="Please confirm this is your Star Citizen profile:",
                        color=0x00d4ff
                    )
                    
                    embed.add_field(
                        name="RSI Handle",
                        value=f"[{rsi_handle}]({profile_url})",
                        inline=True
                    )
                    
                    if profile_info.get('display_name'):
                        embed.add_field(
                            name="Display Name",
                            value=profile_info['display_name'],
                            inline=True
                        )
                    
                    if profile_info.get('organization'):
                        embed.add_field(
                            name="Organization",
                            value=profile_info['organization'],
                            inline=True
                        )
                    
                    if profile_info.get('join_date'):
                        embed.add_field(
                            name="Citizen Since",
                            value=profile_info['join_date'],
                            inline=True
                        )
                    
                    embed.add_field(
                        name="⚠️ Important",
                        value="Make sure this is YOUR profile before continuing with verification.",
                        inline=False
                    )
                    
                    view = ProfileConfirmationView(rsi_handle, profile_info)
                    await interaction.followup.send(embed=embed, view=view, ephemeral=True)
                    
                except Exception as profile_error:
                    logger.warning(f"Could not fetch profile details for {rsi_handle}: {profile_error}")
                    # Fall back to basic verification if profile fetch fails
                    embed = discord.Embed(
                        title="🚀 Star Citizen Verification",
                        description=f"Could not fetch profile details, but you can still verify `{rsi_handle}`",
                        color=0x00d4ff
                    )
                    
                    embed.add_field(
                        name="RSI Handle",
                        value=f"[{rsi_handle}]({profile_url})",
                        inline=False
                    )
                    
                    embed.add_field(
                        name="Continue Verification?",
                        value="Click 'Yes, this is my profile' to continue with verification",
                        inline=False
                    )
                    
                    view = ProfileConfirmationView(rsi_handle, {})
                    await interaction.followup.send(embed=embed, view=view, ephemeral=True)
                
            except Exception as e:
                logger.error(f"Error in verify command: {e}")
                await interaction.followup.send("❌ Error starting verification process", ephemeral=True)
        
        @self.bot.tree.command(name="profile", description="View Star Citizen profile information")
        @app_commands.describe(user="Discord user to check (optional)")
        async def profile_command(interaction: discord.Interaction, user: discord.Member = None):
            """View Star Citizen profile information"""
            await interaction.response.defer()
            
            target_user = user or interaction.user
            
            try:
                # Get user verification status from database
                import psycopg2
                from psycopg2.extras import RealDictCursor
                import os
                
                conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
                cur = conn.cursor(cursor_factory=RealDictCursor)
                
                cur.execute("""
                    SELECT rsi_handle, verified_at, organization_status 
                    FROM user_verification 
                    WHERE discord_id = %s AND guild_id = %s
                """, (target_user.id, interaction.guild.id))
                
                verification_data = cur.fetchone()
                cur.close()
                conn.close()
                
                if not verification_data:
                    embed = discord.Embed(
                        title="❌ Profile Not Found",
                        description=f"{target_user.display_name} has not verified their Star Citizen account.",
                        color=0xff0000
                    )
                    embed.add_field(
                        name="Get Verified",
                        value="Use `/verify <your_rsi_handle>` to link your Star Citizen account",
                        inline=False
                    )
                else:
                    embed = discord.Embed(
                        title=f"🚀 {target_user.display_name}'s Star Citizen Profile",
                        color=0x00d4ff
                    )
                    
                    embed.add_field(
                        name="RSI Handle",
                        value=f"[{verification_data['rsi_handle']}](https://robertsspaceindustries.com/citizens/{verification_data['rsi_handle']})",
                        inline=True
                    )
                    
                    embed.add_field(
                        name="Organization Status",
                        value=verification_data['organization_status'] or "Unknown",
                        inline=True
                    )
                    
                    embed.add_field(
                        name="Verified Since",
                        value=f"<t:{int(verification_data['verified_at'].timestamp())}:R>",
                        inline=True
                    )
                    
                    embed.set_thumbnail(url=target_user.display_avatar.url)
                
                await interaction.followup.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error in profile command: {e}")
                await interaction.followup.send("❌ Error retrieving profile information")
        
        @self.bot.tree.command(name="verification-panel", description="Create a verification panel for new members")
        @app_commands.default_permissions(administrator=True)
        async def verification_panel_command(interaction: discord.Interaction):
            """Create verification panel for guild setup"""
            await interaction.response.defer(ephemeral=True)
            
            try:
                embed = discord.Embed(
                    title="🚀 CARTEL Organization Verification",
                    description="Welcome to CARTEL! To gain access to member channels, you must verify your Star Citizen organization membership.",
                    color=0x00d4ff
                )
                
                embed.add_field(
                    name="📋 Requirements",
                    value="• Active CARTEL organization member\n• Public RSI profile\n• Valid Star Citizen account",
                    inline=False
                )
                
                embed.add_field(
                    name="🔧 How to Verify",
                    value="1. Click the 'Start Verification' button below\n2. Follow the instructions to add code to your RSI profile\n3. Complete the verification process\n4. Receive your verified member role automatically",
                    inline=False
                )
                
                embed.add_field(
                    name="❓ Need Help?",
                    value="Contact a staff member if you encounter any issues during verification.",
                    inline=False
                )
                
                embed.set_footer(text="CARTEL • Star Citizen Organization")
                embed.set_thumbnail(url="https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/71240/69ee8c96b4393004bac16ace63b22eef4b2bb15b.jpg")
                
                view = VerificationPanelView()
                await interaction.followup.send("✅ Verification panel created successfully!", ephemeral=True)
                await interaction.followup.send(embed=embed, view=view)
                
            except Exception as e:
                logger.error(f"Error creating verification panel: {e}")
                await interaction.followup.send("❌ Error creating verification panel", ephemeral=True)
        
        logger.info("✅ Star Citizen commands registered successfully")

class ProfileConfirmationView(discord.ui.View):
    """View for confirming profile details before verification"""
    
    def __init__(self, rsi_handle: str, profile_info: dict):
        super().__init__(timeout=600)  # 10 minutes
        self.rsi_handle = rsi_handle
        self.profile_info = profile_info
    
    @discord.ui.button(label="Yes, this is my profile", style=discord.ButtonStyle.primary, emoji="✅")
    async def confirm_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Confirm profile and start verification process"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            # Generate verification code
            import secrets
            verification_code = f"DISCORD-{secrets.token_hex(4).upper()}"
            
            embed = discord.Embed(
                title="🚀 Star Citizen Verification",
                description=f"Perfect! Now let's verify your ownership of `{self.rsi_handle}`",
                color=0x00d4ff
            )
            
            embed.add_field(
                name="📝 Step 1: Add Code to RSI Profile",
                value=f"Visit [your RSI profile settings](https://robertsspaceindustries.com/account/settings) and add this code to your biography:\n```{verification_code}```",
                inline=False
            )
            
            embed.add_field(
                name="🔍 Step 2: Complete Verification",
                value="Click the button below once you've updated your profile",
                inline=False
            )
            
            embed.add_field(
                name="ℹ️ Requirements",
                value="• Must be a member of the CARTEL organization\n• Code must be visible in your RSI profile biography\n• Profile must be public",
                inline=False
            )
            
            view = VerificationView(self.rsi_handle, verification_code)
            await interaction.followup.send(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error starting verification: {e}")
            await interaction.followup.send("❌ Error starting verification process", ephemeral=True)
    
    @discord.ui.button(label="No, this is not my profile", style=discord.ButtonStyle.secondary, emoji="❌")
    async def reject_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Reject profile and ask for correct handle"""
        embed = discord.Embed(
            title="🔄 Enter Correct RSI Handle",
            description="Please use the `/verify` command again with your correct RSI handle.",
            color=0xff9900
        )
        
        embed.add_field(
            name="Example",
            value="`/verify your_actual_handle`",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

class VerificationView(discord.ui.View):
    """View for completing verification"""
    
    def __init__(self, rsi_handle: str, verification_code: str):
        super().__init__(timeout=1800)  # 30 minutes
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
    
    @discord.ui.button(label="Complete Verification", style=discord.ButtonStyle.primary, emoji="✅")
    async def complete_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Complete the verification process"""
        await interaction.response.defer(ephemeral=True)
        
        try:
            from utils.sc_verifier import StarCitizenVerifier
            verifier = StarCitizenVerifier()
            
            # Check if code is in profile
            has_code = await verifier.check_profile_biography(self.rsi_handle, self.verification_code)
            
            if not has_code:
                embed = discord.Embed(
                    title="❌ Verification Code Not Found",
                    description=f"Could not find the verification code in your RSI profile biography. Please ensure:\n\n• Code `{self.verification_code}` is added to your profile\n• Your profile is public\n• You've saved the changes",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Check organization membership
            is_member = await verifier.check_organization_membership(self.rsi_handle, "CARTEL")
            
            if not is_member:
                embed = discord.Embed(
                    title="❌ Organization Membership Required",
                    description="You must be a member of the CARTEL organization to verify. Please join CARTEL and try again.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return
            
            # Save verification to database
            import psycopg2
            import os
            from datetime import datetime
            
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cur = conn.cursor()
            
            cur.execute("""
                INSERT INTO user_verification (discord_id, guild_id, rsi_handle, verified_at, organization_status)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (discord_id, guild_id) DO UPDATE SET
                    rsi_handle = EXCLUDED.rsi_handle,
                    verified_at = EXCLUDED.verified_at,
                    organization_status = EXCLUDED.organization_status
            """, (interaction.user.id, interaction.guild.id, self.rsi_handle, datetime.now(), "CARTEL Member"))
            
            conn.commit()
            cur.close()
            conn.close()
            
            # Assign verified role
            guild = interaction.guild
            verified_role = discord.utils.get(guild.roles, name="Verified")
            if verified_role:
                await interaction.user.add_roles(verified_role)
            
            embed = discord.Embed(
                title="✅ Verification Complete!",
                description=f"Successfully verified as CARTEL member `{self.rsi_handle}`",
                color=0x00ff00
            )
            embed.add_field(
                name="Welcome to CARTEL!",
                value="You now have access to member channels and features.",
                inline=False
            )
            
            await interaction.followup.send(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error completing verification: {e}")
            await interaction.followup.send("❌ Error during verification process", ephemeral=True)

class VerificationPanelView(discord.ui.View):
    """Persistent view for verification panel"""
    
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="Start Verification", style=discord.ButtonStyle.primary, emoji="🚀", custom_id="start_verification")
    async def start_verification(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Start verification process"""
        try:
            # Check if interaction is already acknowledged
            if interaction.response.is_done():
                logger.warning("Interaction already acknowledged, using followup")
                modal = RSIHandleModal()
                await interaction.followup.send_modal(modal)
            else:
                modal = RSIHandleModal()
                await interaction.response.send_modal(modal)
        except discord.HTTPException as e:
            logger.error(f"HTTPException in start_verification: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ Error starting verification. Please try again.", ephemeral=True)
            else:
                await interaction.followup.send("❌ Error starting verification. Please try again.", ephemeral=True)

class RSIHandleModal(discord.ui.Modal):
    """Modal for collecting RSI handle"""
    
    def __init__(self):
        super().__init__(title="Enter Your RSI Handle")
        
        self.rsi_handle = discord.ui.TextInput(
            label="RSI Handle",
            placeholder="Enter your Star Citizen RSI handle...",
            style=discord.TextStyle.short,
            max_length=50,
            required=True
        )
        self.add_item(self.rsi_handle)
    
    async def on_submit(self, interaction: discord.Interaction):
        rsi_handle = self.rsi_handle.value.strip()
        
        # Generate verification code
        import secrets
        verification_code = f"DISCORD-{secrets.token_hex(4).upper()}"
        
        embed = discord.Embed(
            title="🚀 Star Citizen Verification",
            description="Follow these steps to complete verification:",
            color=0x00d4ff
        )
        
        embed.add_field(
            name="📝 Step 1: Add Code to RSI Profile",
            value=f"Visit [your RSI profile](https://robertsspaceindustries.com/account/settings) and add this code to your biography:\n```{verification_code}```",
            inline=False
        )
        
        embed.add_field(
            name="🔍 Step 2: Complete Verification",
            value="Click the button below once you've updated your profile",
            inline=False
        )
        
        view = VerificationView(rsi_handle, verification_code)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

# Global setup function
def setup_sc_commands(bot):
    """Setup Star Citizen commands on the bot"""
    sc_commands = SCCommands(bot)
    sc_commands.setup_commands()
    
    # Register persistent views
    bot.add_view(VerificationPanelView())
    
    return sc_commands