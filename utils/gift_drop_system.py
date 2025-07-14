"""
Automated Gift Drop System with Bot Manager Controls
Features: Scheduled drops, fake currency claiming, database persistence
"""

import asyncio
import sqlite3
import random
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import discord
from utils.currency_config import CurrencyConfig

logger = logging.getLogger(__name__)

class GiftDropSystem:
    """Automated gift drop system with fake currency rewards"""
    
    def __init__(self):
        self.db_path = "gift_drops.db"
        self.init_database()
        self.active_drops = {}  # Track active drops by message ID
        
        # Bot and guild config for lifecycle notifications (will be set in bot.py)
        self.bot = None
        self.guild_config_db = None
        self.fake_currency_system = None
        
        # Drop task tracking
        self.drop_tasks = {}  # guild_id -> asyncio.Task
        
        # Currency configuration for unified currency system
        self.currency_config = CurrencyConfig()
    
    def get_db_connection(self):
        """Get database connection with proper configuration"""
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA synchronous=NORMAL')
        conn.execute('PRAGMA busy_timeout=30000')
        return conn
    
    def init_database(self):
        """Initialize gift drop database"""
        conn = self.get_db_connection()
        cursor = conn.cursor()
        
        # Drop configurations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS drop_configs (
                guild_id INTEGER PRIMARY KEY,
                channel_id INTEGER NOT NULL,
                interval_minutes INTEGER DEFAULT 30,
                min_amount REAL DEFAULT 0.01,
                max_amount REAL DEFAULT 0.05,
                enabled BOOLEAN DEFAULT 1,
                last_drop_time REAL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Add missing columns if they don't exist (migration)
        try:
            cursor.execute('ALTER TABLE drop_configs ADD COLUMN last_drop_time REAL DEFAULT 0')
            logger.info("Added last_drop_time column to drop_configs table")
        except sqlite3.OperationalError as e:
            if "duplicate column name" in str(e):
                pass  # Column already exists
            else:
                logger.warning(f"Error adding last_drop_time column: {e}")
        
        # Active drops table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS active_drops (
                message_id INTEGER PRIMARY KEY,
                guild_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                claimed_by INTEGER DEFAULT NULL,
                claimed_at TIMESTAMP DEFAULT NULL,
                expires_at TIMESTAMP NOT NULL
            )
        ''')
        
        # Drop history table for analytics
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS drop_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                claimed_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                claimed_at TIMESTAMP,
                expired BOOLEAN DEFAULT 0
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Gift drop database initialized successfully")
    
    def set_drop_channel(self, guild_id: int, channel_id: int, interval_minutes: int = 30) -> bool:
        """Set or update drop channel configuration for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO drop_configs 
                (guild_id, channel_id, interval_minutes, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ''', (guild_id, channel_id, interval_minutes))
            
            conn.commit()
            conn.close()
            
            # Restart drop task for this guild
            self.restart_drop_task(guild_id)
            
            return True
        except Exception as e:
            logger.error(f"Error setting drop channel: {e}")
            return False
    
    def get_drop_config(self, guild_id: int) -> Optional[Dict]:
        """Get drop configuration for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT guild_id, channel_id, interval_minutes, min_amount, max_amount, enabled
                FROM drop_configs WHERE guild_id = ?
            ''', (guild_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return {
                    'guild_id': row[0],
                    'channel_id': row[1],
                    'interval_minutes': row[2],
                    'min_amount': row[3],
                    'max_amount': row[4],
                    'enabled': bool(row[5])
                }
            return None
        except Exception as e:
            logger.error(f"Error getting drop config: {e}")
            return None
    
    def toggle_drops(self, guild_id: int, enabled: bool) -> bool:
        """Enable or disable drops for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # First check if config exists
            cursor.execute('SELECT guild_id FROM drop_configs WHERE guild_id = ?', (guild_id,))
            config_exists = cursor.fetchone()
            
            if not config_exists:
                logger.warning(f"No drop configuration found for guild {guild_id}")
                conn.close()
                return False
            
            # Update the enabled status
            cursor.execute('''
                UPDATE drop_configs SET enabled = ?, updated_at = CURRENT_TIMESTAMP
                WHERE guild_id = ?
            ''', (int(enabled), guild_id))
            
            rows_affected = cursor.rowcount
            conn.commit()
            conn.close()
            
            if rows_affected > 0:
                logger.info(f"Updated drop status for guild {guild_id}: enabled={enabled}")
                
                # Restart or stop drop task based on new status
                if enabled:
                    self.restart_drop_task(guild_id)
                    logger.info(f"Enabled automated drops for guild {guild_id}")
                else:
                    self.stop_drop_task(guild_id)
                    logger.info(f"Disabled automated drops for guild {guild_id}")
                
                return True
            else:
                logger.warning(f"No rows updated when toggling drops for guild {guild_id}")
                return False
                
        except Exception as e:
            logger.error(f"Error toggling drops: {e}")
            return False
    
    def update_last_drop_time(self, guild_id: int, timestamp: float):
        """Update the last drop time for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE drop_configs SET last_drop_time = ?, updated_at = CURRENT_TIMESTAMP
                WHERE guild_id = ?
            ''', (timestamp, guild_id))
            
            conn.commit()
            conn.close()
            logger.info(f"Updated last drop time for guild {guild_id}")
            
        except Exception as e:
            logger.error(f"Error updating last drop time: {e}")
    
    async def create_manual_drop(self, guild_id: int, channel_id: int, amount: float, user_id: int) -> bool:
        """Create a manual gift drop (admin/bot manager only)"""
        if not self.bot or not self.fake_currency_system:
            return False
            
        try:
            guild = self.bot.get_guild(guild_id)
            if not guild:
                return False
            
            channel = guild.get_channel(channel_id)
            if not channel:
                return False
            
            # Create manual drop embed
            currency_name = self.currency_config.get_primary_currency_name()
            embed = discord.Embed(
                title=f"🎁 Manual {currency_name} Drop!",
                description=f"**{amount:.4f} {currency_name}** have been manually dropped!\n\nClick the button below to claim them!",
                color=0xffd700,  # Gold color for manual drops
                timestamp=discord.utils.utcnow()
            )
            
            embed.add_field(
                name="⏰ Expires",
                value="<t:" + str(int((datetime.now() + timedelta(minutes=10)).timestamp())) + ":R>",
                inline=True
            )
            
            embed.add_field(
                name="🎯 Rules",
                value="• First person to claim gets the reward\n• One claim per drop\n• Expires in 10 minutes",
                inline=False
            )
            
            embed.set_footer(text="Manual Gift Drop • Practice Currency")
            
            # Create persistent claim button
            view = GiftDropClaimView(self, amount, guild_id)
            
            # Send drop message
            message = await channel.send(embed=embed, view=view)
            
            # Update view with message ID for persistence
            view.message_id = message.id
            
            # Store drop in database
            expires_at = datetime.now() + timedelta(minutes=10)
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO active_drops (message_id, guild_id, channel_id, amount, expires_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (message.id, guild_id, channel.id, amount, expires_at))
            
            conn.commit()
            conn.close()
            
            # Track active drop
            self.active_drops[message.id] = {
                'amount': amount,
                'guild_id': guild_id,
                'expires_at': expires_at
            }
            
            # Send debug log to lifecycle
            currency_name = self.currency_config.get_primary_currency_name()
            await self.send_debug_log(guild_id, f"Manual gift drop created: {amount:.4f} {currency_name} in {channel.mention}")
            
            logger.info(f"Created manual gift drop of {amount:.4f} {currency_name} in {guild.name}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating manual gift drop: {e}")
            return False
    
    async def gift_to_user(self, guild_id: int, giver_id: int, receiver_id: int, amount: float, is_admin: bool = False) -> Dict:
        """Gift currency to another user (admin override available)"""
        if not self.fake_currency_system:
            return {'success': False, 'error': 'System not initialized'}
        
        try:
            # Check if giver has enough balance (unless admin override)
            if not is_admin:
                giver_balance = self.fake_currency_system.get_balance(giver_id, guild_id)
                if giver_balance < amount:
                    return {'success': False, 'error': f'Insufficient balance. You have {giver_balance:.6f} but need {amount:.6f}'}
            
            # For admin override, we skip balance check and add directly
            if is_admin:
                # Add to receiver without deducting from giver
                success = self.fake_currency_system.add_balance(receiver_id, guild_id, 'primary_currency', amount, f'Admin gift from <@{giver_id}>')
                if success:
                    return {'success': True, 'message': f'Successfully gifted {amount:.6f} {self.currency_config.get_primary_currency_name()} to <@{receiver_id}>'}
                else:
                    return {'success': False, 'error': 'Failed to process admin gift'}
            else:
                # Normal gift - deduct from giver and add to receiver
                deduct_success = self.fake_currency_system.subtract_balance(giver_id, guild_id, 'primary_currency', amount, f'Gift to <@{receiver_id}>')
                if deduct_success:
                    add_success = self.fake_currency_system.add_balance(receiver_id, guild_id, 'primary_currency', amount, f'Gift from <@{giver_id}>')
                    if add_success:
                        return {'success': True, 'message': f'Successfully gifted {amount:.6f} {self.currency_config.get_primary_currency_name()} to <@{receiver_id}>'}
                    else:
                        # Refund the giver if adding to receiver failed
                        self.fake_currency_system.add_balance(giver_id, guild_id, 'primary_currency', amount, 'Gift refund - transaction failed')
                        return {'success': False, 'error': 'Failed to complete gift transaction'}
                else:
                    return {'success': False, 'error': 'Failed to deduct from your balance'}
                    
        except Exception as e:
            logger.error(f"Error gifting currency: {e}")
            return {'success': False, 'error': 'An error occurred while processing the gift'}

    async def create_drop(self, guild_id: int) -> bool:
        """Create a new gift drop in the configured channel"""
        if not self.bot or not self.fake_currency_system:
            return False
        
        config = self.get_drop_config(guild_id)
        if not config or not config['enabled']:
            return False
        
        try:
            guild = self.bot.get_guild(guild_id)
            if not guild:
                return False
            
            channel = guild.get_channel(config['channel_id'])
            if not channel:
                return False
            
            # Generate random amount below 0.05
            amount = round(random.uniform(config['min_amount'], config['max_amount']), 4)
            
            # Create drop embed
            currency_name = self.currency_config.get_primary_currency_name()
            embed = discord.Embed(
                title=f"💰 {currency_name} Drop!",
                description=f"**{amount:.4f} {currency_name}** have been dropped!\n\nClick the button below to claim them!",
                color=0x00ff00,
                timestamp=discord.utils.utcnow()
            )
            
            embed.add_field(
                name="⏰ Expires",
                value="<t:" + str(int((datetime.now() + timedelta(minutes=10)).timestamp())) + ":R>",
                inline=True
            )
            
            embed.add_field(
                name="🎯 Rules",
                value="• First person to claim gets the reward\n• One claim per drop\n• Expires in 10 minutes",
                inline=False
            )
            
            embed.set_footer(text="Gift Drop System • Practice Currency")
            
            # Create persistent claim button
            view = GiftDropClaimView(self, amount, guild_id)
            
            # Send drop message
            message = await channel.send(embed=embed, view=view)
            
            # Update view with message ID for persistence
            view.message_id = message.id
            
            # Store drop in database
            expires_at = datetime.now() + timedelta(minutes=10)
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO active_drops (message_id, guild_id, channel_id, amount, expires_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (message.id, guild_id, channel.id, amount, expires_at))
            
            conn.commit()
            conn.close()
            
            # Track active drop
            self.active_drops[message.id] = {
                'amount': amount,
                'guild_id': guild_id,
                'expires_at': expires_at
            }
            
            # Send debug log to lifecycle
            currency_name = self.currency_config.get_primary_currency_name()
            await self.send_debug_log(guild_id, f"Gift drop created: {amount:.4f} {currency_name} in {channel.mention}")
            
            logger.info(f"Created gift drop of {amount:.4f} {currency_name} in {guild.name}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating gift drop: {e}")
            return False
    
    async def claim_drop(self, message_id: int, user_id: int) -> Dict:
        """Claim a gift drop"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Check if drop exists and is unclaimed
            cursor.execute('''
                SELECT amount, guild_id, channel_id, claimed_by, expires_at
                FROM active_drops WHERE message_id = ?
            ''', (message_id,))
            
            row = cursor.fetchone()
            if not row:
                return {'success': False, 'reason': 'Drop not found'}
            
            amount, guild_id, channel_id, claimed_by, expires_at = row
            
            # Check if already claimed
            if claimed_by:
                return {'success': False, 'reason': 'Already claimed'}
            
            # Check if expired
            if datetime.now() > datetime.fromisoformat(expires_at):
                return {'success': False, 'reason': 'Expired'}
            
            # Claim the drop
            cursor.execute('''
                UPDATE active_drops SET claimed_by = ?, claimed_at = CURRENT_TIMESTAMP
                WHERE message_id = ?
            ''', (user_id, message_id))
            
            # Add to drop history
            cursor.execute('''
                INSERT INTO drop_history (guild_id, channel_id, amount, claimed_by, claimed_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (guild_id, channel_id, amount, user_id))
            
            conn.commit()
            conn.close()
            
            # Add fake currency to user (primary currency)
            if self.fake_currency_system:
                self.fake_currency_system.add_balance(user_id, guild_id, 'primary_currency', amount, 'Gift Drop Claim')
            
            # Remove from active tracking
            if message_id in self.active_drops:
                del self.active_drops[message_id]
            
            # Send debug log to lifecycle
            currency_name = self.currency_config.get_primary_currency_name()
            await self.send_debug_log(guild_id, f"Gift drop claimed: {amount:.4f} {currency_name} by <@{user_id}>")
            
            return {
                'success': True,
                'amount': amount,
                'currency': currency_name
            }
            
        except Exception as e:
            logger.error(f"Error claiming gift drop: {e}")
            return {'success': False, 'reason': 'Database error'}
    
    async def send_debug_log(self, guild_id: int, message: str):
        """Send debug log to lifecycle channels"""
        if not self.bot or not self.guild_config_db:
            return
        
        try:
            import discord
            
            # Get lifecycle channels
            lifecycle_channels = self.guild_config_db.get_all_lifecycle_channels()
            
            for channel_info in lifecycle_channels:
                if channel_info['guild_id'] == guild_id:
                    try:
                        guild = self.bot.get_guild(guild_id)
                        if guild:
                            channel = guild.get_channel(channel_info['lifecycle_channel_id'])
                            if channel and hasattr(channel, 'send'):
                                embed = discord.Embed(
                                    title="🎁 Gift Drop Debug",
                                    description=message,
                                    color=0x00ff00,
                                    timestamp=discord.utils.utcnow()
                                )
                                embed.set_footer(text="Gift Drop System Debug Log")
                                await channel.send(embed=embed)
                                logger.info(f"Sent gift drop debug log to lifecycle channel in {guild.name}")
                    except Exception as e:
                        logger.error(f"Failed to send debug log to guild {guild_id}: {e}")
                        
        except Exception as e:
            logger.error(f"Error sending debug log: {e}")
    
    async def start_drop_task(self, guild_id: int):
        """Start automated drop task for a guild"""
        config = self.get_drop_config(guild_id)
        if not config or not config['enabled']:
            return
        
        async def drop_loop():
            while True:
                try:
                    # Get current config (in case it changed)
                    current_config = self.get_drop_config(guild_id)
                    if not current_config or not current_config['enabled']:
                        break
                    
                    # Check time since last drop
                    last_drop_time = current_config.get('last_drop_time', 0)
                    current_time = time.time()
                    time_since_last = current_time - last_drop_time
                    interval_seconds = current_config['interval_minutes'] * 60
                    
                    if time_since_last >= interval_seconds:
                        # Time to create a drop
                        success = await self.create_drop(guild_id)
                        if success:
                            # Update last drop time
                            self.update_last_drop_time(guild_id, current_time)
                            # Wait the full interval before next drop
                            await asyncio.sleep(interval_seconds)
                        else:
                            # If drop failed, wait 5 minutes before retry
                            await asyncio.sleep(300)
                    else:
                        # Wait remaining time until next drop
                        remaining_time = interval_seconds - time_since_last
                        await asyncio.sleep(min(remaining_time, 60))  # Check every minute max
                        
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    logger.error(f"Error in drop loop for guild {guild_id}: {e}")
                    await asyncio.sleep(60)  # Wait before retrying
        
        if guild_id in self.drop_tasks:
            self.drop_tasks[guild_id].cancel()
        
        self.drop_tasks[guild_id] = asyncio.create_task(drop_loop())
        logger.info(f"Started drop task for guild {guild_id} with {config['interval_minutes']} minute intervals")
    
    def restart_drop_task(self, guild_id: int):
        """Restart drop task for a guild"""
        if guild_id in self.drop_tasks:
            self.drop_tasks[guild_id].cancel()
        
        if self.bot:
            asyncio.create_task(self.start_drop_task(guild_id))
    
    def stop_drop_task(self, guild_id: int):
        """Stop drop task for a guild"""
        if guild_id in self.drop_tasks:
            self.drop_tasks[guild_id].cancel()
            del self.drop_tasks[guild_id]
    
    def get_drop_stats(self, guild_id: int) -> Dict:
        """Get drop statistics for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    COUNT(*) as total_drops,
                    COUNT(claimed_by) as claimed_drops,
                    SUM(amount) as total_amount,
                    SUM(CASE WHEN claimed_by IS NOT NULL THEN amount ELSE 0 END) as claimed_amount
                FROM drop_history WHERE guild_id = ?
            ''', (guild_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                total_drops, claimed_drops, total_amount, claimed_amount = row
                return {
                    'total_drops': total_drops or 0,
                    'claimed_drops': claimed_drops or 0,
                    'unclaimed_drops': (total_drops or 0) - (claimed_drops or 0),
                    'total_amount': total_amount or 0,
                    'claimed_amount': claimed_amount or 0,
                    'claim_rate': (claimed_drops / max(total_drops, 1)) * 100 if total_drops else 0
                }
            
            return {
                'total_drops': 0,
                'claimed_drops': 0,
                'unclaimed_drops': 0,
                'total_amount': 0,
                'claimed_amount': 0,
                'claim_rate': 0
            }
            
        except Exception as e:
            logger.error(f"Error getting drop stats: {e}")
            return {}
    
    async def start_automated_drops(self):
        """Start the automated gift drop background task"""
        logger.info("Starting automated gift drop system")
        
        while True:
            try:
                # Get all configured drop channels
                configs = self.get_all_drop_configs()
                
                for config in configs:
                    guild_id = config['guild_id']
                    channel_id = config['channel_id']
                    interval_minutes = config['interval_minutes']
                    enabled = config['enabled']
                    last_drop = config.get('last_drop_time', 0)
                    
                    # Skip if drops are disabled for this guild
                    if not enabled:
                        logger.debug(f"Skipping disabled drops for guild {guild_id}")
                        continue
                    
                    # Check if it's time for a drop
                    current_time = time.time()
                    time_since_last = current_time - last_drop
                    interval_seconds = interval_minutes * 60
                    
                    if time_since_last >= interval_seconds:
                        # Create automated drop
                        success = await self.create_drop(guild_id)
                        if success:
                            logger.info(f"Created automated gift drop for guild {guild_id}")
                            # Update last drop time
                            self.update_last_drop_time(guild_id)
                        else:
                            logger.warning(f"Failed to create automated drop for guild {guild_id}")
                
                # Sleep for 1 minute before checking again
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error(f"Error in automated drops task: {e}")
                await asyncio.sleep(60)

    def get_all_drop_configs(self):
        """Get all drop configurations from database"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # Get ALL configurations, not just enabled ones
            cursor.execute("""
                SELECT guild_id, channel_id, interval_minutes, enabled, last_drop_time
                FROM drop_configs
            """)
            
            configs = []
            for row in cursor.fetchall():
                configs.append({
                    'guild_id': row[0],
                    'channel_id': row[1],
                    'interval_minutes': row[2],
                    'enabled': bool(row[3]),
                    'last_drop_time': row[4] or 0
                })
            
            conn.close()
            return configs
            
        except Exception as e:
            logger.error(f"Error getting drop configs: {e}")
            return []

    def update_last_drop_time(self, guild_id: int):
        """Update the last drop time for a guild"""
        try:
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            current_time = time.time()
            cursor.execute("""
                UPDATE drop_configs
                SET last_drop_time = ?
                WHERE guild_id = ?
            """, (current_time, guild_id))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error updating last drop time: {e}")


class GiftDropClaimView(discord.ui.View):
    """View for claiming gift drops"""
    
    def __init__(self, gift_drop_system, amount: float, guild_id: int, message_id: int = None):
        super().__init__(timeout=None)  # No timeout for persistent views
        self.gift_drop_system = gift_drop_system
        self.amount = amount
        self.guild_id = guild_id
        self.message_id = message_id
        self.claimed = False
    
    @discord.ui.button(label="Claim Gift", style=discord.ButtonStyle.success, emoji="🎁", custom_id="gift_drop_claim")
    async def claim_gift(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Claim the gift drop"""
        try:
            await interaction.response.defer(ephemeral=True)
            
            # Check if drop is already claimed in database before processing
            conn = self.gift_drop_system.get_db_connection()
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT claimed_by, amount FROM active_drops WHERE message_id = ?
            ''', (interaction.message.id,))
            
            result = cursor.fetchone()
            conn.close()
        except Exception as e:
            logger.error(f"Error in claim_gift interaction: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message("❌ An error occurred while processing your claim.", ephemeral=True)
            return
        
        if result and result[0]:  # If claimed_by is not None
            try:
                claimer_id = result[0]
                amount = result[1]
                
                # Get the claimer's name
                claimer = self.gift_drop_system.bot.get_user(claimer_id)
                claimer_mention = f"<@{claimer_id}>" if claimer else f"User ID: {claimer_id}"
                
                # Update embed to show already claimed status
                embed = discord.Embed(
                    title="✅ Gift Already Claimed",
                    description=f"{self.currency_config.get_currency_emoji()} **{amount:.4f} {self.currency_config.get_primary_currency_name()}** was claimed by {claimer_mention}!",
                    color=0x808080,  # Gray color for already claimed
                    timestamp=discord.utils.utcnow()
                )
                
                embed.add_field(
                    name="🎯 Too Slow!",
                    value=f"{claimer_mention} was faster and claimed this drop first!",
                    inline=False
                )
                
                embed.set_footer(text="Gift Drop System • Already Claimed")
                
                # Disable all buttons
                for item in self.children:
                    if hasattr(item, 'disabled'):
                        item.disabled = True
                
                try:
                    await interaction.message.edit(embed=embed, view=self)
                except discord.NotFound:
                    logger.warning("Gift drop message not found, possibly deleted")
                except discord.HTTPException as e:
                    logger.error(f"Error updating gift drop message: {e}")
                
                await interaction.followup.send(
                    f"❌ This drop was already claimed by {claimer_mention}!",
                    ephemeral=True
                )
                return
            except Exception as e:
                logger.error(f"Error handling already claimed drop: {e}")
                await interaction.followup.send("❌ This drop has already been claimed!", ephemeral=True)
                return
        
        # Attempt to claim
        try:
            claim_result = await self.gift_drop_system.claim_drop(interaction.message.id, interaction.user.id)
            
            if claim_result['success']:
                self.claimed = True
                
                # Update embed to show successful claim
                embed = discord.Embed(
                    title="✅ Gift Claimed Successfully!",
                    description=f"**{claim_result['amount']:.4f} {claim_result['currency']}** claimed by {interaction.user.mention}!",
                    color=0x00ff00,
                    timestamp=discord.utils.utcnow()
                )
                
                embed.add_field(
                    name="🎉 Congratulations!",
                    value=f"{interaction.user.mention} was the first to claim this drop!",
                    inline=False
                )
                
                embed.add_field(
                    name="💰 Balance Updated",
                    value=f"+{claim_result['amount']:.4f} CARTEL Dollars added to your wallet!",
                    inline=False
                )
                
                embed.set_footer(text="Gift Drop System • Successfully Claimed")
                
                # Disable all buttons
                for item in self.children:
                    if hasattr(item, 'disabled'):
                        item.disabled = True
                
                try:
                    await interaction.message.edit(embed=embed, view=self)
                except discord.NotFound:
                    logger.warning("Gift drop message not found during successful claim")
                except discord.HTTPException as e:
                    logger.error(f"Error updating message after successful claim: {e}")
                
                await interaction.followup.send(
                    f"🎉 Congratulations! You claimed **{claim_result['amount']:.4f} {claim_result['currency']}**!",
                    ephemeral=True
                )
                
            else:
                # Handle claim failure (already claimed, expired, etc.)
                await interaction.followup.send(f"❌ {claim_result['reason']}", ephemeral=True)
                
                # If it was claimed by someone else, update the embed
                if claim_result['reason'] == 'Already claimed':
                    try:
                        conn = self.gift_drop_system.get_db_connection()
                        cursor = conn.cursor()
                        
                        cursor.execute('''
                            SELECT claimed_by, amount FROM active_drops WHERE message_id = ?
                        ''', (interaction.message.id,))
                        
                        db_result = cursor.fetchone()
                        conn.close()
                        
                        if db_result and db_result[0]:
                            claimer_id = db_result[0]
                            amount = db_result[1]
                            claimer_mention = f"<@{claimer_id}>"
                            
                            embed = discord.Embed(
                                title="✅ Gift Already Claimed",
                                description=f"**{amount:.4f} CARTEL Dollars** was claimed by {claimer_mention}!",
                                color=0x808080,
                                timestamp=discord.utils.utcnow()
                            )
                            
                            embed.add_field(
                                name="🎯 Too Slow!",
                                value=f"{claimer_mention} was faster and claimed this drop first!",
                                inline=False
                            )
                            
                            embed.set_footer(text="Gift Drop System • Already Claimed")
                            
                            # Disable all buttons
                            for item in self.children:
                                if hasattr(item, 'disabled'):
                                    item.disabled = True
                            
                            try:
                                await interaction.message.edit(embed=embed, view=self)
                            except discord.NotFound:
                                logger.warning("Gift drop message not found during claim failure update")
                            except discord.HTTPException as e:
                                logger.error(f"Error updating message after claim failure: {e}")
                    except Exception as e:
                        logger.error(f"Error handling already claimed embed update: {e}")
        except Exception as e:
            logger.error(f"Error during claim processing: {e}")
            await interaction.followup.send("❌ An error occurred while processing your claim.", ephemeral=True)
    
    async def on_timeout(self):
        """Handle view timeout"""
        if not self.claimed:
            # Update embed to show expired status
            embed = discord.Embed(
                title="⏰ Gift Expired",
                description="This gift drop has expired and can no longer be claimed.",
                color=0xff0000,
                timestamp=discord.utils.utcnow()
            )
            embed.set_footer(text="Gift Drop System • Expired")
            
            # Disable all buttons
            for item in self.children:
                item.disabled = True
            
            try:
                # Get the message and update it
                message = None
                for guild_id, task in self.gift_drop_system.drop_tasks.items():
                    if guild_id == self.guild_id:
                        # Find the message (this is a simplified approach)
                        break
                
                # Note: In a real implementation, you'd need to track the message reference
                # For now, we'll just log the timeout
                logger.info(f"Gift drop expired: {self.amount:.4f} CARTEL Dollars")
                
            except Exception as e:
                logger.error(f"Error handling gift drop timeout: {e}")