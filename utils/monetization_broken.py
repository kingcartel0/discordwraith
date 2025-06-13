import discord
from discord.ext import commands
import logging
from utils.licensing import licensing_system
import psycopg2
import psycopg2.extras
import secrets
import string
import os

logger = logging.getLogger(__name__)

class MonetizationSystem:
    """Discord native monetization system for bot licensing"""
    
    def __init__(self):
        self.license_sku_id = "1382892988174172170"  # CARTEL Bot License SKU ID
        
    def generate_license_code(self) -> str:
        """Generate a new CARTEL license code"""
        digits = ''.join(secrets.choice(string.digits) for _ in range(15))
        return f"CARTEL-{digits}"
    
    async def handle_entitlement_create(self, entitlement: discord.Entitlement, bot_instance=None):
        """Handle when user purchases a license through Discord monetization"""
        try:
            logger.info(f"Processing entitlement creation: {entitlement.id} for user {entitlement.user_id}")
            
            # Check if this is our license SKU
            if str(entitlement.sku_id) != self.license_sku_id:
                logger.warning(f"Unknown SKU ID: {entitlement.sku_id} (expected: {self.license_sku_id})")
                return
            
            # Generate new license code
            license_code = self.generate_license_code()
            
            # Store the purchase record in database
            success = self.store_purchase_record(
                str(entitlement.id),
                entitlement.user_id or 0,
                license_code,
                str(entitlement.sku_id)
            )
            
            if not success:
                logger.error(f"Failed to store purchase record for entitlement {entitlement.id}")
                return
            
            # Create the license in the licensing system (but don't activate it yet)
            licensing_system.create_unactivated_license(license_code, entitlement.user_id or 0)
            
            # DM the user with their license code
            await self.send_license_dm(entitlement.user_id or 0, license_code, str(entitlement.id), bot_instance)
            
            # Send purchase notification to lifecycle channel
            await self.send_purchase_notification(entitlement, license_code, bot_instance)
            
            logger.info(f"Successfully processed purchase for user {entitlement.user_id}: {license_code}")
            
        except Exception as e:
            logger.error(f"Error processing entitlement creation: {e}")
    
    def store_purchase_record(self, entitlement_id: str, user_id: int, license_code: str, sku_id: str) -> bool:
        """Store purchase record in database"""
        try:
            database_url = os.environ.get('DATABASE_URL')
            with psycopg2.connect(database_url) as conn:
                with conn.cursor() as cursor:
                    # Create purchases table if it doesn't exist
                    cursor.execute('''
                        CREATE TABLE IF NOT EXISTS purchases (
                            id SERIAL PRIMARY KEY,
                            entitlement_id TEXT UNIQUE NOT NULL,
                            user_id BIGINT NOT NULL,
                            license_code TEXT NOT NULL,
                            sku_id TEXT NOT NULL,
                            purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            dm_sent BOOLEAN DEFAULT FALSE
                        )
                    ''')
                    
                    # Insert purchase record
                    cursor.execute('''
                        INSERT INTO purchases (entitlement_id, user_id, license_code, sku_id)
                        VALUES (%s, %s, %s, %s)
                    ''', (entitlement_id, user_id, license_code, sku_id))
                    conn.commit()
            return True
            
        except Exception as e:
            logger.error(f"Database error storing purchase: {e}")
            return False
    
    async def send_license_dm(self, user_id: int, license_code: str, entitlement_id: str, bot_instance=None):
        """Send license code to user via DM"""
        try:
            import discord
            
            # Use passed bot instance or try to get it from globals
            if bot_instance is None:
                logger.error("No bot instance provided for DM sending")
                self.mark_dm_failed(entitlement_id)
                return
            
            # Check if bot is ready
            if not bot_instance.is_ready():
                logger.warning("Bot is not ready, marking DM as failed for retry")
                self.mark_dm_failed(entitlement_id)
                return
            
            user = bot_instance.get_user(user_id)
            if not user:
                try:
                    user = await bot_instance.fetch_user(user_id)
                except Exception as fetch_error:
                    logger.error(f"Could not fetch user {user_id}: {fetch_error}")
                    self.mark_dm_failed(entitlement_id)
                    return
            
            if not user:
                logger.error(f"User {user_id} not found")
                self.mark_dm_failed(entitlement_id)
                return
            
            # Create embed with license information
            embed = discord.Embed(
                title="🎉 License Purchase Complete",
                description="Thank you for purchasing a CARTEL Bot license!",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="📝 Your License Code",
                value=f"```{license_code}```",
                inline=False
            )
            
            embed.add_field(
                name="🔧 How to Activate",
                value=(
                    "1. Go to your Discord server\n"
                    "2. Use any bot command\n"
                    "3. Click 'Activate License' when prompted\n"
                    "4. Enter your license code above"
                ),
                inline=False
            )
            
            embed.add_field(
                name="⚠️ Important Notes",
                value=(
                    "• This license works for ONE server only\n"
                    "• Only server administrators can activate licenses\n"
                    "• Keep this code safe - we cannot recover lost codes\n"
                    "• License activation is permanent and cannot be transferred"
                ),
                inline=False
            )
            
            embed.add_field(
                name="🆔 Transaction ID",
                value=f"`{entitlement_id}`",
                inline=False
            )
            
            embed.set_footer(
                text="Need help? Contact support in the CARTEL Discord server",
                icon_url="https://cdn.discordapp.com/emojis/1234567890123456789.png"
            )
            
            # Send DM
            await user.send(embed=embed)
            
            # Update database to mark DM as sent
            self.mark_dm_sent(entitlement_id)
            
            logger.info(f"Successfully sent license DM to user {user_id}")
            
        except discord.Forbidden:
            logger.warning(f"Could not DM user {user_id} - DMs disabled")
            # Store that DM failed for manual follow-up
            self.mark_dm_failed(entitlement_id)
            
        except Exception as e:
            logger.error(f"Error sending license DM to user {user_id}: {e}")
    
    async def send_purchase_notification(self, entitlement, license_code: str, bot_instance):
        """Send purchase notification to lifecycle events channel"""
        try:
            from utils.guild_config import GuildConfigDatabase
            
            if not bot_instance or not bot_instance.is_ready():
                logger.warning("Bot not ready for purchase notification")
                return
            
            # Get user details
            user = bot_instance.get_user(entitlement.user_id)
            if not user:
                try:
                    user = await bot_instance.fetch_user(entitlement.user_id)
                except Exception:
                    logger.error(f"Could not fetch user {entitlement.user_id} for notification")
                    return
            
            # Find lifecycle channel across all guilds
            guild_config_db = GuildConfigDatabase()
            lifecycle_channel = None
            for guild in bot_instance.guilds:
                channel_id = guild_config_db.get_lifecycle_channel_id(guild.id)
                if channel_id:
                    lifecycle_channel = bot_instance.get_channel(channel_id)
                    if lifecycle_channel:
                        break
            
            if not lifecycle_channel:
                logger.warning("No lifecycle channel configured for purchase notifications")
                return
            
            # Create purchase notification embed
            embed = discord.Embed(
                title="💳 Bot License Purchase",
                description=f"**{user.display_name}** purchased a CARTEL Bot license",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            
            # Set user avatar as thumbnail, fallback to guild icon
            if user.avatar:
                embed.set_thumbnail(url=user.avatar.url)
            elif lifecycle_channel.guild.icon:
                embed.set_thumbnail(url=lifecycle_channel.guild.icon.url)
            
            # Set user banner as image, fallback to guild icon
            try:
                # Fetch full user object to get banner
                full_user = await bot_instance.fetch_user(entitlement.user_id)
                if full_user.banner:
                    embed.set_image(url=full_user.banner.url)
                elif lifecycle_channel.guild.icon:
                    embed.set_image(url=lifecycle_channel.guild.icon.url)
            except Exception:
                if lifecycle_channel.guild.icon:
                    embed.set_image(url=lifecycle_channel.guild.icon.url)
            
            embed.add_field(
                name="📝 License Code",
                value=f"`{license_code}`",
                inline=True
            )
            
            embed.add_field(
                name="👤 User",
                value=f"{user.mention}\n`{user.id}`",
                inline=True
            )
            
            embed.add_field(
                name="🆔 Transaction ID",
                value=f"`{entitlement.id}`",
                inline=True
            )
            
            embed.add_field(
                name="📊 SKU ID",
                value=f"`{entitlement.sku_id}`",
                inline=True
            )
            
            embed.add_field(
                name="🔄 Status",
                value="✅ Unactivated\n(Ready for use)",
                inline=True
            )
            
            embed.add_field(
                name="💰 Purchase Type",
                value="One-time Purchase",
                inline=True
            )
            
            embed.set_footer(
                text="Discord Bot Monetization • CARTEL License System",
                icon_url=bot_instance.user.avatar.url if bot_instance.user.avatar else None
            )
            
            # Create revocation button view for bot managers
            view = PurchaseNotificationView(license_code, entitlement.id, entitlement.user_id)
            
            await lifecycle_channel.send(embed=embed, view=view)
            logger.info(f"Sent purchase notification to lifecycle channel for user {entitlement.user_id}")
            
        except Exception as e:
            logger.error(f"Error sending purchase notification: {e}")
    
    def mark_dm_sent(self, entitlement_id: str):
        """Mark that DM was successfully sent"""
        try:
            database_url = os.environ.get('DATABASE_URL')
            with psycopg2.connect(database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        UPDATE purchases 
                        SET dm_sent = TRUE 
                        WHERE entitlement_id = %s
                    ''', (entitlement_id,))
                    conn.commit()
            
        except Exception as e:
            logger.error(f"Error marking DM as sent: {e}")
    
    def mark_dm_failed(self, entitlement_id: str):
        """Mark that DM failed to send"""
        try:
            database_url = os.environ.get('DATABASE_URL')
            with psycopg2.connect(database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        UPDATE purchases 
                        SET dm_sent = FALSE
                        WHERE entitlement_id = %s
                    ''', (entitlement_id,))
                    conn.commit()
            
        except Exception as e:
            logger.error(f"Error marking DM as failed: {e}")
    
    def get_purchase_by_user(self, user_id: int):
        """Get purchase records for a user"""
        try:
            database_url = os.environ.get('DATABASE_URL')
            with psycopg2.connect(database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        SELECT entitlement_id, license_code, purchased_at, dm_sent
                        FROM purchases 
                        WHERE user_id = %s
                        ORDER BY purchased_at DESC
                    ''', (user_id,))
                    
                    results = cursor.fetchall()
                    
                    return [
                        {
                            'entitlement_id': row[0],
                            'license_code': row[1],
                            'purchased_at': row[2],
                            'dm_sent': row[3]
                        }
                        for row in results
                    ]
            
        except Exception as e:
            logger.error(f"Error fetching purchases for user {user_id}: {e}")
            return []
    
    def get_failed_dms(self):
        """Get purchases where DM failed to send"""
        try:
            database_url = os.environ.get('DATABASE_URL')
            with psycopg2.connect(database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        SELECT entitlement_id, user_id, license_code
                        FROM purchases 
                        WHERE dm_sent = FALSE
                        ORDER BY purchased_at ASC
                    ''')
                    
                    results = cursor.fetchall()
                    
                    return [
                        {
                            'entitlement_id': row[0],
                            'user_id': row[1],
                            'license_code': row[2]
                        }
                        for row in results
                    ]
            
        except Exception as e:
            logger.error(f"Error fetching failed DMs: {e}")
            return []


class PurchaseNotificationView(discord.ui.View):
    """View for purchase notification with revocation button for bot managers"""
    
    def __init__(self, license_code: str, entitlement_id: str, user_id: int):
        super().__init__(timeout=None)
        self.license_code = license_code
        self.entitlement_id = entitlement_id
        self.user_id = user_id
    
    @discord.ui.button(
        label="🗑️ Revoke License",
        style=discord.ButtonStyle.danger,
        custom_id="revoke_license_button"
    )
    async def revoke_license(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Revoke license - only for bot managers"""
        try:
            # Import bot manager check function from bot.py
            import sys
            if 'bot' in sys.modules:
                bot_module = sys.modules['bot']
                is_bot_manager = getattr(bot_module, 'is_bot_manager', None)
            else:
                is_bot_manager = None
            
            # Check if user is a bot manager
            if not is_bot_manager:
                await interaction.response.send_message(
                    "❌ Bot manager system not available.",
                    ephemeral=True
                )
                return
                
            if not is_bot_manager(interaction.user.id):
                await interaction.response.send_message(
                    "❌ Only bot managers can revoke licenses.",
                    ephemeral=True
                )
                return
            
            # Import licensing system
            from utils.licensing import LicensingSystem
            licensing_system = LicensingSystem()
            
            # Revoke the license
            success = licensing_system.revoke_license(self.license_code)
            
            if success:
                # Update the embed to show revocation
                if interaction.message and hasattr(interaction.message, 'embeds') and interaction.message.embeds:
                    embed = interaction.message.embeds[0]
                    
                    # Update status field
                    for i, field in enumerate(embed.fields):
                        if field.name == "🔄 Status":
                            embed.set_field_at(
                                i,
                                name="🔄 Status",
                                value="❌ **REVOKED**\n(License disabled)",
                                inline=True
                            )
                            break
                    
                    # Change embed color to red
                    embed.color = discord.Color.red()
                    
                    # Add revocation info
                    embed.add_field(
                        name="🛑 Revoked By",
                        value=f"{interaction.user.mention}\n`{interaction.user.id}`",
                        inline=True
                    )
                    
                    embed.add_field(
                        name="🕐 Revoked At",
                        value=f"<t:{int(discord.utils.utcnow().timestamp())}:f>",
                        inline=True
                    )
                    
                    # Disable the button
                    button.disabled = True
                    button.label = "✅ License Revoked"
                    button.style = discord.ButtonStyle.secondary
                    
                    await interaction.response.edit_message(embed=embed, view=self)
                else:
                    # No embed found, just disable button
                    button.disabled = True
                    button.label = "✅ License Revoked"
                    button.style = discord.ButtonStyle.secondary
                    await interaction.response.edit_message(view=self)
                
                # Log the revocation
                logger.info(f"License {self.license_code} revoked by bot manager {interaction.user.id}")
                
            else:
                await interaction.response.send_message(
                    f"❌ Failed to revoke license `{self.license_code}`. It may already be revoked or not exist.",
                    ephemeral=True
                )
                
        except Exception as e:
            logger.error(f"Error revoking license: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while revoking the license.",
                ephemeral=True
            )


# Global monetization system instance
monetization_system = MonetizationSystem()