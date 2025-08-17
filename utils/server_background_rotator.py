"""
Server Background Image Rotator
Automatically rotates Discord server background images every 20 minutes using Imgur gallery
"""
import asyncio
import aiohttp
import logging
import os
import psycopg2
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional
import discord
import random
import hashlib

logger = logging.getLogger(__name__)

class ServerBackgroundRotator:
    """Manages automatic server background image rotation"""

    def __init__(self, bot, guild_config_db=None):
        self.bot = bot
        self.guild_config_db = guild_config_db
        self.database_url = os.environ.get('DATABASE_URL')
        self.discord_channel_id = 1406504572964442235  # Channel with background images
        self.rotation_interval = 20 * 60  # 20 minutes in seconds
        self.target_guild_id = 872042429472178208
        self.lifecycle_channel_id = 1328948377810894858
        self.running = False
        self.rotation_task = None
        self.current_image_index = 0
        self.image_cache = []

        # Initialize database
        self.init_database()

    def init_database(self):
        """Initialize background rotation tracking table"""
        try:
            if self.database_url:
                # Use asyncpg-style connection string parsing for psycopg2
                import psycopg2
                with psycopg2.connect(self.database_url) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute('''
                            CREATE TABLE IF NOT EXISTS server_background_rotation (
                                guild_id BIGINT PRIMARY KEY,
                                current_image_index INTEGER DEFAULT 0,
                                last_rotation TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                                rotation_enabled BOOLEAN DEFAULT TRUE,
                                total_rotations INTEGER DEFAULT 0,
                                imgur_gallery_hash TEXT,
                                cached_images TEXT
                            )
                        ''')

                        # Insert or update guild record
                        cursor.execute('''
                            INSERT INTO server_background_rotation (guild_id, imgur_gallery_hash)
                            VALUES (%s, %s)
                            ON CONFLICT (guild_id) DO UPDATE SET
                                imgur_gallery_hash = EXCLUDED.imgur_gallery_hash
                        ''', (self.target_guild_id, str(self.discord_channel_id)))

                        conn.commit()
                        logger.info("✅ Server background rotation database initialized")
            else:
                logger.warning("⚠️ DATABASE_URL not set, using fallback defaults")
        except Exception as e:
            logger.error(f"❌ Error initializing background rotation database: {e}")
            logger.info("🔄 Continuing without database - using fallback defaults")

    async def fetch_discord_channel_images(self) -> List[Dict]:
        """Fetch all images from the Discord channel"""
        try:
            channel = self.bot.get_channel(self.discord_channel_id)
            if not channel:
                logger.error(f"❌ Channel {self.discord_channel_id} not found")
                return []

            logger.info(f"📡 Fetching images from Discord channel: {channel.name}")
            images = []
            
            # Fetch all messages with images from the channel
            async for message in channel.history(limit=200):  # Reasonable limit
                if message.attachments:
                    for attachment in message.attachments:
                        # Check if attachment is an image
                        if any(attachment.filename.lower().endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.webp']):
                            images.append({
                                'url': attachment.url,
                                'filename': attachment.filename,
                                'title': f"Background Image {len(images) + 1}",
                                'description': f"Discord image: {attachment.filename}",
                                'message_id': message.id,
                                'size': attachment.size
                            })

            logger.info(f"📸 Found {len(images)} images in Discord channel")
            return images

        except Exception as e:
            logger.error(f"❌ Error fetching Discord channel images: {e}")
            return []

    async def fetch_imgur_gallery_images(self) -> List[Dict]:
        """Fetch images for rotation - now using Discord channel"""
        return await self.fetch_discord_channel_images()

    async def download_image_from_url(self, url: str) -> Optional[bytes]:
        """Download image from Discord URL"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        content = await response.read()
                        # Discord has a 10MB limit for background images
                        if len(content) > 10 * 1024 * 1024:
                            logger.warning(f"⚠️ Image too large: {len(content)} bytes")
                            return None
                        logger.info(f"✅ Downloaded image: {len(content)} bytes")
                        return content
                    else:
                        logger.error(f"❌ Failed to download image: HTTP {response.status}")
                        return None
        except Exception as e:
            logger.error(f"❌ Error downloading image from URL: {e}")
            return None

    async def download_image(self, image_path: str) -> Optional[bytes]:
        """Load image content from local file"""
        try:
            # Check if it's a local path or URL
            if image_path.startswith('http'):
                # Fallback to URL download for backwards compatibility
                async with aiohttp.ClientSession() as session:
                    async with session.get(image_path) as response:
                        if response.status == 200:
                            content = await response.read()
                            # Discord has a 10MB limit for background images
                            if len(content) > 10 * 1024 * 1024:
                                logger.warning(f"⚠️ Image too large: {len(content)} bytes")
                                return None
                            return content
                        else:
                            logger.error(f"❌ Failed to download image: HTTP {response.status}")
            else:
                # Load from local file
                with open(image_path, 'rb') as f:
                    content = f.read()
                    # Discord has a 10MB limit for background images
                    if len(content) > 10 * 1024 * 1024:
                        logger.warning(f"⚠️ Image too large: {len(content)} bytes")
                        return None
                    logger.info(f"✅ Loaded local image: {len(content)} bytes")
                    return content
                    
        except Exception as e:
            logger.error(f"❌ Error loading image: {e}")

        return None

    async def update_server_background(self, image_data: bytes, image_title: str) -> bool:
        """Update Discord server background image"""
        try:
            guild = self.bot.get_guild(self.target_guild_id)
            if not guild:
                logger.error(f"❌ Guild {self.target_guild_id} not found")
                return False

            # Check if bot has manage_guild permission
            if not guild.me.guild_permissions.manage_guild:
                logger.error("❌ Bot missing manage_guild permission")
                return False

            # Update server background (splash image)
            await guild.edit(splash=image_data, reason="Automated background rotation")

            logger.info(f"✅ Successfully updated server background to: {image_title}")
            return True

        except discord.HTTPException as e:
            if e.status == 400:
                logger.error("❌ Invalid image format or server doesn't support background images")
            elif e.status == 403:
                logger.error("❌ Missing permissions to change server background")
            else:
                logger.error(f"❌ Discord API error updating background: {e}")
        except Exception as e:
            logger.error(f"❌ Error updating server background: {e}")

        return False

    async def send_lifecycle_notification(self, old_image: str, new_image: str):
        """Send rotation notification to lifecycle channel"""
        try:
            channel = self.bot.get_channel(self.lifecycle_channel_id)
            if not channel:
                logger.warning(f"⚠️ Lifecycle channel {self.lifecycle_channel_id} not found")
                return

            embed = discord.Embed(
                title="🖼️ Server Background Rotated",
                color=0x9b59b6,
                timestamp=datetime.now(timezone.utc)
            )

            embed.add_field(
                name="Previous Background",
                value=f"📸 {old_image}",
                inline=False
            )

            embed.add_field(
                name="New Background",
                value=f"🎨 {new_image}",
                inline=False
            )

            embed.add_field(
                name="Next Rotation",
                value=f"⏰ <t:{int((datetime.now(timezone.utc) + timedelta(seconds=self.rotation_interval)).timestamp())}:R>",
                inline=False
            )

            embed.set_footer(text="Server Background Rotation System")

            await channel.send(embed=embed)
            logger.info(f"📢 Sent background rotation notification to lifecycle channel")

        except Exception as e:
            logger.error(f"❌ Error sending lifecycle notification: {e}")

    async def update_database_status(self, image_index: int, total_rotations: int):
        """Update rotation status in database"""
        try:
            if self.database_url:
                import psycopg2
                with psycopg2.connect(self.database_url) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute('''
                            UPDATE server_background_rotation
                            SET current_image_index = %s,
                                last_rotation = NOW(),
                                total_rotations = %s,
                                cached_images = %s
                            WHERE guild_id = %s
                        ''', (image_index, total_rotations, str(len(self.image_cache)), self.target_guild_id))

                        conn.commit()
                        logger.info(f"📊 Updated database: index={image_index}, rotations={total_rotations}")
            else:
                logger.info(f"📊 Database not available, tracking locally: index={image_index}, rotations={total_rotations}")
        except Exception as e:
            logger.error(f"❌ Error updating database: {e}")
            logger.info(f"📊 Continuing without database: index={image_index}, rotations={total_rotations}")

    async def load_database_status(self) -> Dict:
        """Load current rotation status from database"""
        try:
            if self.database_url:
                import psycopg2
                with psycopg2.connect(self.database_url) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute('''
                            SELECT current_image_index, total_rotations, last_rotation, rotation_enabled
                            FROM server_background_rotation
                            WHERE guild_id = %s
                        ''', (self.target_guild_id,))

                        result = cursor.fetchone()
                        if result:
                            return {
                                'current_index': result[0] or 0,
                                'total_rotations': result[1] or 0,
                                'last_rotation': result[2],
                                'enabled': result[3]
                            }
        except Exception as e:
            logger.error(f"❌ Error loading database status: {e}")
            logger.info("🔄 Using fallback defaults")

        return {'current_index': 0, 'total_rotations': 0, 'last_rotation': None, 'enabled': True}

    async def perform_rotation(self):
        """Perform a single background rotation"""
        try:
            # Load current status
            status = await self.load_database_status()
            if not status.get('enabled', True):
                logger.info("⏸️ Background rotation disabled")
                return

            # Refresh image cache if empty
            if not self.image_cache:
                self.image_cache = await self.fetch_imgur_gallery_images()
                if not self.image_cache:
                    logger.error("❌ No images available for rotation")
                    return

            # Get current and next image
            current_index = status['current_index']
            old_image = self.image_cache[current_index]['title'] if current_index < len(self.image_cache) else "Unknown"

            # Move to next image
            next_index = (current_index + 1) % len(self.image_cache)
            next_image = self.image_cache[next_index]

            logger.info(f"🔄 Rotating background: {old_image} → {next_image['title']}")

            # Load and set new background
            if 'url' in next_image:
                # Download from Discord URL
                image_data = await self.download_image_from_url(next_image['url'])
                if not image_data:
                    logger.error(f"❌ Failed to download image: {next_image['url']}")
                    return
            else:
                # Fallback to local file (backwards compatibility)
                image_data = await self.download_image(next_image.get('local_path', ''))
                if not image_data:
                    logger.error(f"❌ Failed to load image: {next_image.get('local_path', 'unknown')}")
                    return

            # Update server background
            success = await self.update_server_background(image_data, next_image['title'])
            if not success:
                logger.error("❌ Failed to update server background")
                return

            # Update tracking
            total_rotations = status['total_rotations'] + 1
            await self.update_database_status(next_index, total_rotations)
            self.current_image_index = next_index

            # Send notification
            await self.send_lifecycle_notification(old_image, next_image['title'])

            logger.info(f"✅ Background rotation completed: {old_image} → {next_image['title']}")

        except Exception as e:
            logger.error(f"❌ Error in background rotation: {e}")

    async def start_rotation_system(self):
        """Start the background rotation system"""
        if self.running:
            logger.info("🔄 Background rotation system already running")
            return

        logger.info("🚀 Starting server background rotation system...")
        self.running = True

        # Initial setup
        status = await self.load_database_status()
        self.current_image_index = status['current_index']

        # Fetch initial image cache
        self.image_cache = await self.fetch_imgur_gallery_images()
        logger.info(f"📸 Loaded {len(self.image_cache)} images for rotation")

        # Perform immediate rotation to start the system
        logger.info("🚀 Performing immediate rotation to initialize system...")
        await self.perform_rotation()

        # Start rotation loop
        self.rotation_task = asyncio.create_task(self.rotation_loop())
        logger.info(f"✅ Background rotation system started (interval: {self.rotation_interval // 60} minutes)")

    async def rotation_loop(self):
        """Main rotation loop"""
        while self.running:
            try:
                logger.info(f"⏰ Next background rotation in {self.rotation_interval // 60} minutes")
                await asyncio.sleep(self.rotation_interval)

                if self.running:
                    await self.perform_rotation()

            except Exception as e:
                logger.error(f"❌ Error in rotation loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying

    async def stop_rotation_system(self):
        """Stop the background rotation system"""
        logger.info("🛑 Stopping background rotation system...")
        self.running = False

        if self.rotation_task:
            self.rotation_task.cancel()
            try:
                await self.rotation_task
            except asyncio.CancelledError:
                pass

        logger.info("✅ Background rotation system stopped")

# Standalone script functionality
async def main():
    """Run background rotator as standalone script"""
    import discord
    from discord.ext import commands

    # Setup Discord bot
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix='!', intents=intents)

    @bot.event
    async def on_ready():
        logger.info(f"🤖 Background Rotator connected as {bot.user}")

        # Initialize and start rotation system
        rotator = ServerBackgroundRotator(bot)
        await rotator.start_rotation_system()

    # Run bot
    token = os.environ.get('DISCORD_TOKEN')
    if token:
        await bot.start(token)
    else:
        logger.error("❌ DISCORD_TOKEN not found in environment")

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

    asyncio.run(main())