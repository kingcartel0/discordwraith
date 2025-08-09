#!/usr/bin/env python3
"""
Server Splash Background Rotator
Automatically rotates Discord server splash background images every 20 minutes
"""
import asyncio
import aiohttp
import logging
import os
import psycopg2
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional
import discord
from discord.ext import commands

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ServerSplashRotator:
    """Manages automatic server splash background image rotation"""

    def __init__(self, bot):
        self.bot = bot
        self.database_url = os.environ.get('DATABASE_URL')
        self.rotation_interval = 20 * 60  # 20 minutes in seconds
        self.target_guild_id = 872042429472178208
        self.lifecycle_channel_id = 1328948377810894858
        self.running = False
        self.rotation_task = None
        self.current_image_index = 0
        
        # Splash background images provided
        self.splash_images = [
            {
                'url': 'https://i.imgur.com/Fu2sh7O.jpeg',
                'title': 'Splash Background 1',
                'description': 'First splash background image'
            },
            {
                'url': 'https://i.imgur.com/SKrpVue.jpeg',
                'title': 'Splash Background 2',
                'description': 'Second splash background image'
            },
            {
                'url': 'https://i.imgur.com/9SRI5fP.jpeg',
                'title': 'Splash Background 3',
                'description': 'Third splash background image'
            },
            {
                'url': 'https://i.imgur.com/pR5hpwY.jpeg',
                'title': 'Splash Background 4',
                'description': 'Fourth splash background image'
            },
            {
                'url': 'https://i.imgur.com/DHaLIyL.jpeg',
                'title': 'Splash Background 5',
                'description': 'Fifth splash background image'
            },
            {
                'url': 'https://i.imgur.com/z0i3lb1.jpeg',
                'title': 'Splash Background 6',
                'description': 'Sixth splash background image'
            },
            {
                'url': 'https://i.imgur.com/eBSN7yd.jpeg',
                'title': 'Splash Background 7',
                'description': 'Seventh splash background image'
            },
            {
                'url': 'https://i.imgur.com/nMZwNAu.jpeg',
                'title': 'Splash Background 8',
                'description': 'Eighth splash background image'
            },
            {
                'url': 'https://i.imgur.com/P6HoGrZ.jpeg',
                'title': 'Splash Background 9',
                'description': 'Ninth splash background image'
            },
            {
                'url': 'https://i.imgur.com/2S74gdo.jpeg',
                'title': 'Splash Background 10',
                'description': 'Tenth splash background image'
            }
        ]
        
        # Initialize database
        self.init_database()

    def init_database(self):
        """Initialize splash rotation tracking table"""
        try:
            if self.database_url:
                with psycopg2.connect(self.database_url) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute('''
                            CREATE TABLE IF NOT EXISTS server_splash_rotation (
                                guild_id BIGINT PRIMARY KEY,
                                current_image_index INTEGER DEFAULT 0,
                                last_rotation TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                                rotation_enabled BOOLEAN DEFAULT TRUE,
                                total_rotations INTEGER DEFAULT 0
                            )
                        ''')

                        # Insert or update guild record
                        cursor.execute('''
                            INSERT INTO server_splash_rotation (guild_id)
                            VALUES (%s)
                            ON CONFLICT (guild_id) DO NOTHING
                        ''', (self.target_guild_id,))

                        conn.commit()
                        logger.info("✅ Server splash rotation database initialized")
        except Exception as e:
            logger.error(f"❌ Error initializing splash rotation database: {e}")

    async def download_image(self, image_url: str) -> Optional[bytes]:
        """Download image content from URL"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(image_url) as response:
                    if response.status == 200:
                        content = await response.read()
                        # Discord has a 10MB limit for splash images
                        if len(content) > 10 * 1024 * 1024:
                            logger.warning(f"⚠️ Image too large: {len(content)} bytes")
                            return None
                        return content
                    else:
                        logger.error(f"❌ Failed to download image: HTTP {response.status}")
        except Exception as e:
            logger.error(f"❌ Error downloading image: {e}")

        return None

    async def update_server_splash(self, image_data: bytes, image_title: str) -> bool:
        """Update Discord server splash image"""
        try:
            guild = self.bot.get_guild(self.target_guild_id)
            if not guild:
                logger.error(f"❌ Guild {self.target_guild_id} not found")
                return False

            # Check if bot has manage_guild permission
            if not guild.me.guild_permissions.manage_guild:
                logger.error("❌ Bot missing manage_guild permission")
                return False

            # Update server splash image
            await guild.edit(splash=image_data, reason="Automated splash rotation")

            logger.info(f"✅ Successfully updated server splash to: {image_title}")
            return True

        except discord.HTTPException as e:
            if e.status == 400:
                logger.error("❌ Invalid image format or server doesn't support splash images")
            elif e.status == 403:
                logger.error("❌ Missing permissions to change server splash")
            else:
                logger.error(f"❌ Discord API error updating splash: {e}")
        except Exception as e:
            logger.error(f"❌ Error updating server splash: {e}")

        return False

    async def send_lifecycle_notification(self, old_image: str, new_image: str):
        """Send rotation notification to lifecycle channel"""
        try:
            channel = self.bot.get_channel(self.lifecycle_channel_id)
            if not channel:
                logger.warning(f"⚠️ Lifecycle channel {self.lifecycle_channel_id} not found")
                return

            embed = discord.Embed(
                title="🖼️ Server Splash Rotated",
                color=0x3498db,
                timestamp=datetime.now(timezone.utc)
            )

            embed.add_field(
                name="Previous Splash",
                value=f"📸 {old_image}",
                inline=False
            )

            embed.add_field(
                name="New Splash",
                value=f"🎨 {new_image}",
                inline=False
            )

            embed.add_field(
                name="Next Rotation",
                value=f"⏰ <t:{int((datetime.now(timezone.utc) + timedelta(seconds=self.rotation_interval)).timestamp())}:R>",
                inline=False
            )

            embed.set_footer(text="Server Splash Rotation System")

            await channel.send(embed=embed)
            logger.info(f"📢 Sent splash rotation notification to lifecycle channel")

        except Exception as e:
            logger.error(f"❌ Error sending lifecycle notification: {e}")

    async def update_database_status(self, image_index: int, total_rotations: int):
        """Update rotation status in database"""
        try:
            if self.database_url:
                with psycopg2.connect(self.database_url) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute('''
                            UPDATE server_splash_rotation
                            SET current_image_index = %s,
                                last_rotation = NOW(),
                                total_rotations = %s
                            WHERE guild_id = %s
                        ''', (image_index, total_rotations, self.target_guild_id))

                        conn.commit()
                        logger.info(f"📊 Updated database: index={image_index}, rotations={total_rotations}")
        except Exception as e:
            logger.error(f"❌ Error updating database: {e}")

    async def load_database_status(self) -> Dict:
        """Load current rotation status from database"""
        try:
            if self.database_url:
                with psycopg2.connect(self.database_url) as conn:
                    with conn.cursor() as cursor:
                        cursor.execute('''
                            SELECT current_image_index, total_rotations, last_rotation, rotation_enabled
                            FROM server_splash_rotation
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

        return {'current_index': 0, 'total_rotations': 0, 'last_rotation': None, 'enabled': True}

    async def perform_rotation(self):
        """Perform a single splash rotation"""
        try:
            # Load current status
            status = await self.load_database_status()
            if not status.get('enabled', True):
                logger.info("⏸️ Splash rotation disabled")
                return

            # Get current and next image
            current_index = status['current_index']
            old_image = self.splash_images[current_index]['title'] if current_index < len(self.splash_images) else "Unknown"

            # Move to next image
            next_index = (current_index + 1) % len(self.splash_images)
            next_image = self.splash_images[next_index]

            logger.info(f"🔄 Rotating splash: {old_image} → {next_image['title']}")

            # Download and set new splash
            image_data = await self.download_image(next_image['url'])
            if not image_data:
                logger.error(f"❌ Failed to download image: {next_image['url']}")
                return

            # Update server splash
            success = await self.update_server_splash(image_data, next_image['title'])
            if not success:
                logger.error("❌ Failed to update server splash")
                return

            # Update tracking
            total_rotations = status['total_rotations'] + 1
            await self.update_database_status(next_index, total_rotations)
            self.current_image_index = next_index

            # Send notification
            await self.send_lifecycle_notification(old_image, next_image['title'])

            logger.info(f"✅ Splash rotation completed: {old_image} → {next_image['title']}")

        except Exception as e:
            logger.error(f"❌ Error in splash rotation: {e}")

    async def start_rotation_system(self):
        """Start the splash rotation system"""
        if self.running:
            logger.info("🔄 Splash rotation system already running")
            return

        logger.info("🚀 Starting server splash rotation system...")
        self.running = True

        # Initial setup
        status = await self.load_database_status()
        self.current_image_index = status['current_index']

        logger.info(f"📸 Loaded {len(self.splash_images)} splash images for rotation")

        # Start rotation loop
        self.rotation_task = asyncio.create_task(self.rotation_loop())
        logger.info(f"✅ Splash rotation system started (interval: {self.rotation_interval // 60} minutes)")

    async def rotation_loop(self):
        """Main rotation loop"""
        while self.running:
            try:
                logger.info(f"⏰ Next splash rotation in {self.rotation_interval // 60} minutes")
                await asyncio.sleep(self.rotation_interval)

                if self.running:
                    await self.perform_rotation()

            except Exception as e:
                logger.error(f"❌ Error in rotation loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying

    async def stop_rotation_system(self):
        """Stop the splash rotation system"""
        logger.info("🛑 Stopping splash rotation system...")
        self.running = False

        if self.rotation_task:
            self.rotation_task.cancel()
            try:
                await self.rotation_task
            except asyncio.CancelledError:
                pass

        logger.info("✅ Splash rotation system stopped")

# Main execution
async def main():
    """Run splash rotator as standalone script"""
    
    # Setup Discord bot
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix='!', intents=intents)

    @bot.event
    async def on_ready():
        logger.info(f"🤖 Server Splash Rotator connected as {bot.user}")
        logger.info(f"🎯 Target Guild ID: 872042429472178208")
        logger.info(f"⏰ Rotation interval: 20 minutes")

        # Initialize and start rotation system
        rotator = ServerSplashRotator(bot)
        await rotator.start_rotation_system()

    # Run bot
    token = os.environ.get('DISCORD_TOKEN')
    if token:
        await bot.start(token)
    else:
        logger.error("❌ DISCORD_TOKEN not found in environment")

if __name__ == "__main__":
    asyncio.run(main())