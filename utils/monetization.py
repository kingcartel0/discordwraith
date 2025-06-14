import logging
import random
import string
import psycopg2
import psycopg2.extras
import discord
import os
from datetime import datetime

logger = logging.getLogger(__name__)

class MonetizationSystem:
    """Discord native monetization system for bot licensing"""
    
    def __init__(self):
        import os
        self.database_url = os.getenv('DATABASE_URL')
        self._init_database()
    
    def _init_database(self):
        """Initialize the database tables for monetization"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            # Create purchase records table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS purchase_records (
                    id SERIAL PRIMARY KEY,
                    entitlement_id TEXT UNIQUE NOT NULL,
                    transaction_id TEXT,
                    user_id BIGINT NOT NULL,
                    license_code TEXT UNIQUE NOT NULL,
                    sku_id TEXT NOT NULL,
                    purchase_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    dm_sent BOOLEAN DEFAULT FALSE,
                    dm_failed BOOLEAN DEFAULT FALSE
                )
            ''')
            
            # Add transaction_id column if it doesn't exist (for existing databases)
            cursor.execute('''
                ALTER TABLE purchase_records 
                ADD COLUMN IF NOT EXISTS transaction_id TEXT
            ''')
            
            # Create index for transaction_id searches
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_purchase_records_transaction_id 
                ON purchase_records(transaction_id)
            ''')
            
            conn.commit()
            cursor.close()
            conn.close()
            logger.info("Monetization database initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing monetization database: {e}")
    
    def generate_license_code(self) -> str:
        """Generate a new CARTEL license code"""
        while True:
            # Generate 15 random digits
            digits = ''.join(random.choices(string.digits, k=15))
            license_code = f"CARTEL-{digits}"
            
            # Check if this code already exists
            try:
                conn = psycopg2.connect(self.database_url)
                cursor = conn.cursor()
                cursor.execute("SELECT 1 FROM purchase_records WHERE license_code = %s", (license_code,))
                
                if not cursor.fetchone():
                    cursor.close()
                    conn.close()
                    return license_code
                    
                cursor.close()
                conn.close()
                
            except Exception as e:
                logger.error(f"Error checking license code uniqueness: {e}")
                # Continue to try another code
    
    def generate_transaction_id(self) -> str:
        """Generate a unique transaction ID"""
        while True:
            # Generate transaction ID in format TXN-XXXXXXXXXX (10 random alphanumeric characters)
            chars = ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
            transaction_id = f"TXN-{chars}"
            
            # Check if this transaction ID already exists
            try:
                conn = psycopg2.connect(self.database_url)
                cursor = conn.cursor()
                cursor.execute("SELECT 1 FROM purchase_records WHERE transaction_id = %s", (transaction_id,))
                
                if not cursor.fetchone():
                    cursor.close()
                    conn.close()
                    return transaction_id
                    
                cursor.close()
                conn.close()
                
            except Exception as e:
                logger.error(f"Error checking transaction ID uniqueness: {e}")
                # Continue to try another transaction ID
    
    async def handle_entitlement_create(self, entitlement: discord.Entitlement, bot_instance=None):
        """Handle when user purchases a license through Discord monetization"""
        try:
            logger.info(f"Processing purchase for user {entitlement.user_id}, entitlement {entitlement.id}")
            
            # Ensure user_id is valid
            if not entitlement.user_id:
                logger.error("Entitlement has no user_id")
                return
            
            # Generate unique license code and transaction ID
            license_code = self.generate_license_code()
            transaction_id = self.generate_transaction_id()
            
            # Store purchase record with transaction ID
            success = self.store_purchase_record(
                str(entitlement.id), 
                int(entitlement.user_id), 
                license_code, 
                str(entitlement.sku_id),
                transaction_id
            )
            
            if success:
                logger.info(f"Purchase record stored for user {entitlement.user_id}: {license_code}")
                
                # Send license via DM with transaction ID (with error handling)
                try:
                    await self.send_license_dm(int(entitlement.user_id), license_code, str(entitlement.id), bot_instance, transaction_id)
                    logger.info(f"License DM sent successfully to user {entitlement.user_id}")
                except Exception as dm_error:
                    logger.error(f"Failed to send license DM to user {entitlement.user_id}: {dm_error}")
                
                # Send purchase notification to lifecycle channels (with error handling)
                try:
                    await self.send_purchase_notification(entitlement, license_code, bot_instance, transaction_id)
                    logger.info(f"Purchase notification sent for user {entitlement.user_id}")
                except Exception as notif_error:
                    logger.error(f"Failed to send purchase notification for user {entitlement.user_id}: {notif_error}")
                
            else:
                logger.error(f"Failed to store purchase record for user {entitlement.user_id}")
                
        except Exception as e:
            logger.error(f"Error handling entitlement creation: {e}")
    
    def store_purchase_record(self, entitlement_id: str, user_id: int, license_code: str, sku_id: str, transaction_id: str | None = None) -> bool:
        """Store purchase record in database with transaction ID"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO purchase_records (entitlement_id, user_id, license_code, sku_id, transaction_id)
                VALUES (%s, %s, %s, %s, %s)
            ''', (entitlement_id, user_id, license_code, sku_id, transaction_id))
            
            conn.commit()
            cursor.close()
            conn.close()
            
            logger.info(f"Stored purchase record: {license_code} for user {user_id} with transaction ID: {transaction_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing purchase record: {e}")
            return False
    
    def search_by_transaction_id(self, transaction_id: str) -> dict | None:
        """Search purchase records by transaction ID"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute('''
                        SELECT entitlement_id, transaction_id, user_id, license_code, sku_id, purchase_date, dm_sent, dm_failed
                        FROM purchase_records 
                        WHERE transaction_id = %s
                    ''', (transaction_id,))
                    
                    result = cursor.fetchone()
                    return dict(result) if result else None
            
        except psycopg2.Error as e:
            logger.error(f"Database error searching by transaction ID '{transaction_id}': {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error searching by transaction ID '{transaction_id}': {e}")
            return None
    
    def search_by_license_code(self, license_code: str) -> dict | None:
        """Search purchase records by license code"""
        try:
            with psycopg2.connect(self.database_url) as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute('''
                        SELECT entitlement_id, transaction_id, user_id, license_code, sku_id, purchase_date, dm_sent, dm_failed
                        FROM purchase_records 
                        WHERE license_code = %s
                    ''', (license_code,))
                    
                    result = cursor.fetchone()
                    return dict(result) if result else None
            
        except psycopg2.Error as e:
            logger.error(f"Database error searching by license code '{license_code}': {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error searching by license code '{license_code}': {e}")
            return None
    
    async def send_license_dm(self, user_id: int, license_code: str, entitlement_id: str, bot_instance=None, transaction_id: str | None = None):
        """Send license code to user via DM"""
        if not bot_instance:
            logger.warning("Bot instance not available for DM sending")
            return
            
        try:
            user = await bot_instance.fetch_user(user_id)
            if not user:
                logger.error(f"Could not fetch user {user_id} for license DM")
                self.mark_dm_failed(entitlement_id)
                return
            
            embed = discord.Embed(
                title="🎉 License Purchase Confirmed!",
                description="Thank you for your purchase! Your CARTEL license code is ready.",
                color=discord.Color.green()
            )
            
            embed.add_field(
                name="🔑 Your License Code",
                value=f"```{license_code}```",
                inline=False
            )
            
            if transaction_id:
                embed.add_field(
                    name="🧾 Transaction ID",
                    value=f"```{transaction_id}```",
                    inline=False
                )
            
            embed.add_field(
                name="📋 How to Use",
                value="Use `/check_server_license` in any server to activate your license and gain access to premium features.",
                inline=False
            )
            
            embed.add_field(
                name="💎 Premium Features",
                value="• Priority support\n• Advanced verification features\n• Custom bot configurations\n• Exclusive updates",
                inline=False
            )
            
            embed.set_footer(text="Keep this license code safe - you'll need it to access premium features!")
            
            try:
                await user.send(embed=embed)
                self.mark_dm_sent(entitlement_id)
                logger.info(f"Successfully sent license DM to user {user_id}")
            except discord.Forbidden:
                logger.warning(f"Cannot send DM to user {user_id} - DMs disabled")
                self.mark_dm_failed(entitlement_id)
            except Exception as dm_error:
                logger.error(f"Error sending DM to user {user_id}: {dm_error}")
                self.mark_dm_failed(entitlement_id)
            
        except Exception as e:
            logger.error(f"Error sending license DM to user {user_id}: {e}")
    
    async def send_purchase_notification(self, entitlement, license_code: str, bot_instance, transaction_id: str = None):
        """Send purchase notification to lifecycle events channel"""
        try:
            from utils.guild_config import GuildConfigDatabase
            
            if not bot_instance or not bot_instance.is_ready():
                logger.warning("Bot not ready for purchase notification")
                return
            
            # Get user information
            try:
                user = await bot_instance.fetch_user(entitlement.user_id)
                if not user:
                    logger.error(f"Could not fetch user {entitlement.user_id} for notification")
                    return
            except Exception:
                logger.error(f"Could not fetch user {entitlement.user_id} for notification")
                return
            
            # Find lifecycle channel across all guilds with error handling
            lifecycle_channel = None
            try:
                guild_config_db = GuildConfigDatabase()
                if bot_instance.guilds:
                    for guild in bot_instance.guilds:
                        try:
                            # Use lifecycle channel for purchase notifications
                            channel_id = guild_config_db.get_lifecycle_channel_id(guild.id)
                            if channel_id:
                                lifecycle_channel = bot_instance.get_channel(channel_id)
                                if lifecycle_channel:
                                    logger.info(f"Found lifecycle channel for purchase notification in guild {guild.name}: #{lifecycle_channel.name}")
                                    break
                        except Exception as e:
                            logger.warning(f"Error checking lifecycle channel for guild {guild.id}: {e}")
                            continue
            except Exception as e:
                logger.error(f"Error initializing guild config database: {e}")
            
            if not lifecycle_channel:
                logger.warning("No lifecycle channel configured for purchase notifications")
                return
            
            # Create rich embed with user information
            embed = discord.Embed(
                title="💰 New License Purchase",
                description=f"**{user.display_name}** purchased a CARTEL license!",
                color=discord.Color.gold()
            )
            
            # Add user avatar as thumbnail
            if user.avatar:
                embed.set_thumbnail(url=user.avatar.url)
            
            # Add user banner as image if available
            if hasattr(user, 'banner') and user.banner:
                embed.set_image(url=user.banner.url)
            elif hasattr(user, 'guild') and user.guild and user.guild.icon:
                embed.set_image(url=user.guild.icon.url)
            
            embed.add_field(
                name="👤 User Details",
                value=f"**Name:** {user.display_name}\n**ID:** `{user.id}`\n**Mention:** {user.mention}",
                inline=True
            )
            
            embed.add_field(
                name="🔑 License Info",
                value=f"**Code:** `{license_code}`\n**SKU:** `{entitlement.sku_id}`",
                inline=True
            )
            
            embed.add_field(
                name="🔄 Status",
                value="✅ **ACTIVE**\n(Ready to use)",
                inline=True
            )
            
            # Use the provided transaction ID or fallback
            display_transaction_id = transaction_id if transaction_id else "Not Available"
            
            embed.add_field(
                name="📊 Transaction Details",
                value=f"**Serial Code:** `{license_code}`\n**Transaction ID:** `{display_transaction_id}`\n**Entitlement:** `{entitlement.id}`\n**Date:** <t:{int(datetime.utcnow().timestamp())}:f>",
                inline=False
            )
            
            embed.set_footer(
                text="Bot managers can revoke this license using the button below",
                icon_url=bot_instance.user.avatar.url if bot_instance.user.avatar else None
            )
            
            # Create view with revoke button for bot managers
            view = PurchaseNotificationView(license_code, entitlement.id, entitlement.user_id)
            
            await lifecycle_channel.send(embed=embed, view=view)
            logger.info(f"Sent purchase notification for user {user.display_name} ({user.id})")
            
        except Exception as e:
            logger.error(f"Error sending purchase notification: {e}")
    
    def mark_dm_sent(self, entitlement_id: str):
        """Mark that DM was successfully sent"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE purchase_records 
                SET dm_sent = TRUE, dm_failed = FALSE 
                WHERE entitlement_id = %s
            ''', (entitlement_id,))
            
            conn.commit()
            cursor.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error marking DM as sent: {e}")
    
    def mark_dm_failed(self, entitlement_id: str):
        """Mark that DM failed to send"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE purchase_records 
                SET dm_failed = TRUE 
                WHERE entitlement_id = %s
            ''', (entitlement_id,))
            
            conn.commit()
            cursor.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error marking DM as failed: {e}")
    
    def get_purchase_by_user(self, user_id: int):
        """Get purchase records for a user"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM purchase_records 
                WHERE user_id = %s 
                ORDER BY purchase_date DESC
            ''', (user_id,))
            
            result = cursor.fetchall()
            cursor.close()
            conn.close()
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting purchase records: {e}")
            return []
    
    def get_failed_dms(self):
        """Get purchases where DM failed to send"""
        try:
            conn = psycopg2.connect(self.database_url)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT entitlement_id, user_id, license_code 
                FROM purchase_records 
                WHERE dm_failed = TRUE AND dm_sent = FALSE
            ''', )
            
            columns = [desc[0] for desc in cursor.description]
            results = []
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))
            
            cursor.close()
            conn.close()
            
            return results
            
        except Exception as e:
            logger.error(f"Error getting failed DMs: {e}")
            return []


