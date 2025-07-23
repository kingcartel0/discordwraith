import discord
import psycopg2
import json
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
import asyncio
import logging

class PrizeDeliverySystem:
    """Comprehensive prize delivery system with DMs and external prize management"""

    def __init__(self, bot):
        self.bot = bot
        self.init_database()

    def init_database(self):
        """Initialize prize delivery database tables"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            # External prizes table for storing gift cards, codes, etc.
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS external_prizes (
                    id SERIAL PRIMARY KEY,
                    prize_type TEXT NOT NULL,  -- 'nitro_gift', 'steam_gift', 'amazon_gift', 'karuta_gems', 'role'
                    prize_name TEXT NOT NULL,
                    prize_code TEXT,  -- Gift code/link (encrypted)
                    prize_value REAL,  -- Monetary value
                    prize_data JSON,  -- Additional prize data
                    status TEXT DEFAULT 'available',  -- 'available', 'claimed', 'expired'
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    claimed_at TIMESTAMP,
                    claimed_by BIGINT,
                    guild_id BIGINT,
                    added_by BIGINT NOT NULL,
                    expires_at TIMESTAMP,
                    notes TEXT
                )
            ''')

            # Prize deliveries table for tracking DM deliveries
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS prize_deliveries (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    lootbox_id INTEGER,
                    prize_id INTEGER,
                    external_prize_id INTEGER,
                    delivery_type TEXT NOT NULL,  -- 'dm', 'role', 'external'
                    delivery_status TEXT DEFAULT 'pending',  -- 'pending', 'delivered', 'failed', 'retry'
                    delivery_data JSON,  -- Delivery details
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    delivered_at TIMESTAMP,
                    attempts INTEGER DEFAULT 0,
                    last_attempt TIMESTAMP,
                    error_message TEXT,
                    FOREIGN KEY (lootbox_id) REFERENCES lootbox_configs (id),
                    FOREIGN KEY (external_prize_id) REFERENCES external_prizes (id)
                )
            ''')

            # Role prize configurations
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS role_prize_configs (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    prize_name TEXT NOT NULL,
                    role_id BIGINT NOT NULL,
                    duration_hours INTEGER,  -- NULL for permanent
                    auto_assign BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by BIGINT NOT NULL,
                    UNIQUE(guild_id, prize_name)
                )
            ''')

            # Prize confirmations table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS prize_confirmations (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT NOT NULL,
                    guild_id BIGINT NOT NULL,
                    prize_name TEXT NOT NULL,
                    prize_description TEXT,
                    confirmation_method TEXT,  -- 'button', 'reaction', etc.
                    screenshot_url TEXT,  -- URL to screenshot if provided
                    notes TEXT,  -- Additional notes from user
                    confirmed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            conn.commit()
            conn.close()
            print("✅ Prize delivery system database initialized successfully")

        except Exception as e:
            print(f"❌ Error initializing prize delivery database: {e}")

    async def deliver_prize(self, user_id: int, guild_id: int, prize_data: dict, 
                           lootbox_id: int = None, prize_id: int = None) -> bool:
        """Main prize delivery function"""
        try:
            delivery_success = False

            # Handle different prize types
            if prize_data.get('prize_type') == 'role':
                delivery_success = await self.deliver_role_prize(user_id, guild_id, prize_data)
            elif prize_data.get('prize_type') == 'external':
                delivery_success = await self.deliver_external_prize(user_id, guild_id, prize_data)
            else:
                # Standard currency/item prizes
                delivery_success = await self.deliver_standard_prize(user_id, guild_id, prize_data)

            # Always send DM notification
            dm_success = await self.send_prize_dm(user_id, guild_id, prize_data, delivery_success)
            
            if not dm_success:
                # Log the DM failure but don't fail the entire delivery
                print(f"⚠️ Prize delivered but DM failed for user {user_id}")

            # Record delivery
            await self.record_delivery(user_id, guild_id, prize_data, lootbox_id, prize_id, delivery_success)

            return dm_success

        except Exception as e:
            print(f"❌ Error delivering prize: {e}")
            return False

    async def deliver_role_prize(self, user_id: int, guild_id: int, prize_data: dict) -> bool:
        """Deliver role-based prizes with automatic assignment"""
        try:
            guild = self.bot.get_guild(guild_id)
            if not guild:
                return False

            member = guild.get_member(user_id)
            if not member:
                return False

            # Get role configuration
            role_config = await self.get_role_config(guild_id, prize_data.get('name'))
            if not role_config:
                return False

            role = guild.get_role(role_config['role_id'])
            if not role:
                return False

            # Check if auto-assign is enabled
            if role_config.get('auto_assign', True):
                # Add role to user
                await member.add_roles(role, reason=f"Lootbox prize: {prize_data.get('name')}")

                # Schedule removal if temporary
                if role_config.get('duration_hours'):
                    await self.schedule_role_removal(user_id, guild_id, role.id, role_config['duration_hours'])

                return True

        except Exception as e:
            print(f"❌ Error delivering role prize: {e}")
            return False

    async def deliver_external_prize(self, user_id: int, guild_id: int, prize_data: dict) -> bool:
        """Deliver external prizes (gift cards, codes, etc.)"""
        try:
            # Get available external prize
            external_prize = await self.get_available_external_prize(prize_data.get('external_type'))
            if not external_prize:
                return False

            # Mark as claimed
            await self.claim_external_prize(external_prize['id'], user_id, guild_id)

            # Update prize data with external prize info
            prize_data['external_prize'] = external_prize

            return True

        except Exception as e:
            print(f"❌ Error delivering external prize: {e}")
            return False

    async def deliver_standard_prize(self, user_id: int, guild_id: int, prize_data: dict) -> bool:
        """Deliver standard currency/item prizes"""
        try:
            if prize_data.get('prize_type') == 'currency':
                from utils.fake_currency_system import FakeCurrencySystem
                fake_currency = FakeCurrencySystem()

                prize_value = prize_data.get('prize_value', {})
                
                # Handle both dict format {'amount': X, 'currency': Y} and direct numeric format
                if isinstance(prize_value, dict):
                    currency_type = prize_value.get('currency', 'currency')
                    amount = float(prize_value.get('amount', 0))
                elif isinstance(prize_value, (int, float)):
                    currency_type = 'currency'  # Default currency type
                    amount = float(prize_value)
                else:
                    print(f"❌ Invalid prize_value format: {type(prize_value)} - {prize_value}")
                    return False

                if amount > 0:
                    fake_currency.add_balance(user_id, guild_id, currency_type, amount)
                    print(f"✅ Delivered {amount} {currency_type} to user {user_id}")
                    return True
                else:
                    print(f"❌ Invalid amount: {amount}")
                    return False

        except Exception as e:
            print(f"❌ Error delivering standard prize: {e}")
            return False

    async def send_prize_dm(self, user_id: int, guild_id: int, prize_data: dict, delivery_success: bool):
        """Send DM to user about their prize"""
        try:
            print(f"🔍 Attempting to send DM to user_id: {user_id}")
            user = self.bot.get_user(user_id)
            if not user:
                print(f"🔍 User not in cache, fetching from API...")
                user = await self.bot.fetch_user(user_id)
            if not user:
                print(f"❌ Could not find user {user_id}")
                return False
            
            print(f"🔍 Found user: {user} (type: {type(user)})")
            
            # Verify this is actually a User object, not the bot itself
            if hasattr(user, 'bot') and user.bot:
                print(f"❌ Error: Got bot user instead of target user!")
                return False

            guild = self.bot.get_guild(guild_id)
            guild_name = guild.name if guild else "Unknown Server"

            # Create prize DM embed
            embed = discord.Embed(
                title="🎁 Prize Delivered!",
                description=f"You won a prize from **{guild_name}**!",
                color=discord.Color.gold()
            )

            # Add prize details
            embed.add_field(
                name="Prize",
                value=f"**{prize_data.get('name', 'Unknown Prize')}**",
                inline=False
            )

            embed.add_field(
                name="Description",
                value=prize_data.get('description', 'No description'),
                inline=False
            )

            # Add specific prize info based on type
            if prize_data.get('prize_type') == 'currency':
                prize_value = prize_data.get('prize_value', {})
                # Handle both dict format {'amount': X} and direct numeric format
                if isinstance(prize_value, dict):
                    amount = prize_value.get('amount', 0)
                elif isinstance(prize_value, (int, float)):
                    amount = float(prize_value)
                else:
                    amount = 0
                from utils.currency_config import CurrencyConfig
                currency_config = CurrencyConfig()
                currency_name = currency_config.get_currency_name(guild_id)

                # Use smart formatting like the other systems
                if amount >= 1000:
                    formatted_amount = f"{amount:,.2f}"
                elif amount >= 1:
                    formatted_amount = f"{amount:.2f}"
                elif amount >= 0.01:
                    formatted_amount = f"{amount:.4f}"
                elif amount > 0:
                    formatted_amount = f"{amount:.8f}"
                else:
                    formatted_amount = "0.00"

                embed.add_field(
                    name="💰 Currency Awarded",
                    value=f"{formatted_amount} {currency_name}",
                    inline=True
                )

            elif prize_data.get('prize_type') == 'role':
                embed.add_field(
                    name="🎭 Role Assigned",
                    value=f"You have been given the **{prize_data.get('name')}** role!",
                    inline=False
                )

            elif prize_data.get('external_prize'):
                external = prize_data['external_prize']
                embed.add_field(
                    name="🎫 External Prize",
                    value=f"**{external['prize_name']}**",
                    inline=False
                )

                if external.get('prize_code'):
                    embed.add_field(
                        name="🔑 Your Code",
                        value=f"```{external['prize_code']}```",
                        inline=False
                    )

                if external.get('notes'):
                    embed.add_field(
                        name="📝 Instructions",
                        value=external['notes'],
                        inline=False
                    )

            # Add delivery status
            if delivery_success:
                embed.add_field(
                    name="✅ Status",
                    value="Prize delivered successfully!",
                    inline=True
                )
            else:
                embed.add_field(
                    name="⚠️ Status",
                    value="Prize delivery pending - contact support if issues persist",
                    inline=True
                )

            embed.set_footer(text=f"From {guild_name} • {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

            # Send DM with confirmation button
            try:
                from utils.prize_delivery_views import PrizeConfirmationView
                confirmation_view = PrizeConfirmationView(user_id, guild_id, prize_data, self)
                await user.send(embed=embed, view=confirmation_view)
                print(f"✅ Prize DM sent successfully to user {user_id} with confirmation button")
                return True
            except discord.Forbidden:
                print(f"❌ Cannot send DM to user {user_id} - DMs disabled or bot blocked")
                return False
            except Exception as dm_error:
                print(f"❌ Error sending DM: {dm_error}")
                return False

        except Exception as e:
            print(f"❌ Error in send_prize_dm: {e}")
            return False

    async def get_role_config(self, guild_id: int, prize_name: str) -> Optional[dict]:
        """Get role configuration for a prize"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            cursor.execute('''
                SELECT * FROM role_prize_configs 
                WHERE guild_id = %s AND prize_name = %s
            ''', (guild_id, prize_name))

            result = cursor.fetchone()
            conn.close()

            if result:
                return {
                    'id': result[0],
                    'guild_id': result[1],
                    'prize_name': result[2],
                    'role_id': result[3],
                    'duration_hours': result[4],
                    'auto_assign': result[5],
                    'created_at': result[6],
                    'created_by': result[7]
                }
            return None

        except Exception as e:
            print(f"❌ Error getting role config: {e}")
            return None

    async def get_available_external_prize(self, prize_type: str) -> Optional[dict]:
        """Get an available external prize"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            cursor.execute('''
                SELECT * FROM external_prizes 
                WHERE prize_type = %s AND status = 'available' 
                AND (expires_at IS NULL OR expires_at > NOW())
                ORDER BY created_at ASC
                LIMIT 1
            ''', (prize_type,))

            result = cursor.fetchone()
            conn.close()

            if result:
                return {
                    'id': result[0],
                    'prize_type': result[1],
                    'prize_name': result[2],
                    'prize_code': result[3],
                    'prize_value': result[4],
                    'prize_data': json.loads(result[5]) if result[5] else {},
                    'status': result[6],
                    'created_at': result[7],
                    'notes': result[14]
                }
            return None

        except Exception as e:
            print(f"❌ Error getting external prize: {e}")
            return None

    async def claim_external_prize(self, prize_id: int, user_id: int, guild_id: int):
        """Mark external prize as claimed"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            cursor.execute('''
                UPDATE external_prizes 
                SET status = 'claimed', claimed_at = NOW(), claimed_by = %s, guild_id = %s
                WHERE id = %s
            ''', (user_id, guild_id, prize_id))

            conn.commit()
            conn.close()

        except Exception as e:
            print(f"❌ Error claiming external prize: {e}")

    async def record_delivery(self, user_id: int, guild_id: int, prize_data: dict, 
                             lootbox_id: int, prize_id: int, success: bool):
        """Record prize delivery attempt"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            delivery_type = prize_data.get('prize_type', 'standard')
            status = 'delivered' if success else 'failed'
            external_prize_id = prize_data.get('external_prize', {}).get('id')

            cursor.execute('''
                INSERT INTO prize_deliveries 
                (user_id, guild_id, lootbox_id, prize_id, external_prize_id, 
                 delivery_type, delivery_status, delivery_data, delivered_at, attempts)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', (user_id, guild_id, lootbox_id, prize_id, external_prize_id,
                  delivery_type, status, json.dumps(prize_data), 
                  datetime.now() if success else None, 1))

            conn.commit()
            conn.close()

        except Exception as e:
            print(f"❌ Error recording delivery: {e}")

    async def schedule_role_removal(self, user_id: int, guild_id: int, role_id: int, hours: int):
        """Schedule automatic role removal"""
        try:
            # Create a task to remove the role after the specified time
            await asyncio.sleep(hours * 3600)  # Convert hours to seconds

            guild = self.bot.get_guild(guild_id)
            if not guild:
                return

            member = guild.get_member(user_id)
            if not member:
                return

            role = guild.get_role(role_id)
            if not role:
                return

            if role in member.roles:
                await member.remove_roles(role, reason="Temporary lootbox role expired")

        except Exception as e:
            print(f"❌ Error scheduling role removal: {e}")

    # External prize management methods
    async def add_external_prize(self, prize_type: str, prize_name: str, prize_code: str,
                                prize_value: float, guild_id: int, added_by: int,
                                expires_at: datetime = None, notes: str = None) -> int:
        """Add external prize to database"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO external_prizes 
                (prize_type, prize_name, prize_code, prize_value, guild_id, 
                 added_by, expires_at, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
            ''', (prize_type, prize_name, prize_code, prize_value, guild_id,
                  added_by, expires_at, notes))

            prize_id = cursor.fetchone()[0]
            conn.commit()
            conn.close()

            return prize_id

        except Exception as e:
            print(f"❌ Error adding external prize: {e}")
            return None

    async def get_external_prizes(self, guild_id: int, prize_type: str = None, 
                                 status: str = None) -> List[dict]:
        """Get external prizes with optional filters"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            query = 'SELECT * FROM external_prizes WHERE guild_id = %s'
            params = [guild_id]

            if prize_type:
                query += ' AND prize_type = %s'
                params.append(prize_type)

            if status:
                query += ' AND status = %s'
                params.append(status)

            query += ' ORDER BY created_at DESC'

            cursor.execute(query, params)
            results = cursor.fetchall()
            conn.close()

            prizes = []
            for result in results:
                prizes.append({
                    'id': result[0],
                    'prize_type': result[1],
                    'prize_name': result[2],
                    'prize_code': result[3],
                    'prize_value': result[4],
                    'prize_data': json.loads(result[5]) if result[5] else {},
                    'status': result[6],
                    'created_at': result[7],
                    'claimed_at': result[8],
                    'claimed_by': result[9],
                    'guild_id': result[10],
                    'added_by': result[11],
                    'expires_at': result[12],
                    'notes': result[13]
                })

            return prizes

        except Exception as e:
            print(f"❌ Error getting external prizes: {e}")
            return []

    async def remove_external_prize(self, prize_id: int, guild_id: int) -> bool:
        """Remove external prize"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            cursor.execute('''
                DELETE FROM external_prizes 
                WHERE id = %s AND guild_id = %s
            ''', (prize_id, guild_id))

            success = cursor.rowcount > 0
            conn.commit()
            conn.close()

            return success

        except Exception as e:
            print(f"❌ Error removing external prize: {e}")
            return False

    async def configure_role_prize(self, guild_id: int, prize_name: str, role_id: int,
                                  duration_hours: int, auto_assign: bool, created_by: int) -> bool:
        """Configure role prize settings"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO role_prize_configs 
                (guild_id, prize_name, role_id, duration_hours, auto_assign, created_by)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (guild_id, prize_name) 
                DO UPDATE SET 
                    role_id = EXCLUDED.role_id,
                    duration_hours = EXCLUDED.duration_hours,
                    auto_assign = EXCLUDED.auto_assign,
                    created_by = EXCLUDED.created_by
            ''', (guild_id, prize_name, role_id, duration_hours, auto_assign, created_by))

            conn.commit()
            conn.close()

            return True

        except Exception as e:
            print(f"❌ Error configuring role prize: {e}")
            return False

    async def record_prize_confirmation(self, user_id: int, guild_id: int, prize_data: dict, confirmation_data: dict = None) -> bool:
        """Record that user confirmed they received their prize"""
        try:
            conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
            cursor = conn.cursor()

            # Enhanced confirmation method tracking
            confirmation_method = 'button'
            screenshot_url = None
            notes = None
            
            if confirmation_data:
                confirmation_method = confirmation_data.get('verification_method', 'button')
                screenshot_url = confirmation_data.get('screenshot_url')
                notes = confirmation_data.get('notes')

            # First, check if the columns exist and add them if they don't
            try:
                cursor.execute('''
                    ALTER TABLE prize_confirmations 
                    ADD COLUMN IF NOT EXISTS screenshot_url TEXT,
                    ADD COLUMN IF NOT EXISTS notes TEXT
                ''')
                conn.commit()
            except Exception as alter_error:
                print(f"Note: Could not alter table (may already exist): {alter_error}")
                # Continue anyway, the columns might already exist

            cursor.execute('''
                INSERT INTO prize_confirmations 
                (user_id, guild_id, prize_name, prize_type, prize_value, screenshot_url, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            ''', (user_id, guild_id, prize_data.get('name', 'Unknown Prize'), 
                  prize_data.get('prize_type', 'unknown'), str(prize_data.get('prize_value', {})), screenshot_url, notes))

            conn.commit()
            conn.close()

            # Send notification to confirmation channel with screenshot info
            await self.send_confirmation_notification(user_id, guild_id, prize_data, confirmation_data)

            return True

        except Exception as e:
            print(f"❌ Error recording prize confirmation: {e}")
            return False

    async def send_confirmation_notification(self, user_id: int, guild_id: int, prize_data: dict, confirmation_data: dict = None):
        """Send confirmation notification to designated channel"""
        try:
            # Get confirmation channel from guild config
            from utils.guild_config import GuildConfigDatabase
            guild_config_db = GuildConfigDatabase()
            confirmation_channel_id = guild_config_db.get_confirmation_channel_id(guild_id)

            if not confirmation_channel_id:
                print(f"No confirmation channel set for guild {guild_id}")
                return

            channel = self.bot.get_channel(confirmation_channel_id)
            if not channel:
                print(f"Confirmation channel {confirmation_channel_id} not found")
                return

            guild = self.bot.get_guild(guild_id)
            if not guild:
                print(f"Guild {guild_id} not found")
                return

            user = self.bot.get_user(user_id)
            if not user:
                try:
                    user = await self.bot.fetch_user(user_id)
                except:
                    print(f"User {user_id} not found")
                    return

            # Create compact, clean confirmation embed
            embed = discord.Embed(
                title="✅ Prize Confirmed",
                description=f"{user.mention} received **{prize_data.get('name', 'Unknown Prize')}**",
                color=0x57F287  # Discord green
            )

            # Single clean field with essential info
            prize_info = f"**User:** {user.display_name}\n"
            
            # Add prize value if it's currency
            if prize_data.get('prize_type') == 'currency':
                prize_value = prize_data.get('prize_value', {})
                if isinstance(prize_value, dict) and 'amount' in prize_value:
                    amount = prize_value['amount']
                    from utils.currency_config import CurrencyConfig
                    currency_config = CurrencyConfig()
                    currency_name = currency_config.get_currency_name(guild_id)
                    prize_info += f"**Value:** {amount:.2f} {currency_name}\n"
            
            prize_info += f"**Time:** <t:{int(datetime.now().timestamp())}:R>"
            
            embed.add_field(
                name="Details",
                value=prize_info,
                inline=False
            )

            # Add screenshot if provided (compact display)
            if confirmation_data and confirmation_data.get('screenshot_url'):
                embed.set_image(url=confirmation_data['screenshot_url'])
                embed.add_field(
                    name="📸 Screenshot",
                    value="Verification provided",
                    inline=True
                )

            # Add notes if provided (compact display)
            if confirmation_data and confirmation_data.get('notes'):
                embed.add_field(
                    name="📝 Notes",
                    value=confirmation_data['notes'][:100] + "..." if len(confirmation_data['notes']) > 100 else confirmation_data['notes'],
                    inline=True
                )

            # Clean footer
            embed.set_footer(text=f"ID: {guild_id}")

            await channel.send(embed=embed)

        except Exception as e:
            print(f"❌ Error sending confirmation notification: {e}")