
import discord
from discord.ext import commands
import logging
from utils.licensing import licensing_system
from utils.database import UserDatabase
import psycopg2
import psycopg2.extras
import secrets
import string
import os

logger = logging.getLogger(__name__)

# Initialize database connection for bot manager checks
BOT_OWNER_ID = 1361945247331913850  # Your Discord user ID
db = UserDatabase()

def is_bot_manager(user_id: int) -> bool:
    """Check if user is a bot manager or bot owner"""
    if user_id == BOT_OWNER_ID:
        return True
    return db.is_bot_manager(user_id)

class MonetizationSystem:
    """Discord native monetization system for bot licensing"""
    
    def __init__(self):
        # Load SKU ID from database, fallback to hardcoded value
        try:
            self.license_sku_id = db.get_sku_id()
            logger.info(f"Loaded SKU ID from database: {self.license_sku_id}")
        except Exception as e:
            logger.warning(f"Failed to load SKU ID from database, using fallback: {e}")
            self.license_sku_id = "1383903402265808936"  # Fallback CARTEL Bot License SKU ID
        
    def generate_license_code(self) -> str:
        """Generate a new CARTEL license code"""
        digits = ''.join(secrets.choice(string.digits) for _ in range(15))
        return f"CARTEL-{digits}"
    
    def generate_unique_license_code(self) -> str:
        """Generate a unique CARTEL license code that doesn't exist in database"""
        max_attempts = 100  # Prevent infinite loops
        attempts = 0
        
        while attempts < max_attempts:
            license_code = self.generate_license_code()
            
            # Check if this license code already exists
            existing = self.search_by_license_code(license_code)
            if not existing:
                return license_code
                
            attempts += 1
            logger.warning(f"License code collision detected, regenerating (attempt {attempts})")
        
        # If we somehow hit max attempts, add timestamp to ensure uniqueness
        import time
        timestamp = str(int(time.time()))[-6:]  # Last 6 digits of timestamp
        remaining_digits = ''.join(secrets.choice(string.digits) for _ in range(9))
        return f"CARTEL-{timestamp}{remaining_digits}"

    def search_by_license_code(self, license_code):
        """Search for a purchase record by license code."""
        try:
            database_url = os.environ.get('DATABASE_URL')
            with psycopg2.connect(database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT * FROM purchases WHERE license_code = %s", (license_code,))
                    result = cursor.fetchone()
                    if result:
                        # Convert result tuple to a dictionary for easier handling
                        columns = ['id', 'entitlement_id', 'user_id', 'license_code', 'sku_id', 'purchased_at', 'dm_sent']
                        purchase_record = dict(zip(columns, result))
                        return purchase_record
                    else:
                        logger.warning(f"No purchase found for license code: {license_code}")
                        return None
        except Exception as e:
            logger.error(f"Error searching license code {license_code}: {e}")
            return None

    def get_purchase_by_user(self, user_id: int):
        """Get purchase records for a user."""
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
                            'dm_sent': row[3] # Using purchased_at
                        }
                        for row in results
                    ]

        except Exception as e:
            logger.error(f"Error fetching purchases for user {user_id}: {e}")
            return []

    def search_by_transaction_id(self, transaction_id):
        """Search for a purchase record by transaction ID."""
        try:
            database_url = os.environ.get('DATABASE_URL')
            with psycopg2.connect(database_url) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT * FROM purchases WHERE entitlement_id = %s", (transaction_id,))
                    result = cursor.fetchone()
                    if result:
                        # Convert result tuple to a dictionary for easier handling
                        columns = ['id', 'entitlement_id', 'user_id', 'license_code', 'sku_id', 'purchased_at', 'dm_sent']
                        purchase_record = dict(zip(columns, result))
                        return purchase_record
                    else:
                        logger.warning(f"No purchase found for transaction ID: {transaction_id}")
                        return None
        except Exception as e:
            logger.error(f"Error searching transaction ID {transaction_id}: {e}")
            return None
    
    async def handle_entitlement_create(self, entitlement: discord.Entitlement, bot_instance=None):
        """Handle when user purchases a license through Discord monetization"""
        try:
            logger.info(f"🔥 ENTITLEMENT DEBUG: Processing entitlement creation: {entitlement.id}")
            logger.info(f"🔥 ENTITLEMENT DEBUG: Purchaser user_id: {entitlement.user_id} (type: {type(entitlement.user_id)})")
            logger.info(f"🔥 ENTITLEMENT DEBUG: SKU ID: {entitlement.sku_id}")
            logger.info(f"🔥 ENTITLEMENT DEBUG: Guild ID: {getattr(entitlement, 'guild_id', 'None')}")
            
            # Check if this is our license SKU
            if str(entitlement.sku_id) != self.license_sku_id:
                logger.warning(f"Unknown SKU ID: {entitlement.sku_id} (expected: {self.license_sku_id})")
                return
            
            # Check if this entitlement already exists (async to prevent blocking)
            import asyncio
            existing_purchase = await asyncio.get_event_loop().run_in_executor(
                None, self.search_by_transaction_id, str(entitlement.id)
            )
            if existing_purchase:
                logger.info(f"Entitlement {entitlement.id} already processed, skipping duplicate")
                # Still send DM if it failed previously
                if not existing_purchase.get('dm_sent', False):
                    await self.send_license_dm(
                        entitlement.user_id or 0, 
                        existing_purchase['license_code'], 
                        str(entitlement.id), 
                        bot_instance
                    )
                return
            
            # Generate unique license code (async to prevent blocking)
            license_code = await asyncio.get_event_loop().run_in_executor(
                None, self.generate_unique_license_code
            )
            
            # Store the purchase record in database (async to prevent blocking)
            stored_new_record = await asyncio.get_event_loop().run_in_executor(
                None, self.store_purchase_record,
                str(entitlement.id),
                entitlement.user_id or 0,
                license_code,
                str(entitlement.sku_id)
            )
            
            # Handle storage result
            if stored_new_record is False:
                logger.error(f"Failed to store purchase record for entitlement {entitlement.id}")
                return
            elif stored_new_record is None:
                logger.info(f"Entitlement {entitlement.id} already processed, not creating duplicate license")
                return
            
            # Create the license in the licensing system (async to prevent blocking)
            await asyncio.get_event_loop().run_in_executor(
                None, licensing_system.create_unactivated_license, license_code, entitlement.user_id or 0
            )
            
            # Automatically authorize user for casino access when they purchase a license
            try:
                from utils.casino_system import casino_system
                casino_system.authorize_user(
                    entitlement.user_id or 0, 
                    entitlement.user_id or 0,  # Self-authorization through purchase
                    f"Automatic authorization through license purchase - License: {license_code}"
                )
                logger.info(f"Automatically authorized user {entitlement.user_id} for casino access via license purchase")
            except Exception as auth_error:
                logger.error(f"Failed to auto-authorize casino access for user {entitlement.user_id}: {auth_error}")
                # Continue with license creation even if authorization fails
            
            # DM the user with their license code
            logger.info(f"Attempting to send license DM to user {entitlement.user_id}")
            await self.send_license_dm(entitlement.user_id or 0, license_code, str(entitlement.id), bot_instance)
            
            # Send purchase notification to lifecycle channel
            logger.info(f"Attempting to send purchase notification for entitlement {entitlement.id}")
            try:
                await self.send_purchase_notification(entitlement, license_code, bot_instance)
                logger.info(f"Purchase notification sent successfully for entitlement {entitlement.id}")
            except Exception as notification_error:
                logger.error(f"Failed to send purchase notification: {notification_error}")
                import traceback
                logger.error(traceback.format_exc())
            
            logger.info(f"Successfully processed purchase for user {entitlement.user_id}: {license_code}")
            
        except Exception as e:
            logger.error(f"Error processing entitlement creation: {e}")
    
    def store_purchase_record(self, entitlement_id: str, user_id: int, license_code: str, sku_id: str) -> bool:
        """Store purchase record in database with duplicate handling"""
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
                            license_code TEXT UNIQUE NOT NULL,
                            sku_id TEXT NOT NULL,
                            purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            dm_sent BOOLEAN DEFAULT FALSE
                        )
                    ''')
                    
                    # Insert purchase record with conflict handling
                    cursor.execute('''
                        INSERT INTO purchases (entitlement_id, user_id, license_code, sku_id)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (entitlement_id) DO NOTHING
                        RETURNING id
                    ''', (entitlement_id, user_id, license_code, sku_id))
                    
                    result = cursor.fetchone()
                    conn.commit()
                    
                    if result:
                        logger.info(f"Successfully stored new purchase record for entitlement {entitlement_id}")
                        return True
                    else:
                        logger.info(f"Entitlement {entitlement_id} already exists in database, skipping")
                        return None  # Not an error, just already exists
            
        except psycopg2.IntegrityError as e:
            if "license_code" in str(e):
                logger.error(f"License code collision detected: {e}")
            else:
                logger.error(f"Database integrity error: {e}")
            return False
        except Exception as e:
            logger.error(f"Database error storing purchase: {e}")
            return False
    
    async def send_license_dm(self, user_id: int, license_code: str, entitlement_id: str, bot_instance=None):
        """Send license code to user via DM with enhanced delivery and fallback options"""
        try:
            import discord
            import asyncio
            
            # Enhanced logging for debugging
            logger.info(f"🔍 DM DEBUG: Function called with user_id={user_id}, entitlement_id={entitlement_id}")
            logger.info(f"🔍 DM DEBUG: user_id type: {type(user_id)}, value: {user_id}")
            
            # Use passed bot instance or try to get it from globals
            if bot_instance is None:
                # Try to get bot instance from global context
                try:
                    import __main__
                    if hasattr(__main__, 'bot'):
                        bot_instance = __main__.bot
                        logger.info("🔍 DM DEBUG: Retrieved bot instance from __main__.bot")
                    else:
                        logger.error("No bot instance available in global context")
                        self.mark_dm_failed(entitlement_id)
                        return
                except Exception as e:
                    logger.error(f"Failed to get bot instance from globals: {e}")
                    self.mark_dm_failed(entitlement_id)
                    return
            
            # Check if bot is ready with retry mechanism
            if not bot_instance.is_ready():
                logger.warning("Bot is not ready, waiting up to 10 seconds...")
                for attempt in range(10):
                    await asyncio.sleep(1)
                    if bot_instance.is_ready():
                        logger.info(f"Bot became ready after {attempt + 1} seconds")
                        break
                else:
                    logger.error("Bot still not ready after 10 seconds, marking DM as failed for retry")
                    self.mark_dm_failed(entitlement_id)
                    return
            
            # Enhanced user fetching with multiple attempts
            user = None
            max_attempts = 3
            
            for attempt in range(max_attempts):
                try:
                    logger.info(f"🔍 DM DEBUG: Attempt {attempt + 1}/{max_attempts} to get user {user_id}")
                    
                    # Try get_user first (faster, cached)
                    user = bot_instance.get_user(user_id)
                    if user:
                        logger.info(f"🔍 DM DEBUG: get_user({user_id}) successful: {user.display_name} ({user.id})")
                        break
                    
                    # If not found, try fetch_user (API call)
                    logger.info(f"🔍 DM DEBUG: get_user({user_id}) returned None, trying fetch_user")
                    user = await bot_instance.fetch_user(user_id)
                    if user:
                        logger.info(f"🔍 DM DEBUG: fetch_user({user_id}) successful: {user.display_name} ({user.id})")
                        break
                        
                except discord.NotFound:
                    logger.error(f"User {user_id} not found on Discord")
                    self.mark_dm_failed(entitlement_id)
                    return
                except discord.HTTPException as e:
                    logger.warning(f"HTTP error fetching user {user_id} (attempt {attempt + 1}): {e}")
                    if attempt < max_attempts - 1:
                        await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    continue
                except Exception as fetch_error:
                    logger.warning(f"Error fetching user {user_id} (attempt {attempt + 1}): {fetch_error}")
                    if attempt < max_attempts - 1:
                        await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    continue
            
            if not user:
                logger.error(f"Failed to fetch user {user_id} after {max_attempts} attempts")
                self.mark_dm_failed(entitlement_id)
                return
            
            # Create embed with license information
            embed = discord.Embed(
                title="🎉 License Purchase Complete",
                description="Thank you for purchasing a CARTEL Bot license!",
                color=discord.Color.green()
            )
            embed.set_thumbnail(url="https://i.ibb.co/6R0z1zr3/1-D63-D985-C434-4772-A544-ADDCE3259920-jpg-Picsart-Background-Remover.png")
            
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
                name="🎰 Casino Access Granted",
                value=(
                    "✅ You've been automatically authorized for real money gambling!\n"
                    "Use `/casino` to access Bitcoin and Ethereum gambling features"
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
            
            # Enhanced DM sending with multiple attempts and better error handling
            max_dm_attempts = 3
            dm_sent = False
            
            for dm_attempt in range(max_dm_attempts):
                try:
                    logger.info(f"DM attempt {dm_attempt + 1}/{max_dm_attempts} to {user.display_name} ({user.id})")
                    
                    # Check if user allows DMs from server members
                    await user.send(embed=embed)
                    dm_sent = True
                    logger.info(f"✅ Successfully sent license DM to {user.display_name} ({user_id})")
                    logger.info(f"📱 IMPORTANT: User should check their DM inbox AND message requests folder!")
                    break
                    
                except discord.Forbidden as forbidden_error:
                    logger.warning(f"DM forbidden for user {user_id} (attempt {dm_attempt + 1}): {forbidden_error}")
                    if dm_attempt == max_dm_attempts - 1:
                        # Last attempt failed
                        logger.error(f"All DM attempts failed for user {user_id} - DMs disabled or bot blocked")
                        break
                    else:
                        # Wait before retry
                        await asyncio.sleep(2 ** dm_attempt)
                        
                except discord.HTTPException as http_error:
                    logger.warning(f"HTTP error sending DM to user {user_id} (attempt {dm_attempt + 1}): {http_error}")
                    if dm_attempt == max_dm_attempts - 1:
                        logger.error(f"All DM attempts failed for user {user_id} - HTTP errors")
                        break
                    else:
                        await asyncio.sleep(2 ** dm_attempt)
                        
                except Exception as dm_error:
                    logger.error(f"Unexpected error sending DM to user {user_id} (attempt {dm_attempt + 1}): {dm_error}")
                    if dm_attempt == max_dm_attempts - 1:
                        break
                    else:
                        await asyncio.sleep(2 ** dm_attempt)
            
            # Update database based on success/failure
            if dm_sent:
                self.mark_dm_sent(entitlement_id)
                logger.info(f"✅ DM delivery confirmed for user {user_id}")
            else:
                self.mark_dm_failed(entitlement_id)
                logger.error(f"❌ DM delivery failed for user {user_id} after {max_dm_attempts} attempts")
                
                # Try sending notification to lifecycle channels as fallback
                try:
                    await self.send_dm_failure_notification(user_id, license_code, entitlement_id, bot_instance)
                except Exception as notif_error:
                    logger.error(f"Failed to send DM failure notification: {notif_error}")
            
        except Exception as e:
            logger.error(f"Critical error in DM sending process for user {user_id}: {e}")
            import traceback
            logger.error(traceback.format_exc())
            self.mark_dm_failed(entitlement_id)
    
    async def send_dm_failure_notification(self, user_id: int, license_code: str, entitlement_id: str, bot_instance):
        """Send notification to lifecycle channels when DM delivery fails"""
        try:
            from utils.guild_config import GuildConfigDatabase
            import asyncio
            
            if not bot_instance or not bot_instance.is_ready():
                logger.warning("Bot not ready for DM failure notification")
                return
            
            # Get user details
            user = bot_instance.get_user(user_id)
            if not user:
                try:
                    user = await bot_instance.fetch_user(user_id)
                except Exception:
                    logger.error(f"Could not fetch user {user_id} for DM failure notification")
                    return
            
            # Find lifecycle channels
            guild_config_db = GuildConfigDatabase()
            for guild in bot_instance.guilds:
                try:
                    channel_id = await asyncio.get_event_loop().run_in_executor(
                        None, guild_config_db.get_lifecycle_channel_id, guild.id
                    )
                    if channel_id:
                        channel = bot_instance.get_channel(channel_id)
                        if channel and hasattr(channel, 'send'):
                            # Create DM failure notification embed
                            embed = discord.Embed(
                                title="⚠️ License DM Delivery Failed",
                                description=f"Failed to deliver license code to {user.display_name}",
                                color=discord.Color.orange(),
                                timestamp=discord.utils.utcnow()
                            )
                            
                            embed.add_field(
                                name="👤 User",
                                value=f"{user.display_name} (`{user.id}`)",
                                inline=True
                            )
                            
                            embed.add_field(
                                name="📝 License Code",
                                value=f"```{license_code}```",
                                inline=False
                            )
                            
                            embed.add_field(
                                name="🆔 Transaction ID",
                                value=f"`{entitlement_id}`",
                                inline=True
                            )
                            
                            embed.add_field(
                                name="📱 Manual Action Required",
                                value="User needs to be contacted manually with their license code",
                                inline=False
                            )
                            
                            await channel.send(embed=embed)
                            logger.info(f"Sent DM failure notification for user {user_id} to {guild.name}")
                            break
                            
                except Exception as e:
                    logger.error(f"Error sending DM failure notification to guild {guild.id}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Critical error in DM failure notification: {e}")
    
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
            
            # Find lifecycle channel across all guilds (async to prevent blocking)
            import asyncio
            lifecycle_channel = None
            
            async def find_lifecycle_channel():
                guild_config_db = GuildConfigDatabase()
                logger.info(f"Searching for lifecycle channels across {len(bot_instance.guilds)} guilds")
                for guild in bot_instance.guilds:
                    try:
                        # Run database operation in thread pool to prevent blocking
                        channel_id = await asyncio.get_event_loop().run_in_executor(
                            None, guild_config_db.get_lifecycle_channel_id, guild.id
                        )
                        logger.info(f"Guild {guild.name} ({guild.id}) lifecycle channel ID: {channel_id}")
                        if channel_id:
                            channel = bot_instance.get_channel(channel_id)
                            if channel and hasattr(channel, 'send'):
                                logger.info(f"Found valid lifecycle channel: {channel.name} in {guild.name}")
                                return channel
                            else:
                                logger.warning(f"Channel {channel_id} not found or invalid in guild {guild.name}")
                    except Exception as e:
                        logger.error(f"Error checking lifecycle channel for guild {guild.id}: {e}")
                        continue
                logger.warning("No lifecycle channels found across all guilds")
                return None
            
            lifecycle_channel = await find_lifecycle_channel()
            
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
            elif lifecycle_channel.guild and lifecycle_channel.guild.icon:
                embed.set_thumbnail(url=lifecycle_channel.guild.icon.url)
            
            # Set user banner as image, fallback to guild banner
            try:
                # Fetch full user object to get banner
                full_user = await bot_instance.fetch_user(entitlement.user_id)
                if full_user.banner:
                    embed.set_image(url=full_user.banner.url)
                elif lifecycle_channel.guild and lifecycle_channel.guild.banner:
                    embed.set_image(url=lifecycle_channel.guild.banner.url)
            except Exception:
                # Fallback to guild icon if banner fetch fails
                if lifecycle_channel.guild and lifecycle_channel.guild.icon:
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
            
            embed.add_field(
                name="📨 License Delivery",
                value=(
                    f"License code sent via DM to {user.mention}\n"
                    "⚠️ **Check DMs AND Message Requests folder**\n"
                    "DMs from bots may appear in Message Requests"
                ),
                inline=False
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
    """View for purchase notification with revocation and restart buttons for bot managers"""
    
    def __init__(self, license_code: str, entitlement_id: str, user_id: int):
        super().__init__(timeout=None)  # Persistent view
        self.license_code = license_code
        self.entitlement_id = entitlement_id
        self.user_id = user_id
    
    @discord.ui.button(
        label="🛑 Revoke License",
        style=discord.ButtonStyle.danger,
        custom_id="purchase_revoke_license",
        row=0
    )
    async def revoke_license(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Revoke license - only for bot managers"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Check bot manager status using the function from the module
            if not is_bot_manager(interaction.user.id):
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
                    
                    # Disable the revoke button and update its appearance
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
            except Exception as followup_error:
                logger.error(f"Failed to send error response: {followup_error}")
    
    @discord.ui.button(
        label="🔄 Restart Bot",
        style=discord.ButtonStyle.secondary,
        custom_id="purchase_restart_bot",
        row=0
    )
    async def restart_bot(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Restart bot - only for bot managers"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Check bot manager status using the function from the module
            if not is_bot_manager(interaction.user.id):
                await interaction.followup.send(
                    "❌ Only bot managers can restart the bot.",
                    ephemeral=True
                )
                return
            
            # Send confirmation
            await interaction.followup.send(
                f"🔄 Bot restart initiated by {interaction.user.mention}...\n\nThe bot will be back online shortly.",
                ephemeral=True
            )
            
            # Import necessary modules
            import sys
            import asyncio
            
            # Log the restart
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Bot restart initiated by {interaction.user} ({interaction.user.id}) via purchase notification button")
            
            # Simple and reliable restart method
            try:
                # Send lifecycle notification if possible
                try:
                    import os
                    # Import and call lifecycle notification function
                    if 'bot' in sys.modules:
                        bot_module = sys.modules['bot']
                        if hasattr(bot_module, 'send_lifecycle_notification'):
                            await bot_module.send_lifecycle_notification("restart", interaction.user.display_name)
                except Exception as notification_error:
                    logger.warning(f"Could not send lifecycle notification: {notification_error}")
                
                # Wait a moment for any final operations
                await asyncio.sleep(1)
                
                # Use os._exit for immediate process termination - Replit will auto-restart
                logger.info("Initiating process exit for restart...")
                os._exit(0)
                
            except Exception as exit_error:
                logger.error(f"Error during exit: {exit_error}")
                # Fallback to sys.exit
                sys.exit(0)
                
        except Exception as e:
            logger.error(f"Error in restart bot button: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(
                        "❌ An error occurred while processing the restart.",
                        ephemeral=True
                    )
                else:
                    await interaction.followup.send(
                        "❌ An error occurred while processing the restart.",
                        ephemeral=True
                    )
            except Exception as followup_error:
                logger.error(f"Failed to send error response: {followup_error}")


# Global monetization system instance
monetization_system = MonetizationSystem()