class PurchaseNotificationView(discord.ui.View):
    """View for purchase notification with revocation button for bot managers"""
    
    def __init__(self, license_code: str, entitlement_id: str, user_id: int):
        super().__init__(timeout=None)  # Persistent view
        self.license_code = license_code
        self.entitlement_id = entitlement_id
        self.user_id = user_id
    
    @discord.ui.button(
        label="🛑 Revoke License",
        style=discord.ButtonStyle.danger,
        custom_id="purchase_revoke_license"
    )
    async def revoke_license(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Revoke license - only for bot managers"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Check bot manager status using database directly
            import os
            import psycopg2
            
            database_url = os.getenv('DATABASE_URL')
            is_manager = False
            
            try:
                with psycopg2.connect(database_url) as conn:
                    with conn.cursor() as cursor:
                        # Check if user is bot manager or bot owner
                        cursor.execute(
                            'SELECT COUNT(*) FROM bot_managers WHERE user_id = %s',
                            (interaction.user.id,)
                        )
                        manager_count = cursor.fetchone()[0]
                        
                        # Also check if they're the hardcoded bot owner
                        BOT_OWNER_ID = 272659147974148096
                        is_manager = manager_count > 0 or interaction.user.id == BOT_OWNER_ID
                        
            except Exception as db_error:
                logger.error(f"Error checking bot manager status: {db_error}")
                await interaction.followup.send(
                    "❌ Error checking permissions.",
                    ephemeral=True
                )
                return
            
            if not is_manager:
                await interaction.followup.send(
                    "❌ Only bot managers can revoke licenses.",
                    ephemeral=True
                )
                return
            
            # Skip if license is placeholder
            if self.license_code in ["PERSISTENT", ""]:
                await interaction.followup.send(
                    "❌ Cannot revoke placeholder license.",
                    ephemeral=True
                )
                return
            
            # Import licensing system and revoke
            from utils.licensing import LicensingSystem
            licensing_system = LicensingSystem()
            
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
                    
                    # Update the message
                    await interaction.edit_original_response(embed=embed, view=self)
                    
                    await interaction.followup.send(
                        f"✅ License `{self.license_code}` has been revoked successfully.",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send(
                        f"✅ License `{self.license_code}` revoked, but couldn't update display.",
                        ephemeral=True
                    )
            else:
                await interaction.followup.send(
                    f"❌ Failed to revoke license `{self.license_code}`. It may not exist or already be inactive.",
                    ephemeral=True
                )
                
        except Exception as e:
            logger.error(f"Error in revoke license button: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        "❌ An error occurred while processing the revocation.",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send(
                        "❌ An error occurred while processing the revocation.",
                        ephemeral=True
                    )
            except:
                pass


# Create global monetization system instance
monetization_system = MonetizationSystem()