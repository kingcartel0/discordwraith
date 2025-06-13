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
        self.license_sku_id = "1382874687205281895"  # CARTEL Bot License SKU ID
        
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

# Global monetization system instance
monetization_system = MonetizationSystem()