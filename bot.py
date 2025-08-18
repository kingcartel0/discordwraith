import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import os
import random
import string
import time
import re
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Union, Any, List, Dict
from dotenv import load_dotenv
import aiohttp
import psycopg2
import json
import base64

# Initialize Sentry monitoring
from utils.sentry_config import init_sentry, capture_workflow_exception, add_breadcrumb
init_sentry("Main Discord Bot")

# Initialize DataDog monitoring
from utils.datadog_config import init_datadog, track_guild_count, track_database_operation
datadog_monitor = init_datadog("Main Discord Bot")

# Set up logging
logger = logging.getLogger(__name__)

# Import interaction fixes
from utils.interaction_fixes import safe_button_interaction, safe_defer_interaction, safe_send_response, EnhancedView

# Import centralized error logging
from utils.error_logger import setup_error_logger, log_error, log_workflow_start

# Import all the working systems
from utils.working_sc_verification import WorkingSCVerifier, VerificationDatabase
# LOOTBOX SYSTEM MOVED TO ISOLATED BOT - DO NOT RE-ADD
from star_citizen_wiki_api import StarCitizenWikiAPI

# Import database connection manager
from utils.database_connection import DatabaseManager

# Import Enhanced Star Citizen Updates
from utils.enhanced_sc_updates import EnhancedSCUpdates

# Import Star Citizen Events Tracker
from utils.starcitizen_events import StarCitizenEventsTracker

# Import WoW Updates Tracker
from utils.wow_updates import WoWUpdatesTracker

# Import Channel Follower Reposter
from utils.channel_follower_reposter import ChannelFollowerReposter

# Import RSI Ship Database and Pledge Scraper
from utils.rsi_ship_database import rsi_ship_db
from utils.enhanced_ship_embed_system import enhanced_ship_embed_system
from utils.rsi_pledge_scraper import rsi_pledge_scraper

# Initialize Enhanced Star Citizen Updates (will be set when bot is ready)
enhanced_sc_updates = None

# Initialize Star Citizen Events Tracker
sc_events_tracker = StarCitizenEventsTracker()

# Initialize WoW Updates Tracker (will be set when bot is ready)
wow_updates_tracker = None

# Initialize Channel Follower Reposter (will be set when bot is ready)
channel_reposter = None

# Force update SCBot panel function
async def force_update_scbot_panel():
    """Force update the SCBot panel with new image"""
    try:
        scbot_panel_channel_id = 1383191739010908270
        scbot_panel_message_id = 1405087414753558598
        
        channel = bot.get_channel(scbot_panel_channel_id)
        if channel:
            message = await channel.fetch_message(scbot_panel_message_id)
            if message:
                # Get current event data
                event_data = await sc_events_tracker.get_current_events()
                
                # Create updated embed
                embed = discord.Embed(color=0xFFD700, title="CARTEL", url="https://robertsspaceindustries.com/en/orgs/CARTELPMC")
                embed.add_field(
                    name="**ORG Requirements:**",
                    value="<:Legatus:1403128248841273417> — [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1273819882168778762> — [Game Package](https://robertsspaceindustries.com/pledge)\n<:spectrum:1406373266754375760> — [Reputable on Spectrum](https://robertsspaceindustries.com/spectrum/community/SC)\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
                    inline=False
                )
                
                # Add Alpha 4.3 event information and set new image
                event_image_url = "https://i.ibb.co/tTzCYvDF/0veni123.jpg"  # Updated Alpha 4.3 large image
                
                # Add Alpha 4.3: Dark Territory event field
                embed.add_field(
                    name='🌌 **Current Star Citizen Event**',
                    value="🚀 **Alpha 4.3: Dark Territory**\n**What Secrets Lie Beneath?**\n[📺 Watch Trailer](https://www.youtube.com/watch?v=MCJlD2Meuek) • [📰 Comm-Link](https://robertsspaceindustries.com/en/comm-link/transmission/20709-Alpha-43-Dark-Territory)",
                    inline=False
                )
                
                embed.set_image(url=event_image_url)
                embed.set_thumbnail(url="https://i.ibb.co/wF5tpCgv/0-CIGLOL-1.jpg")
                
                # Update the message with persistent view
                view = SCBotVerificationView()
                await message.edit(embed=embed, view=view)
                print(f"✅ Force updated SCBot panel with new image: {event_image_url}")
                return True
    except Exception as e:
        print(f"❌ Error force updating SCBot panel: {e}")
        return False

# Star Citizen events monitoring function
async def start_sc_events_monitoring():
    """Monitor Star Citizen events for SCBot panel updates"""
    await asyncio.sleep(30)  # Wait for bot to fully start
    print("🌌 Starting Star Citizen events monitoring for SCBot panel...")
    
    current_event_name = None
    scbot_panel_channel_id = 1383191739010908270  # Specific channel ID
    scbot_panel_message_id = 1405087414753558598  # Updated message ID
    
    while True:
        try:
            # Check for current event
            event_data = await sc_events_tracker.get_current_events()
            new_event_name = event_data.get('name') if event_data else None
            
            # If event has changed, update the SCBot panel
            if new_event_name != current_event_name:
                print(f"🔄 Star Citizen event changed: {current_event_name} → {new_event_name}")
                current_event_name = new_event_name
                
                # Update the SCBot panel
                try:
                    channel = bot.get_channel(scbot_panel_channel_id)
                    if channel:
                        message = await channel.fetch_message(scbot_panel_message_id)
                        if message:
                            # Create updated embed
                            embed = discord.Embed(color=0xFFD700, title="CARTEL", url="https://robertsspaceindustries.com/en/orgs/CARTELPMC")
                            embed.add_field(
                                name="**ORG Requirements:**",
                                value="<:Legatus:1403128248841273417> — [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1273819882168778762> — [Game Package](https://robertsspaceindustries.com/pledge)\n<:spectrum:1406373266754375760> — [Reputable on Spectrum](https://robertsspaceindustries.com/spectrum/community/SC)\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
                                inline=False
                            )
                            
                            # Add Alpha 4.3 event information with fixed image
                            event_image_url = "https://i.ibb.co/tTzCYvDF/0veni123.jpg"  # Keep large image constant as requested
                            
                            # Add Alpha 4.3: Dark Territory event field
                            embed.add_field(
                                name='🌌 **Current Star Citizen Event**',
                                value="🚀 **Alpha 4.3: Dark Territory**\n**What Secrets Lie Beneath?**\n[📺 Watch Trailer](https://www.youtube.com/watch?v=MCJlD2Meuek) • [📰 Comm-Link](https://robertsspaceindustries.com/en/comm-link/transmission/20709-Alpha-43-Dark-Territory)",
                                inline=False
                            )
                            
                            embed.set_image(url=event_image_url)
                            embed.set_thumbnail(url="https://i.ibb.co/wF5tpCgv/0-CIGLOL-1.jpg")
                            
                            # Update the message with persistent view
                            view = SCBotVerificationView()
                            await message.edit(embed=embed, view=view)
                            print(f"✅ Updated SCBot panel with new event: {new_event_name}")
                except Exception as e:
                    print(f"❌ Error updating SCBot panel: {e}")
            
            # Wait 10 minutes before checking again
            await asyncio.sleep(600)
            
        except Exception as e:
            print(f"❌ Error in Star Citizen events monitoring: {e}")
            await asyncio.sleep(300)  # Wait 5 minutes on error

# Import crypto views
from utils.crypto_wallet_views import WalletDashboardView
from utils.crypto_gifting_views import GiftConfirmationView
# from utils.crypto_gift_drop_views import GiftDropClaimView  # Temporarily disabled due to dependency

# Animation theme commands moved to isolated lootbox bot
from utils.animation_theme_commands import AnimationThemeCommands

# Server Splash Rotator Class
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

        # Initialize splash images list (will be loaded when bot is ready)
        self.splash_images = []

        # Initialize database
        self.init_database()

    async def load_discord_channel_images(self):
        """Load images from Discord channel 1406504572964442235"""
        try:
            channel = self.bot.get_channel(1406504572964442235)  # 🗞︱server-bgs
            if not channel:
                logger.error(f"❌ Discord channel 1406504572964442235 not found")
                return
                
            logger.info(f"📡 Fetching images from Discord channel: {channel.name}")
            
            # Fetch messages with image attachments
            images = []
            image_counter = 1
            
            async for message in channel.history(limit=50):
                if message.attachments:
                    for attachment in message.attachments:
                        if attachment.content_type and attachment.content_type.startswith('image/'):
                            images.append({
                                'url': attachment.url,
                                'title': f'Background Image {image_counter}',
                                'description': f'Discord channel background {image_counter}'
                            })
                            image_counter += 1
                            
            # Sort by title to maintain consistent order
            images.sort(key=lambda x: x['title'])
            self.splash_images = images
            logger.info(f"📸 Found {len(images)} images in Discord channel")
            
        except Exception as e:
            logger.error(f"❌ Error fetching Discord channel images: {e}")
            self.splash_images = []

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

    async def download_image_from_url(self, url: str) -> Optional[bytes]:
        """Download image from Discord URL"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        content = await response.read()
                        # Discord has a 10MB limit for splash images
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

    async def load_database_status(self) -> dict:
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

            # Download image from Discord URL
            if 'url' not in next_image:
                logger.error(f"❌ Image missing URL field: {next_image}")
                return
                
            image_data = await self.download_image_from_url(next_image['url'])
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
            await asyncio.sleep(60)  # Wait 1 minute before retrying

    async def force_rotation(self):
        """Force an immediate splash rotation for testing"""
        if len(self.splash_images) == 0:
            logger.warning("⚠️ No splash images available for rotation")
            return False
            
        logger.info("🚀 Forcing immediate splash rotation...")
        await self.perform_rotation()
        return True

    async def start_rotation_system(self):
        """Start the splash rotation system"""
        if self.running:
            logger.info("🔄 Splash rotation system already running")
            return

        logger.info("🚀 Starting server splash rotation system...")
        self.running = True

        # Load Discord channel images first
        await self.load_discord_channel_images()
        
        if not self.splash_images:
            logger.error("❌ No splash images loaded from Discord channel")
            return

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

# Giveaway View for verification announcements
class GiveawayView(EnhancedView):
    """View for the Recent Giveaways button"""

    def __init__(self):
        super().__init__(timeout=None)  # Persistent view

    @discord.ui.button(label="🎁 Recent Giveaways", style=discord.ButtonStyle.secondary, custom_id="recent_giveaways")
    async def recent_giveaways_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show recent giveaways when button is clicked"""

        try:
            # Check if interaction is already responded to
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True)

            # Create multiple embeds for each giveaway category
            embeds = []

            # Overview embed
            overview_embed = discord.Embed(
                title="🎁 Recent Community Giveaways",
                description="We've given away **$425.57** worth of prizes to our community members!",
                color=0x7289da
            )
            overview_embed.add_field(
                name="📊 Giveaway Summary",
                value="• Gaming: 3 games worth $279.47 (inc. tax)\n• Discord Nitro: 9 subscriptions worth $96.66 (inc. tax)\n• Discord Nameplates: 3 exclusive items worth $16.11 (inc. tax)\n• Bot Subscriptions: 1 lifetime subscription worth $33.33 (inc. tax)",
                inline=False
            )
            overview_embed.add_field(
                name="📅 Giveaway Period",
                value="Since <t:1754089200:D>",
                inline=False
            )
            overview_embed.set_footer(text="CARTEL • Swipe through to see individual items")
            embeds.append(overview_embed)

            # Battlefield 6 embed
            bf6_embed = discord.Embed(
                title="🎮 Battlefield 6 - Standard Edition (Preorder)",
                description="**2x copies given away**\nPlatform: Steam\nBase Value: $69.99 each + tax ($75.24)\nTotal Value: $150.48",
                color=0xff6600
            )

            # Set specific Battlefield 6 image - use large BF6 artwork
            bf6_embed.set_image(url="https://i.ibb.co/k2hb1tvL/0bf610best.jpg")

            # Set specific Battlefield 6 thumbnail
            bf6_embed.set_thumbnail(url="https://cdn2.steamgriddb.com/icon/328252d059cf8a2279ee8d6043a18802/32/256x256.png")

            bf6_embed.add_field(
                name="Game Details",
                value="• Genre: First-Person Shooter\n• Developer: DICE\n• Publisher: Electronic Arts\n• Status: Preorder Available\n• Expected Release: 2025",
                inline=False
            )
            bf6_embed.add_field(
                name="💰 Tax Information",
                value="• Base Price: $69.99\n• Sales Tax (7.5%): $5.25\n• Final Price: $75.24 each",
                inline=False
            )
            bf6_embed.add_field(
                name="📸 Proof",
                value="[View Giveaway Screenshot](https://imgur.com/a/giveaway-proof-discord-gg-cartel-po9ZMLh)",
                inline=False
            )
            bf6_embed.set_footer(text="CARTEL • Total Value: $150.48 (including taxes)")
            embeds.append(bf6_embed)

            # The Crew Motorfest embed
            crew_embed = discord.Embed(
                title="🏎️ The Crew Motorfest - Ultimate Edition",
                description="**1x copy given away**\nPlatform: Ubisoft Connect\nBase Value: $119.99 + tax ($128.99)\nTotal Value: $128.99",
                color=0x0066cc
            )

            # Set specific Crew Motorfest image
            crew_embed.set_image(url="https://i.ibb.co/XfkHtNkq/0-EDbanner.jpg")

            # Set specific Crew Motorfest thumbnail
            crew_embed.set_thumbnail(url="https://i.ibb.co/d4RBn35P/0mficon.png")

            crew_embed.add_field(
                name="Game Details",
                value="• Genre: Open-World Racing\n• Developer: Ubisoft Ivory Tower\n• Platform: Ubisoft Connect\n• Includes: Season Pass + All DLC",
                inline=False
            )
            crew_embed.add_field(
                name="💰 Tax Information",
                value="• Base Price: $119.99\n• Sales Tax (7.5%): $9.00\n• Final Price: $128.99",
                inline=False
            )
            crew_embed.add_field(
                name="📸 Proof",
                value="[View Giveaway Screenshot](https://imgur.com/a/giveaway-proof-discord-gg-cartel-po9ZMLh)",
                inline=False
            )
            crew_embed.set_footer(text="CARTEL • Total Value: $128.99 (including taxes)")
            embeds.append(crew_embed)

            # Discord Nitro embed
            discord_nitro_embed = discord.Embed(
                title="💎 Discord Nitro Subscriptions",
                description="**9x subscriptions given away**\nBase Value: $9.99 each + tax ($10.74)\nTotal Value: $96.66",
                color=0x5865f2
            )

            # Set specific Discord Nitro image
            discord_nitro_embed.set_image(url="https://i.ibb.co/392yqDXL/0dnitro.jpg")

            # Set specific Discord Nitro thumbnail
            discord_nitro_embed.set_thumbnail(url="https://i.ibb.co/tPwzKjJp/0nitroicon.png")

            discord_nitro_embed.add_field(
                name="Nitro Benefits",
                value="• Higher quality screen sharing\n• Custom emoji anywhere\n• Larger file uploads (100MB)\n• HD video streaming\n• Server boosting perks",
                inline=False
            )
            discord_nitro_embed.add_field(
                name="💰 Tax Information",
                value="• Base Price: $9.99/month\n• Sales Tax (7.5%): $0.75\n• Final Price: $10.74/month",
                inline=False
            )
            discord_nitro_embed.add_field(
                name="📸 Proof",
                value="[View Giveaway Screenshot](https://imgur.com/a/giveaway-proof-discord-gg-cartel-po9ZMLh)",
                inline=False
            )
            discord_nitro_embed.set_footer(text="CARTEL • Total Value: $96.66 (including taxes)")
            embeds.append(discord_nitro_embed)


            # Discord Profile Nameplates embed
            discord_nameplate_embed = discord.Embed(
                title="🎭 Discord Profile Nameplates",
                description="**3x exclusive Discord nameplates given away**\nCustomizable name displays for your Discord profile\nTotal Value: $16.11 (including taxes)",
                color=0x5865f2
            )

            # Set specific Discord nameplate image using the correct image URL  
            import os
            replit_domain = os.getenv('REPLIT_DOMAINS') or os.getenv('REPLIT_DEV_DOMAIN') or os.getenv('REPLIT_URL')
            if replit_domain:
                if replit_domain.startswith(('http://', 'https://')):
                    domain = replit_domain.split('://', 1)[1]
                else:
                    domain = replit_domain
                nameplate_url = f"https://{domain}/static/discord_nameplates.png"
                discord_nameplate_embed.set_image(url=nameplate_url)
            else:
                # Fallback to direct file URL
                discord_nameplate_embed.set_image(url="attachment://discord_nameplates.png")

            # Set specific Discord nameplate thumbnail
            discord_nameplate_embed.set_thumbnail(url="https://i.ibb.co/chLj56d0/0featureicon.webp")

            discord_nameplate_embed.add_field(
                name="Items Details",
                value="• 1x Bonsai Nameplate ($5.37 inc. tax)\n• 1x Starfall Tides Nameplate ($5.37 inc. tax)\n• 1x Mini Goku Nameplate ($6.44 inc. tax)",
                inline=False
            )
            discord_nameplate_embed.add_field(
                name="💰 Tax Information",
                value="• Base Prices: $4.99, $4.99, $5.99\n• Sales Tax (7.5%): Applied to all items\n• Total with Tax: $16.11",
                inline=False
            )
            discord_nameplate_embed.add_field(
                name="📸 Proof",
                value="[View Giveaway Screenshot](https://imgur.com/a/giveaway-proof-discord-gg-cartel-po9ZMLh)",
                inline=False
            )
            discord_nameplate_embed.set_footer(text="CARTEL • Total Value: $16.11 (including taxes)")
            embeds.append(discord_nameplate_embed)

            # Discord Bot Subscriptions embed
            bot_subscription_embed = discord.Embed(
                title="🤖 Discord Bot Subscriptions",
                description="**1x Bleed Bot Lifetime subscription given away**\nBase Value: $31.00 + tax ($33.33)\nLifetime access to premium bot features",
                color=0xff4444
            )

            # Set Bleed Bot image using local file with dynamic domain
            import os
            replit_domain = os.getenv('REPLIT_DOMAINS') or os.getenv('REPLIT_DEV_DOMAIN') or os.getenv('REPLIT_URL')
            if replit_domain:
                if replit_domain.startswith(('http://', 'https://')):
                    domain = replit_domain.split('://', 1)[1]
                else:
                    domain = replit_domain
                bleed_bot_url = f"https://{domain}/static/bleed_bot_interface.png"
                bot_subscription_embed.set_image(url=bleed_bot_url)
            else:
                # Fallback to external hosted image
                bot_subscription_embed.set_image(url="https://i.ibb.co/k2hb1tvL/0bf610best.jpg")

            # Set specific Bleed Bot thumbnail
            bot_subscription_embed.set_thumbnail(url="https://i.ibb.co/V0J0DFVc/0bleed.png")

            bot_subscription_embed.add_field(
                name="Bot Features",
                value="• Advanced automation tools\n• Premium Discord integrations\n• Lifetime access (no recurring fees)\n• Priority support\n• Custom configurations",
                inline=False
            )
            bot_subscription_embed.add_field(
                name="💰 Tax Information",
                value="• Base Price: $31.00\n• Sales Tax (7.5%): $2.33\n• Final Price: $33.33",
                inline=False
            )
            bot_subscription_embed.add_field(
                name="📸 Proof",
                value="[View Giveaway Screenshot](https://imgur.com/gallery/bleed-lifetime-giveaway-discord-gg-cartel-Ir4QOwJ)",
                inline=False
            )
            bot_subscription_embed.set_footer(text="CARTEL • Total Value: $33.33 (including taxes)")
            embeds.append(bot_subscription_embed)

            # Send all embeds as follow-up (since we already deferred)
            await interaction.followup.send(embeds=embeds, ephemeral=True)

        except discord.NotFound as e:
            if "Unknown interaction" in str(e):
                logger.error(f"Giveaway button error: {e}")
                return
            logger.error(f"Discord NotFound error in GiveawayView: {e}")
        except Exception as e:
            logger.error(f"Error in GiveawayView: {e}")
            import traceback
            traceback.print_exc()

            # Only try to respond if we haven't already and interaction is still valid
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("❌ Error loading giveaway information. Please try again later.", ephemeral=True)
                else:
                    await interaction.followup.send("❌ Error loading giveaway information. Please try again later.", ephemeral=True)
            except (discord.NotFound, discord.InteractionResponded):
                pass  # Ignore if we can't send error message

# SCBot Verification System
class SCBotVerificationView(discord.ui.View):
    @discord.ui.button(label="Connect", style=discord.ButtonStyle.primary, emoji="<:0connect:1403284436996460614>", custom_id="scbot_connect")
    async def connect_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"🔗 SCBot Connect button clicked by {interaction.user} ({interaction.user.id})")
        
        try:
            # Always open modal immediately - verification check happens after modal submission
            await interaction.response.send_modal(SCBotModal())
            print(f"✅ Modal opened for {interaction.user}")
            
        except discord.InteractionResponded:
            print("❌ Interaction already responded to")
        except discord.NotFound as e:
            print(f"❌ Interaction expired: {e}")
        except Exception as e:
            print(f"❌ Error opening modal: {e}")
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("❌ Error opening verification modal. Please try again.", ephemeral=True)
            except:
                pass

    def __init__(self):
        super().__init__(timeout=None)  # Persistent view
        # Add link button manually to avoid decorator syntax issues
        link_button = discord.ui.Button(label="Comm Link", style=discord.ButtonStyle.link, url="https://robertsspaceindustries.com/en/comm-link/transmission/20709-Alpha-43-Dark-Territory")
        self.add_item(link_button)

class SCBotModal(discord.ui.Modal, title="Connect to Star Citizen"):
    def __init__(self):
        super().__init__()

    rsi_handle = discord.ui.TextInput(
        label="Star Citizen Handle",
        placeholder="@username",
        required=True,
        max_length=50
    )

    async def on_submit(self, interaction: discord.Interaction):
        handle = self.rsi_handle.value.strip()
        print(f"📝 SCBot Modal submitted with handle: '{handle}' by {interaction.user} ({interaction.user.id})")
        
        # CRITICAL: Defer immediately to prevent 3-second timeout
        try:
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True)
                print(f"✅ Modal interaction deferred successfully")
        except discord.NotFound as e:
            if "Unknown interaction" in str(e):
                print(f"❌ Modal interaction expired: {e}")
                return
            raise
        except discord.InteractionResponded:
            # Already deferred, continue
            print("Modal interaction already responded to, continuing...")
            pass

        try:
            # Check if user is already verified AFTER they submit the modal
            print(f"🔍 Checking verification status for user {interaction.user.id} after modal submission")
            verification_db = VerificationDatabase()
            is_verified = verification_db.is_user_verified(interaction.user.id)
            print(f"🔍 Verification check result after modal: {is_verified}")
            
            if is_verified:
                print(f"✅ User {interaction.user} is already verified - showing success message")
                # Get the handle they're verified with
                verified_handle = verification_db.get_user_handle(interaction.user.id)
                print(f"🔍 User is verified with handle: {verified_handle}")
                
                success_embed = discord.Embed(
                    title="✅ Already Verified",
                    description=f"You are already verified with RSI handle: **@{verified_handle}**\n\nIf you need to change your verification, please contact an administrator.",
                    color=0x57F287
                )
                await interaction.followup.send(embed=success_embed, ephemeral=True)
                return

            handle = self.rsi_handle.value.strip()
            print(f"📝 Modal submitted with handle: {handle} by {interaction.user}")

            # Get profile data first for validation and display
            print(f"🔍 Getting profile data for {handle}...")
            try:
                profile_data = await sc_verifier.get_profile_data(handle)
                print(f"✅ Profile data retrieved: {profile_data is not None}")
                if profile_data:
                    print(f"📊 Profile data keys: {list(profile_data.keys()) if isinstance(profile_data, dict) else 'Not a dict'}")
            except Exception as profile_error:
                print(f"❌ Error getting profile data: {profile_error}")
                profile_data = None

            # Generate SCBot-style verification code first (shorter)
            print(f"🔐 Generating verification code...")
            import hashlib
            import random
            unique_string = f"{interaction.user.id}{handle}{random.randint(1000, 9999)}"
            hash_part = hashlib.md5(unique_string.encode()).hexdigest()[:8]  # Only use first 8 characters
            verification_code = f"SCVER-{hash_part}"
            print(f"✅ Generated code: {verification_code}")

            # Check if profile exists - show error for non-existent handles
            profile_exists = profile_data and profile_data.get('exists', True)

            # Use starcitizen-api.com for better data first
            api_key = os.getenv('STARCITIZEN_API_KEY')
            print(f"🔑 Using StarCitizen API: {'Yes' if api_key else 'No'}")

            # Get real profile data from starcitizen-api.com
            real_profile_data = None
            if api_key:
                try:
                    import requests
                    api_url = f"https://api.starcitizen-api.com/{api_key}/v1/live/user/{handle}"
                    print(f"🌐 Fetching from API: {api_url}")
                    response = requests.get(api_url, timeout=10)
                    if response.status_code == 200:
                        api_data = response.json()
                        print(f"📋 API Response: {api_data}")
                        if api_data.get('success') and api_data.get('data') and api_data['data'].get('profile'):
                            data = api_data['data']['profile']
                            profile_exists = True  # API confirms profile exists
                            # Extract location, fluency, and organization from the API response
                            location_data = data.get('location', {})
                            fluency_data = data.get('fluency', [])

                            # Get organization data from the API response
                            org_data = api_data['data'].get('organization', {})
                            org_image = org_data.get('image', '')
                            org_name = org_data.get('name', '')
                            org_sid = org_data.get('sid', '')
                            org_rank = org_data.get('rank', '')

                            # Extract citizen ID from 'id' field (format: '#103440')
                            citizen_record = data.get('id', 'N/A')
                            # Normalize citizen_id format: "n/a" → "N/A"
                            if isinstance(citizen_record, str) and citizen_record.lower() == 'n/a':
                                citizen_record = 'N/A'
                            # Keep the # symbol as it should be displayed

                            real_profile_data = {
                                'display_name': data.get('display', handle),
                                'handle': data.get('handle', handle),
                                'avatar_url': data.get('image'),
                                'enlisted_date': data.get('enlisted'),
                                'verified': data.get('verified', False),
                                'location': location_data,
                                'fluency': fluency_data,
                                'citizen_id': citizen_record,
                                'badge': data.get('badge'),  # Extract Star Citizen display title badge
                                'organization': {
                                    'name': org_name,
                                    'image': org_image,
                                    'sid': org_sid,
                                    'rank': org_rank
                                }
                            }
                            print(f"🏷️ Extracted badge from API: {data.get('badge')}")
                            print(f"🌍 Location data from API: {location_data}")
                            print(f"🗣️ Fluency data from API: {fluency_data}")
                            print(f"🏢 Organization data from API: {org_name} ({org_sid}) - {org_rank}")
                            print(f"✅ Got API data: {real_profile_data}")
                except Exception as e:
                    print(f"❌ API error: {e}")

            # Check if profile actually exists from both sources
            if not profile_exists and not real_profile_data:
                print(f"❌ Handle {handle} does not exist on RSI")
                # SCBot style error message
                error_embed = discord.Embed(
                    description="<:0warning:1403284666831736842> The Star Citizen account could not be found.",
                    color=0xff0000
                )
                instruction_embed = discord.Embed(
                    description=f"**Handle `@{handle}` does not exist on RSI**.\n\nPlease check your spelling and try again.\n\n**Need help**? [open a ticket](https://discord.com/channels/872042429472178208/1361274301654761623).",
                    color=0x2b2d31
                )
                await interaction.followup.send(embeds=[error_embed, instruction_embed], ephemeral=True)
                return

            print(f"✅ Profile validation successful for {handle}")

            # Use API data if available, otherwise fall back to scraped data
            profile_to_use = real_profile_data if real_profile_data else profile_data

            # Ensure we have a profile_to_use, create basic one if needed
            if not profile_to_use:
                profile_to_use = {
                    'display_name': handle,
                    'citizen_id': 'N/A',
                    'avatar_url': '',
                    'enlisted_date': 'Unknown',
                    'organization': None,
                    'location': 'N/A',
                    'language': 'N/A'
                }

            # If no organization from API, check scraped data for org info
            if profile_to_use and profile_to_use.get('organization') is None:
                if profile_data and profile_data.get('organization'):
                    profile_to_use['organization'] = profile_data['organization']

            print(f"📋 Using profile data: {profile_to_use}")

            # Extract and clean data with proper fallbacks
            if profile_to_use:
                # Get display name and UEE Citizen Record from profile data
                display_name = profile_to_use.get('display_name', handle)
                citizen_id = profile_to_use.get('citizen_id', 'N/A')
                avatar_url = profile_to_use.get('avatar_url', '')
                
                # Keep the original display name (removed problematic filtering)

                # Format display name with UEE Citizen Record
                if citizen_id and citizen_id != 'N/A':
                    # Ensure citizen_id has # prefix (API already includes it, scraped data might not)
                    if not str(citizen_id).startswith('#'):
                        citizen_id = f"#{citizen_id}"
                    formatted_display_name = f"{display_name} ({citizen_id})"
                else:
                    formatted_display_name = f"{display_name} (N/A)"

                print(f"🖼️ Clean display name: {display_name}")
                print(f"🆔 UEE Citizen Record: {citizen_id}")
                print(f"🖼️ Formatted display name: {formatted_display_name}")
                print(f"🖼️ Avatar URL: {avatar_url}")

                # Format enlisted date
                enlisted_date_str = profile_to_use.get('enlisted_date', '')
                print(f"🖼️ Enlisted date string: {enlisted_date_str}")

                # Convert enlisted date to unix timestamp if available
                enlisted_unix = 0
                if enlisted_date_str and enlisted_date_str != 'Unknown':
                    try:
                        # Handle ISO format from API (like "2012-10-27T00:00:00.000000")
                        if 'T' in str(enlisted_date_str):
                            # Remove microseconds if present and handle ISO format
                            date_str = str(enlisted_date_str).split('.')[0]  # Remove microseconds
                            dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                            enlisted_unix = int(dt.timestamp())
                        # Handle basic date formats
                        elif re.match(r'\d{4}-\d{2}-\d{2}', str(enlisted_date_str)):
                            dt = datetime.strptime(str(enlisted_date_str), '%Y-%m-%d')
                            enlisted_unix = int(dt.timestamp())
                        elif re.match(r'[A-Z][a-z]{2}\s+\d{1,2},\s+\d{4}', str(enlisted_date_str)):  # "Nov 14, 2021" format
                            dt = datetime.strptime(str(enlisted_date_str), '%b %d, %Y')
                            enlisted_unix = int(dt.timestamp())
                        elif '<t:' in str(enlisted_date_str) and ':' in str(enlisted_date_str):  # Already formatted Discord timestamp
                            # Extract unix timestamp from Discord format <t:1234567890:d>
                            timestamp_match = re.search(r'<t:(\d+):', str(enlisted_date_str))
                            if timestamp_match:
                                enlisted_unix = int(timestamp_match.group(1))
                            else:
                                enlisted_unix = int(datetime(2012, 10, 10).timestamp())  # Star Citizen announcement date
                        else:
                            # Try to extract raw enlisted_unix from profile_data if available
                            if profile_to_use and 'enlisted_unix' in profile_to_use:
                                enlisted_unix = profile_to_use['enlisted_unix']
                            else:
                                enlisted_unix = int(datetime(2012, 10, 10).timestamp())  # Star Citizen announcement date
                    except Exception as e:
                        print(f"❌ Date parsing error for '{enlisted_date_str}': {e}")
                        # Try to extract raw enlisted_unix from profile_data if available
                        if profile_to_use and 'enlisted_unix' in profile_to_use:
                            enlisted_unix = profile_to_use['enlisted_unix']
                        else:
                            enlisted_unix = int(datetime(2012, 10, 10).timestamp())  # Star Citizen announcement date
                else:
                    # Check if profile_data has enlisted_unix even if enlisted_date is Unknown
                    if profile_to_use and 'enlisted_unix' in profile_to_use:
                        enlisted_unix = profile_to_use['enlisted_unix']
                    else:
                        enlisted_unix = int(datetime(2012, 10, 10).timestamp())  # Star Citizen announcement date
            else:
                # Fallback if no profile data
                display_name = handle
                formatted_display_name = f"{handle} (𝙽/𝙰)"
                enlisted_unix = int(datetime(2012, 10, 10).timestamp())
                avatar_url = ''
                print(f"❌ Using fallback profile info")

            # Store verification attempt
            print(f"💾 Storing verification attempt...")
            verification_db.store_verification(interaction.user.id, handle, verification_code)
            print(f"✅ Stored verification attempt")

            # Create profile confirmation embed with updated structure
            print(f"📋 Creating profile confirmation embed...")

            # Create confirmation question embed (above profile)
            confirmation_embed = discord.Embed(
                description="Do you want to link to this Star Citizen account?",
                color=0x2b2d31
            )

            # Create title with display name that links to RSI profile
            profile_url = f"https://robertsspaceindustries.com/citizens/{handle}"
            embed = discord.Embed(
                title=formatted_display_name,  # Use formatted display name with citizen ID
                url=profile_url,
                color=0x2b2d31
            )
            print(f"✅ Created profile embed with title: {formatted_display_name}")

            # Extract location and language info from the profile data
            location_info = "N/A"
            language_info = "N/A"

            if profile_to_use:
                # Get location information - handle both string and dict formats
                location = profile_to_use.get('location', 'N/A')
                if location and location != 'N/A':
                    if isinstance(location, dict):
                        # Old API format
                        country = location.get('country', '')
                        region = location.get('region', '')
                        if country and region:
                            location_info = f"{region}, {country}"
                        elif country:
                            location_info = country
                    elif isinstance(location, str):
                        # New scraped format - already properly formatted
                        location_info = location

                # Get language information - handle both array and string formats
                language = profile_to_use.get('language', 'N/A')
                fluency = profile_to_use.get('fluency', [])

                if language and language != 'N/A':
                    # New scraped format - direct string
                    language_info = language
                elif fluency and isinstance(fluency, list) and len(fluency) > 0:
                    # Old API format - array of languages
                    valid_languages = [lang for lang in fluency if lang and lang.strip()]
                    if valid_languages:
                        language_info = ", ".join(valid_languages)

            # Add enhanced profile info with @ symbol, location, and language
            profile_lines = [
                f"**RSI Handle:** `@{handle.lower()}`",
                f"**Enlisted:** <t:{enlisted_unix}:D>",
                f"**Location:** {location_info}",
                f"**Language:** {language_info}"
            ]

            embed.add_field(
                name="Profile Information",
                value="\n".join(profile_lines),
                inline=False
            )

            # Add RSI profile picture thumbnail for profile confirmation embed only
            if avatar_url:
                embed.set_thumbnail(url=avatar_url)
                print(f"✅ Set profile thumbnail: {avatar_url}")

            # Get organization banner image from RSI org page
            org_banner_url = "https://i.ibb.co/k635DYBT/000bannersc.jpg"  # Updated CARTEL banner

            if profile_to_use and profile_to_use.get('organization') and profile_to_use.get('organization').get('name'):
                org_data = profile_to_use['organization']
                org_sid = org_data.get('sid', '')
                org_name = org_data.get('name', '')

                if org_sid:
                    print(f"🏢 Fetching banner for organization: {org_name} ({org_sid})")
                    try:
                        import requests
                        from bs4 import BeautifulSoup

                        # Construct RSI org page URL
                        org_url = f"https://robertsspaceindustries.com/orgs/{org_sid}"
                        print(f"🌐 Fetching org page: {org_url}")

                        # Fetch the organization page
                        headers = {
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/53.36'
                        }
                        response = requests.get(org_url, headers=headers, timeout=10)

                        if response.status_code == 200:
                            soup = BeautifulSoup(response.content, 'html.parser')

                            # Look for the banner image in various possible locations
                            banner_img = None

                            # Check for main banner image
                            banner_selectors = [
                                'img.organization-banner',
                                '.organization-banner img',
                                '.banner-image img',
                                '.org-banner img',
                                'img[src*="banner"]',
                                'img[src*="cover"]'
                            ]

                            for selector in banner_selectors:
                                banner_img = soup.select_one(selector)
                                if banner_img:
                                    break

                            # If no specific banner, look for large images that might be banners
                            if not banner_img:
                                all_images = soup.find_all('img')
                                for img in all_images:
                                    src = img.get('src', '')
                                    # Look for images that are likely banners based on URL patterns
                                    if any(term in src.lower() for term in ['banner', 'cover', 'header', 'organization']):
                                        if 'heap_infobox' not in src:  # Exclude small logos
                                            banner_img = img
                                            break

                            if banner_img:
                                banner_src = banner_img.get('src', '')
                                if banner_src:
                                    # Make sure it's a full URL
                                    if banner_src.startswith('//'):
                                        banner_src = 'https:' + banner_src
                                    elif banner_src.startswith('/'):
                                        banner_src = 'https://robertsspaceindustries.com' + banner_src

                                    if banner_src.startswith('http'):
                                        # Add cache-busting parameter to force fresh image load
                                        import time
                                        cache_buster = f"?v={int(time.time())}"
                                        org_banner_url = banner_src + cache_buster
                                        print(f"✅ Found organization banner: {org_banner_url}")
                                    else:
                                        print(f"❌ Invalid banner URL: {banner_src}")
                                else:
                                    print(f"❌ No banner src found")
                            else:
                                print(f"❌ No banner image found on org page")
                        else:
                            print(f"❌ Failed to fetch org page: {response.status_code}")

                    except Exception as e:
                        print(f"❌ Error fetching org banner: {e}")
                else:
                    print(f"❌ No organization SID found")
            else:
                print(f"❌ No organization data found")

            # Set the organization banner image
            embed.set_image(url=org_banner_url)
            print(f"✅ Set organization banner image: {org_banner_url}")

            print(f"✅ Profile confirmation embed created with display_name: {formatted_display_name}")

            # Create Yes/No confirmation view - use local variables, not self attributes
            view = SCBotConfirmView(handle, verification_code, interaction.user.id)

            print(f"✅ Sending profile confirmation with embeds and view...")
            print(f"📋 confirmation_embed: {confirmation_embed.to_dict() if confirmation_embed else 'None'}")
            print(f"📋 embed: {embed.to_dict() if embed else 'None'}")
            print(f"📋 view: {view}")
            print(f"📋 view type: {type(view)}")
            await interaction.followup.send(embeds=[confirmation_embed, embed], view=view, ephemeral=True)
            print(f"✅ Profile confirmation sent successfully to {interaction.user}")

        except Exception as e:
            print(f"❌ CRITICAL Modal submission error: {e}")
            print(f"❌ Error type: {type(e).__name__}")
            print(f"❌ Error args: {e.args}")
            print(f"❌ Error at step: Profile confirmation generation/sending")
            import traceback
            traceback.print_exc()
            error_embed = discord.Embed(
                description="<:0warning:1403284666831736842> The Star Citizen account could not be verified.",
                color=0xff0000
            )
            # Check if verification_code was generated before using it
            if 'verification_code' in locals():
                # Create a profile embed for retry instructions
                profile_embed = discord.Embed(
                    description="Add the following text to your Star Citizen bio and click verify:",
                    color=0x2b2d31
                )
                profile_embed.set_thumbnail(url="https://i.ibb.co/60WFJZpv/0rsibrick.png")
                profile_embed.set_image(url="https://i.ibb.co/V0b15HK6/new.gif")
                profile_embed.add_field(
                    name="",
                    value=f"```{verification_code}```",
                    inline=False
                )
                # Create verify button view for retry
                view = SCBotVerifyView(handle, verification_code, interaction.user.id)
                await interaction.followup.send(embeds=[error_embed, profile_embed], view=view, ephemeral=True)
            else:
                # If no verification code was generated, just send error
                await interaction.followup.send(embed=error_embed, ephemeral=True)


class SCBotConfirmView(EnhancedView):
    def __init__(self, rsi_handle: str, verification_code: str, user_id: int):
        super().__init__(timeout=300)  # 5 minute timeout
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
        self.user_id = user_id

    @discord.ui.button(label="Yes", style=discord.ButtonStyle.success, emoji="<:0check:1403284094175150092>")
    async def yes_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.defer(ephemeral=True)
        except discord.InteractionResponse:
            pass

        if interaction.user.id != self.user_id:
            await safe_send_response(interaction, "This verification is not for you.", ephemeral=True)
            return

        print(f"✅ Yes button clicked by {interaction.user} for {self.rsi_handle}")

        try:
            # Generate fresh verification code and show "Add to bio" step (shorter)
            import hashlib
            import random
            unique_string = f"{interaction.user.id}{self.rsi_handle}{random.randint(1000, 9999)}"
            hash_part = hashlib.md5(unique_string.encode()).hexdigest()[:5]  # Only use first 5 characters
            new_verification_code = f"SCVER-{hash_part}"

            print(f"🔐 Generated new verification code: {new_verification_code}")

            # Store verification attempt in database
            verification_db.store_verification(interaction.user.id, self.rsi_handle, new_verification_code)

            # Create "Add to bio" embed
            embed = discord.Embed(
                description="Add the following text to your Star Citizen bio and click verify:",
                color=0x2b2d31
            )
            embed.set_thumbnail(url="https://i.ibb.co/60WFJZpv/0rsibrick.png")
            embed.set_image(url="https://i.ibb.co/V0b15HK6/new.gif")

            # Add verification code field
            embed.add_field(
                name="",
                value=f"```{new_verification_code}```",
                inline=False
            )

            # Create verify button view
            view = SCBotVerifyView(self.rsi_handle, new_verification_code, interaction.user.id)

            # Disable current buttons
            for item in self.children:
                item.disabled = True

            await interaction.edit_original_response(embed=embed, view=view)
            return

        except Exception as e:
            print(f"❌ Yes button error: {e}")
            error_embed = discord.Embed(
                description="<:0warning:1403284666831736842> Error generating verification code. Please try again.",
                color=0xff0000
            )
            await interaction.followup.send(embed=error_embed, ephemeral=True)


    @discord.ui.button(label="No", style=discord.ButtonStyle.danger, emoji="<:0x:1403284159987974205>")
    async def no_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.defer(ephemeral=True)
        except discord.InteractionResponse:
            pass

        if interaction.user.id != self.user_id:
            await safe_send_response(interaction, "This verification is not for you.", ephemeral=True)
            return

        embed = discord.Embed(
            description="Verification cancelled.",
            color=0x2b2d31
        )

        # Disable all buttons
        for item in self.children:
            item.disabled = True

        await interaction.edit_original_response(embed=embed, view=self)

class SCBotVerifyView(EnhancedView):
    def __init__(self, rsi_handle: str, verification_code: str, user_id: int):
        super().__init__(timeout=600)  # 10 minute timeout
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
        self.user_id = user_id

    @discord.ui.button(label="Verify", style=discord.ButtonStyle.primary, emoji="<:0btn:1403283903648764001>")
    @safe_button_interaction
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.response.defer(ephemeral=True)
        except discord.InteractionResponse:
            pass

        if interaction.user.id != self.user_id:
            await safe_send_response(interaction, "This verification is not for you.", ephemeral=True)
            return
        print(f"🔍 Verify button clicked by {interaction.user} for handle: {self.rsi_handle}")

        try:
            # Step 1: Check for verification code in profile bio
            print(f"🔍 Checking verification code in bio for {self.rsi_handle}...")
            code_found = await sc_verifier.check_verification_code(self.rsi_handle, self.verification_code)

            if not code_found:
                print(f"❌ Verification code not found in {self.rsi_handle}'s bio")

                # Generate a new verification code (shorter - 5 characters)
                import hashlib
                unique_string = f"{interaction.user.id}{self.rsi_handle}{random.randint(1000, 9999)}"
                hash_part = hashlib.md5(unique_string.encode()).hexdigest()[:5]  # Only use first 5 characters
                new_verification_code = f"SCVER-{hash_part}"
                self.verification_code = new_verification_code

                # Update the verification attempt in database with new code
                verification_db.store_verification(interaction.user.id, self.rsi_handle, new_verification_code)
                print(f"🔐 Generated new verification code: {new_verification_code}")

                # Create error embed
                error_embed = discord.Embed(
                    description="<:0warning:1403284666831736842> The Star Citizen account could not be verified.",
                    color=0xff0000
                )

                # Create profile embed with NEW code
                profile_embed = discord.Embed(
                    description="Add the following text to your Star Citizen bio and click verify:",
                    color=0x2b2d31
                )
                profile_embed.set_thumbnail(url="https://i.ibb.co/60WFJZpv/0rsibrick.png")
                profile_embed.set_image(url="https://i.ibb.co/V0b15HK6/new.gif")

                # Add NEW verification code field
                profile_embed.add_field(
                    name="",
                    value=f"```{new_verification_code}```",
                    inline=False
                )

                # Update this view's verification code and keep the same view instance
                self.verification_code = new_verification_code

                # Edit the current message (not create new one) and stay in same ephemeral message
                try:
                    await interaction.edit_original_response(embeds=[error_embed, profile_embed], view=self)
                except:
                    # Fallback to followup if edit fails
                    await interaction.followup.send(embeds=[error_embed, profile_embed], view=self, ephemeral=True)
                return

            print(f"✅ Verification code found in {self.rsi_handle}'s bio")

            # Step 2: Get fresh profile data to check organization membership
            print(f"🔍 Getting fresh profile data for organization check...")
            profile_data = await sc_verifier.get_profile_data(self.rsi_handle)

            if not profile_data:
                print(f"❌ Could not fetch profile data for {self.rsi_handle}")
                embed = discord.Embed(
                    description="<:0warning:1403284666831736842> The Star Citizen account could not be verified.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)
                return

            # Step 3: Check organization membership if configured
            guild_org_settings = verification_db.get_guild_organization(interaction.guild.id)
            print(f"🏢 Guild org settings: {guild_org_settings}")

            if guild_org_settings and guild_org_settings.get('organization'):
                required_org = guild_org_settings['organization'].lower()
                print(f"🏢 Required organization: {required_org}")

                user_org = None
                if profile_data.get('organization'):
                    user_org = profile_data['organization'].get('name', '').lower()
                    print(f"🏢 User's organization: {user_org}")
                    print(f"🏢 Full org data: {profile_data['organization']}")

                # More flexible organization matching
                org_match = False
                if user_org:
                    # Check if required org is contained in user's org name or vice versa
                    if required_org in user_org or user_org in required_org:
                        org_match = True
                    # Also check organization SID if available
                    user_org_sid = profile_data['organization'].get('sid', '').lower()
                    if user_org_sid and (required_org in user_org_sid or user_org_sid in required_org):
                        org_match = True

                if not org_match:
                    print(f"❌ Organization mismatch. Required: {required_org}, User: {user_org}")
                    embed = discord.Embed(
                        description=f"You must be a member of **{guild_org_settings['organization']}** to verify in this server.\n\nYour current organization: **{profile_data['organization'].get('name', 'None')}**",
                        color=0xff0000
                    )
                    await interaction.followup.send(embed=embed, ephemeral=True)
                    return

                print(f"✅ Organization verification passed: {user_org}")

            # Step 4: Apply verification role and set nickname
            guild = interaction.guild
            member = guild.get_member(interaction.user.id)
            print(f"🎭 Processing role assignment for {member}")

            if member:
                # Get configured verification role
                verification_role_id = verification_db.get_guild_verification_role(guild.id)
                print(f"🎭 Configured verification role ID: {verification_role_id}")

                verified_role = None

                if verification_role_id:
                    verified_role = guild.get_role(verification_role_id)
                    print(f"🎭 Using configured verification role: {verified_role.name if verified_role else 'Role not found with that ID'}")

                # If no role by ID, try to get by name from legacy config
                if not verified_role:
                    verification_role_name = verification_db.get_guild_verification_role_name(guild.id)
                    print(f"🎭 Configured verification role name: {verification_role_name}")
                    if verification_role_name:
                        verified_role = discord.utils.get(guild.roles, name=verification_role_name)
                        print(f"🎭 Using configured verification role by name: {verified_role.name if verified_role else 'Role not found with that name'}")

                # Fallback to default roles if no configured role
                if not verified_role:
                    verified_role = discord.utils.get(guild.roles, name="Verified") or discord.utils.get(guild.roles, name="Member") or discord.utils.get(guild.roles, name="Citizens")
                    print(f"🎭 Using fallback role: {verified_role.name if verified_role else 'No suitable role found'}")

                # Add verification role
                if verified_role:
                    try:
                        if verified_role not in member.roles:
                            await member.add_roles(verified_role, reason=f"Star Citizen verification completed for {self.rsi_handle}")
                            print(f"✅ Added {verified_role.name} role to {member}")
                        else:
                            print(f"ℹ️ {member} already has {verified_role.name} role")
                    except discord.Forbidden:
                        print(f"❌ No permission to add {verified_role.name} role")
                    except Exception as e:
                        print(f"❌ Error adding role: {e}")
                else:
                    print(f"⚠️ No verification role found to assign")

                # Set Discord nickname to RSI handle (check for forced nickname settings)
                print(f"🏷️ STARTING NICKNAME SETTING PROCESS for {member}")
                nickname_settings = verification_db.get_forced_nickname_settings(guild.id)
                print(f"🏷️ Nickname settings: {nickname_settings}")

                # Extract display title and org rank separately for nickname formatting
                display_title = None
                org_rank = None
                print(f"🔍 Debug - Starting display title and org rank extraction")
                print(f"🔍 Debug - profile_data type: {type(profile_data)}")
                print(f"🔍 Debug - profile_data keys: {list(profile_data.keys()) if profile_data else 'None'}")
                
                if profile_data:
                    # Check badge first (most reliable from scraping)
                    if 'badge' in profile_data and profile_data['badge']:
                        display_title = profile_data['badge']
                        print(f"🔍 Debug - Found badge directly: {display_title}")
                    elif 'display_title' in profile_data and profile_data['display_title']:
                        display_title = profile_data['display_title']
                        print(f"🔍 Debug - Found display_title field: {display_title}")
                    elif 'title' in profile_data and profile_data['title']:
                        display_title = profile_data['title']
                        print(f"🔍 Debug - Found title field: {display_title}")
                    
                    # Extract organization rank separately 
                    if 'organization' in profile_data and isinstance(profile_data['organization'], dict):
                        org_rank = profile_data['organization'].get('rank')
                        print(f"🔍 Debug - Found organization rank: {org_rank}")
                        # If no display_title found yet, use org_rank as display_title
                        if not display_title and org_rank:
                            display_title = org_rank
                            print(f"🔍 Debug - Using organization rank as display_title: {display_title}")
                
                print(f"🔍 Debug - Final display_title value: '{display_title}'")
                print(f"🔍 Debug - Final org_rank value: '{org_rank}'")

                try:
                    # Initialize nickname to prevent NameError
                    new_nickname = self.rsi_handle
                    
                    if nickname_settings and nickname_settings.get('enabled'):
                        # Use format from settings
                        nickname_format = nickname_settings.get('format', '{rsi_handle}')
                        
                        # Format nickname with support for both org_rank and display_title
                        format_vars = {
                            'username': member.display_name,
                            'rsi_handle': self.rsi_handle,
                            'display_title': display_title or '',
                            'org_rank': org_rank or ''
                        }
                        
                        # Remove empty variables from format if they don't exist
                        if not display_title and '{display_title}' in nickname_format:
                            # Try with org_rank if display_title is empty
                            if org_rank:
                                format_vars['display_title'] = org_rank
                        
                        new_nickname = nickname_format.format(**format_vars)
                        
                        # Clean up any double separators or trailing separators
                        new_nickname = re.sub(r'\s*\|\s*\|\s*', ' | ', new_nickname)  # Remove double pipes
                        new_nickname = re.sub(r'\s*\|\s*$', '', new_nickname)  # Remove trailing pipe
                        new_nickname = re.sub(r'^\s*\|\s*', '', new_nickname)  # Remove leading pipe
                        
                    else:
                        # Default format: {rsi_handle} | {org_rank} only
                        if org_rank:
                            new_nickname = f"{self.rsi_handle} | {org_rank}"
                        else:
                            new_nickname = f"{self.rsi_handle} | "

                    print(f"🏷️ Attempting to set nickname to: '{new_nickname}'")
                    
                    if member.nick != new_nickname:
                        await member.edit(nick=new_nickname, reason=f"Star Citizen verification: {self.rsi_handle}")
                        print(f"✅ Set nickname to: {new_nickname}")
                    else:
                        print(f"ℹ️ Nickname already set to: {new_nickname}")

                except discord.Forbidden:
                    print(f"❌ No permission to change nickname for {member}")
                except Exception as e:
                    print(f"❌ Error setting nickname: {e}")
                    print(f"❌ Debug - display_title value: {display_title}")
                    print(f"❌ Debug - new_nickname value: {new_nickname if 'new_nickname' in locals() else 'NOT_DEFINED'}")
                    print(f"❌ Debug - profile_data keys: {list(profile_data.keys()) if profile_data else 'None'}")

            # Step 5: Store successful verification with display title
            display_title_for_db = None
            if profile_data:
                # Priority order: badge > display_title > organization rank > title (same as nickname logic)
                if 'badge' in profile_data and profile_data['badge']:
                    display_title_for_db = profile_data['badge']
                elif 'display_title' in profile_data and profile_data['display_title']:
                    display_title_for_db = profile_data['display_title']
                elif 'organization' in profile_data and isinstance(profile_data['organization'], dict):
                    org_rank = profile_data['organization'].get('rank')
                    if org_rank:
                        display_title_for_db = org_rank
                elif 'title' in profile_data and profile_data['title']:
                    display_title_for_db = profile_data['title']
            
            verification_db.complete_verification(interaction.user.id, self.rsi_handle, display_title_for_db)
            print(f"✅ Stored verification completion in database with display title: {display_title_for_db}")

            # Enhanced verification completion with detailed information
            # Prepare display name with UEE Citizen Record number for the success embed
            display_name = profile_data.get('display_name', 'Unknown') if profile_data else 'Unknown'
            citizen_id = profile_data.get('citizen_id', 'N/A') if profile_data else 'N/A'
            formatted_display_name = f"{display_name} (`{citizen_id}`)"

            # Generate custom verification image with RSI profile picture
            custom_image_path = None
            rsi_avatar_url = profile_data.get('avatar_url') if profile_data else None
            if rsi_avatar_url:
                try:
                    from utils.verification_image_generator import VerificationImageGenerator
                    generator = VerificationImageGenerator()
                    custom_image_path = await generator.create_verification_image(
                        rsi_avatar_url, interaction.user.id
                    )
                except Exception as img_error:
                    print(f"Failed to generate custom verification image: {img_error}")

            # Success embed with enhanced styling
            embed = discord.Embed(
                title="✅ Verification Complete!",
                description=f"Successfully verified RSI handle: **{formatted_display_name}**",
                color=0x00ff00
            )
            
            # Add role and nickname information
            role_info = ""
            nickname_info = ""
            
            if verified_role:
                role_info = f"🎖️ **Role Assigned:** {verified_role.mention}\n"
            
            if 'new_nickname' in locals() and new_nickname:
                nickname_info = f"🏷️ **Nickname Updated:** {new_nickname}\n"
            
            embed.add_field(
                name="🎉 Welcome to the Community!",
                value=f"{role_info}{nickname_info}You now have access to verified member features and exclusive channels.",
                inline=False
            )

            # Send lifecycle notification
            try:
                lifecycle_channel_id = 1328948377810894858
                lifecycle_channel = interaction.guild.get_channel(lifecycle_channel_id)
                if lifecycle_channel:
                    lifecycle_embed = discord.Embed(
                        title="✅ User Verified",
                        description=f"{interaction.user.mention} has completed Star Citizen verification",
                        color=0x00ff00
                    )
                    lifecycle_embed.add_field(
                        name="RSI Handle",
                        value=f"**{self.rsi_handle}**",
                        inline=True
                    )
                    lifecycle_embed.add_field(
                        name="User",
                        value=f"{interaction.user.mention}",
                        inline=True
                    )
                    if verified_role:
                        lifecycle_embed.add_field(
                            name="Role Assigned",
                            value=verified_role.mention,
                            inline=True
                        )
                    lifecycle_embed.set_footer(text="CARTEL Verification System")
                    await lifecycle_channel.send(embed=lifecycle_embed)
                    print(f"✅ Sent lifecycle notification for {interaction.user} verification")
            except Exception as e:
                print(f"❌ Error sending lifecycle notification: {e}")

            # Disable buttons
            for item in self.children:
                item.disabled = True

            # Use custom image if generated successfully, otherwise use default
            if custom_image_path and os.path.exists(custom_image_path):
                # Upload the custom image to Discord
                file = discord.File(custom_image_path, filename=f"verification_{interaction.user.id}.png")
                embed.set_image(url=f"attachment://verification_{interaction.user.id}.png")
                await interaction.followup.send(embed=embed, file=file, ephemeral=True)
            else:
                # Fallback to new verification complete image
                embed.set_image(url="https://33e3e064-4992-4213-98a8-d6aebd96e858-00-jiddl6zxwpea.worf.replit.dev/images/verification_complete.png")
                await interaction.followup.send(embed=embed, ephemeral=True)
                
            print(f"✅ Enhanced verification completion sent for {self.rsi_handle} ({interaction.user})")

        except Exception as e:
            print(f"SCBot verification error: {e}")

            # Generate a new verification code for retry (shorter - 5 characters)
            import hashlib
            import random
            unique_string = f"{interaction.user.id}{self.rsi_handle}{random.randint(1000, 9999)}"
            hash_part = hashlib.md5(unique_string.encode()).hexdigest()[:5]  # Only use first 5 characters
            new_verification_code = f"SCVER-{hash_part}"
            self.verification_code = new_verification_code

            # Update the verification attempt in database with new code
            await sc_verifier.store_verification(interaction.user.id, self.rsi_handle, new_verification_code)
            print(f"🔐 Generated new verification code for retry: {new_verification_code}")

            # Create error embed
            error_embed = discord.Embed(
                description="<:0warning:1403284666831736842> The Star Citizen account could not be verified.",
                color=0xff0000
            )

            # Create profile embed with NEW code
            profile_embed = discord.Embed(
                description="Add the following text to your Star Citizen bio and click verify:",
                color=0x2b2d31
            )
            profile_embed.set_thumbnail(url="https://i.ibb.co/60WFJZpv/0rsibrick.png")
            profile_embed.set_image(url="https://i.ibb.co/V0b15HK6/new.gif")

            # Add NEW verification code field
            profile_embed.add_field(
                name="",
                value=f"```{new_verification_code}```",
                inline=False
            )

            # Update this view's verification code and keep the same view instance
            self.verification_code = new_verification_code

            # Edit the current message (not create new one) and stay in same ephemeral message
            try:
                await interaction.edit_original_response(embeds=[error_embed, profile_embed], view=self)
            except:
                # Fallback to followup if edit fails
                await interaction.followup.send(embeds=[error_embed, profile_embed], view=self, ephemeral=True)

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True


load_dotenv()

# Bot setup with all intents needed
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

# Cache Cleanup System
class CacheCleanupSystem:
    """Automatic cache and unused file cleanup system"""
    
    def __init__(self, bot):
        self.bot = bot
        self.cleanup_interval = 3600  # 1 hour in seconds
        self.running = False
        self.cleanup_task = None
        
    async def start_cleanup_system(self):
        """Start the automatic cache cleanup system"""
        if self.running:
            return
            
        self.running = True
        self.cleanup_task = asyncio.create_task(self.cleanup_loop())
        logger.info("🧹 Started automatic cache cleanup system")
        
    async def stop_cleanup_system(self):
        """Stop the cleanup system"""
        self.running = False
        if self.cleanup_task:
            self.cleanup_task.cancel()
            
    async def cleanup_loop(self):
        """Main cleanup loop"""
        import time
        
        while self.running:
            try:
                await asyncio.sleep(self.cleanup_interval)  # Wait 1 hour
                await self.perform_cleanup()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"❌ Cache cleanup error: {e}")
                
    async def perform_cleanup(self):
        """Perform comprehensive cleanup of cache and unused files"""
        import os
        import shutil
        import glob
        from pathlib import Path
        
        try:
            logger.info("🧹 Starting cache cleanup cycle...")
            cleaned_size = 0
            cleaned_files = 0
            
            # Define directories and patterns to clean
            cleanup_targets = [
                # Python cache
                {'path': '__pycache__', 'pattern': '*.pyc', 'recursive': True},
                {'path': 'utils/__pycache__', 'pattern': '*.pyc', 'recursive': True},
                
                # Temporary files
                {'path': '.', 'pattern': '*.tmp', 'recursive': True},
                {'path': '.', 'pattern': '*.temp', 'recursive': True},
                {'path': '.', 'pattern': '*~', 'recursive': True},
                
                # Log files (older than 24 hours)
                {'path': '.', 'pattern': '*.log', 'recursive': True, 'age_hours': 24},
                
                # Map cache (older than 2 hours to allow reuse)
                {'path': 'public/maps', 'pattern': '*.png', 'recursive': True, 'age_hours': 2},
                {'path': 'public/maps', 'pattern': '*.jpg', 'recursive': True, 'age_hours': 2},
                
                # Generated artwork cache (older than 6 hours)
                {'path': '.', 'pattern': 'generated_*.png', 'recursive': True, 'age_hours': 6},
                {'path': '.', 'pattern': 'temp_*.png', 'recursive': True, 'age_hours': 1},
                
                # Database backups (older than 7 days)
                {'path': '.', 'pattern': '*.db.backup*', 'recursive': True, 'age_hours': 168},
                
                # Node modules cache (if exists)
                {'path': 'node_modules/.cache', 'pattern': '*', 'recursive': True},
            ]
            
            current_time = time.time()
            
            for target in cleanup_targets:
                try:
                    base_path = target['path']
                    pattern = target['pattern']
                    age_hours = target.get('age_hours', 0)
                    recursive = target.get('recursive', False)
                    
                    # Skip if directory doesn't exist
                    if not os.path.exists(base_path):
                        continue
                        
                    # Find files matching pattern
                    if recursive:
                        search_pattern = os.path.join(base_path, '**', pattern)
                        files = glob.glob(search_pattern, recursive=True)
                    else:
                        search_pattern = os.path.join(base_path, pattern)
                        files = glob.glob(search_pattern)
                    
                    for file_path in files:
                        try:
                            # Check if file exists and get stats
                            if not os.path.exists(file_path):
                                continue
                                
                            file_stat = os.stat(file_path)
                            file_age = (current_time - file_stat.st_mtime) / 3600  # Hours
                            file_size = file_stat.st_size
                            
                            # Check age requirement
                            if age_hours > 0 and file_age < age_hours:
                                continue
                                
                            # Remove file or directory
                            if os.path.isfile(file_path):
                                os.remove(file_path)
                                cleaned_size += file_size
                                cleaned_files += 1
                            elif os.path.isdir(file_path):
                                shutil.rmtree(file_path)
                                cleaned_files += 1
                                
                        except Exception as e:
                            # Continue with other files if one fails
                            logger.debug(f"❌ Could not clean {file_path}: {e}")
                            continue
                            
                except Exception as e:
                    logger.debug(f"❌ Error cleaning {target}: {e}")
                    continue
            
            # Clean empty directories
            empty_dirs_cleaned = await self.clean_empty_directories()
            
            # Convert cleaned size to human readable format
            if cleaned_size >= 1024 * 1024:
                size_str = f"{cleaned_size / (1024 * 1024):.2f} MB"
            elif cleaned_size >= 1024:
                size_str = f"{cleaned_size / 1024:.2f} KB"
            else:
                size_str = f"{cleaned_size} bytes"
                
            logger.info(f"🧹 Cache cleanup completed: {cleaned_files} files, {size_str}, {empty_dirs_cleaned} empty dirs")
            
        except Exception as e:
            logger.error(f"❌ Cache cleanup failed: {e}")
            
    async def clean_empty_directories(self):
        """Remove empty directories"""
        import os
        
        empty_dirs_cleaned = 0
        
        try:
            # Common directories that can become empty
            check_dirs = [
                'public/maps',
                '__pycache__',
                'utils/__pycache__',
                '.cache',
                'temp'
            ]
            
            for dir_path in check_dirs:
                if os.path.exists(dir_path) and os.path.isdir(dir_path):
                    try:
                        # Check if directory is empty
                        if not os.listdir(dir_path):
                            os.rmdir(dir_path)
                            empty_dirs_cleaned += 1
                    except Exception:
                        # Directory not empty or can't be removed, skip
                        continue
                        
        except Exception as e:
            logger.debug(f"❌ Error cleaning empty directories: {e}")
            
        return empty_dirs_cleaned

bot = commands.Bot(command_prefix='!', intents=intents)

# Initialize all systems
sc_verifier = WorkingSCVerifier()
verification_db = VerificationDatabase()
# LOOTBOX SYSTEM MOVED TO ISOLATED BOT - DO NOT RE-ADD
star_citizen_wiki = StarCitizenWikiAPI()

# Initialize database connection manager
db_manager = DatabaseManager()

# Initialize Enhanced Star Citizen Tracker
# Enhanced Star Citizen Updates will be initialized when bot is ready

# Initialize Animation Theme Commands
theme_commands = AnimationThemeCommands(bot)

# Welcome DM system for new members
@bot.event
async def on_member_join(member):
    """Send warning DM to new members about ban-on-leave policy"""
    print(f"🔍 DEBUG: Member join event triggered for {member.display_name} ({member.id}) in guild {member.guild.id}")
    
    try:
        # Check if this is the target guild
        if member.guild.id != 872042429472178208:  # CARTEL guild ID
            print(f"🔍 DEBUG: Wrong guild {member.guild.id}, ignoring")
            return
            
        # Don't DM bots
        if member.bot:
            print(f"🔍 DEBUG: User is a bot, ignoring")
            return
            
        print(f"👋 New member joined: {member.display_name} ({member.id}) - sending welcome DM")
        
        # Get server info for the DM
        guild = member.guild
        server_icon = guild.icon.url if guild.icon else None
        server_banner = guild.banner.url if guild.banner else None
        
        # Create warning embed
        embed = discord.Embed(
            title="⚠️ IMPORTANT: CARTEL Server Policy",
            description="**PERMANENT BAN WARNING**\n\nWelcome to CARTEL! Please read this important policy carefully:",
            color=0xff4444,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(
            name="🚫 Ban-on-Leave Policy",
            value="**If you leave this server at any time, you will be PERMANENTLY BANNED with NO RECOURSE.**\n\n• This ban will NOT be lifted or overturned\n• There are NO exceptions to this policy\n• Leaving = Immediate permanent ban",
            inline=False
        )
        
        embed.add_field(
            name="📋 Appeals Process",
            value="If you believe you were banned unfairly, you may submit an appeal at:\n[appeal.gg/cartel](https://appeal.gg/cartel)\n\n*Note: Ban-on-leave violations are not eligible for appeal*",
            inline=False
        )
        
        embed.add_field(
            name="🎫 Need Help?",
            value="Use the button below to open a support ticket if you have questions about server rules or policies.",
            inline=False
        )
        
        # Set server icon as thumbnail
        if server_icon:
            embed.set_thumbnail(url=server_icon)
            
        # Set server banner as large image
        if server_banner:
            embed.set_image(url=server_banner)
            
        embed.set_footer(text="CARTEL • This is an automated message")
        
        # Create button view for opening ticket
        class WelcomeDMView(discord.ui.View):
            def __init__(self):
                super().__init__(timeout=None)
                
                # Add button that links to ticket channel
                ticket_button = discord.ui.Button(
                    label="🎫 Open Support Ticket",
                    style=discord.ButtonStyle.link,
                    url="https://discord.com/channels/872042429472178208/1361274301654761623"
                )
                self.add_item(ticket_button)
        
        # Try to send DM
        try:
            await member.send(embed=embed, view=WelcomeDMView())
            print(f"✅ Successfully sent welcome DM to {member.display_name} ({member.id})")
            
            # Log successful DM to lifecycle channel
            lifecycle_channel_id = 1399938759876808869  # Council decrees channel
            lifecycle_channel = bot.get_channel(lifecycle_channel_id)
            if lifecycle_channel:
                log_embed = discord.Embed(
                    title="👋 Welcome DM Sent",
                    description=f"**User:** {member.display_name} (`{member.id}`)\n**Action:** Sent ban-on-leave warning DM",
                    color=0x00ff00,
                    timestamp=datetime.now(timezone.utc)
                )
                log_embed.set_footer(text="Welcome DM System")
                await lifecycle_channel.send(embed=log_embed)
                
        except discord.Forbidden:
            print(f"❌ Cannot send DM to {member.display_name} ({member.id}) - DMs disabled")
            
            # Log failed DM to lifecycle channel
            lifecycle_channel_id = 1399938759876808869
            lifecycle_channel = bot.get_channel(lifecycle_channel_id)
            if lifecycle_channel:
                log_embed = discord.Embed(
                    title="⚠️ Welcome DM Failed",
                    description=f"**User:** {member.display_name} (`{member.id}`)\n**Reason:** User has DMs disabled\n**Status:** User NOT warned about ban policy",
                    color=0xffaa00,
                    timestamp=datetime.now(timezone.utc)
                )
                log_embed.set_footer(text="Welcome DM System")
                await lifecycle_channel.send(embed=log_embed)
                
    except Exception as e:
        print(f"❌ Error in welcome DM system: {e}")

# Ban-on-leave system event handler
@bot.event
async def on_member_remove(member):
    """Ban users when they leave the server to prevent re-entry"""
    print(f"🔍 DEBUG: Member remove event triggered for {member.display_name} ({member.id}) in guild {member.guild.id}")
    
    try:
        # Check if this is the target guild for ban-on-leave
        if member.guild.id != 872042429472178208:  # CARTEL guild ID
            print(f"🔍 DEBUG: Wrong guild {member.guild.id}, ignoring")
            return
            
        # Don't ban bots
        if member.bot:
            print(f"🔍 DEBUG: User is a bot, ignoring")
            return
            
        print(f"🚫 Member left: {member.display_name} ({member.id}) - initiating ban")
        
        # Save the user ID to database for tracking
        try:
            with db_manager.get_cursor() as (cursor, conn):
                cursor.execute("""
                    INSERT INTO banned_leavers (user_id, username, left_at, guild_id) 
                    VALUES (%s, %s, %s, %s) 
                    ON CONFLICT (user_id, guild_id) DO UPDATE SET 
                        username = %s, left_at = %s
                """, (member.id, str(member), datetime.now(timezone.utc), member.guild.id, str(member), datetime.now(timezone.utc)))
        except Exception as e:
            print(f"❌ Failed to save ban record to database: {e}")
        
        # Delete all messages from this user across all channels first
        deleted_messages = 0
        print(f"🧹 Starting message cleanup for {member.display_name} ({member.id})")
        try:
            channel_count = len([c for c in member.guild.channels if isinstance(c, discord.TextChannel)])
            print(f"🧹 Processing {channel_count} text channels for message cleanup")
            
            # Add timeout for message cleanup to prevent hanging
            async def cleanup_with_timeout():
                for channel in member.guild.channels:
                    if isinstance(channel, discord.TextChannel):
                        try:
                            # Use purge to delete messages from this specific user
                            def is_user_message(message):
                                return message.author.id == member.id
                            
                            # Limit message purge to prevent rate limiting (last 100 messages only)
                            deleted = await channel.purge(limit=100, check=is_user_message, bulk=True)
                            deleted_messages += len(deleted)
                            
                            if len(deleted) > 0:
                                print(f"🗑️ Deleted {len(deleted)} messages from {channel.name}")
                            
                            # Small delay to prevent rate limiting
                            await asyncio.sleep(0.1)
                        except discord.Forbidden:
                            print(f"⚠️ No permission to delete messages in {channel.name}")
                        except discord.HTTPException as e:
                            print(f"⚠️ HTTP error deleting messages in {channel.name}: {e}")
                        except Exception as e:
                            print(f"⚠️ Error deleting messages in {channel.name}: {e}")
                return deleted_messages
            
            # Run cleanup with 30 second timeout
            try:
                deleted_messages = await asyncio.wait_for(cleanup_with_timeout(), timeout=30.0)
            except asyncio.TimeoutError:
                print("⚠️ Message cleanup timed out after 30 seconds, proceeding with ban")
        except Exception as e:
            print(f"❌ Error during message cleanup: {e}")
        
        print(f"🗑️ Total messages deleted: {deleted_messages}")
        
        # Attempt to ban the user (using delete_message_seconds instead of deprecated delete_message_days)
        ban_reason = f"Automated ban: User left server - {member.display_name} ({member.id})"
        print(f"🔨 Attempting to ban {member.display_name} ({member.id}) with reason: {ban_reason}")
        
        try:
            await member.guild.ban(discord.Object(id=member.id), reason=ban_reason, delete_message_seconds=0)
            print(f"✅ Successfully banned {member.display_name} ({member.id}) for leaving and deleted {deleted_messages} messages")
        except discord.Forbidden as e:
            print(f"❌ PERMISSION ERROR: Cannot ban {member.display_name} ({member.id}) - Missing ban permissions: {e}")
        except discord.NotFound as e:
            print(f"❌ USER NOT FOUND: Cannot ban {member.display_name} ({member.id}) - User not found: {e}")
        except discord.HTTPException as e:
            print(f"❌ DISCORD API ERROR: Failed to ban {member.display_name} ({member.id}) - HTTP error: {e}")
        except Exception as e:
            print(f"❌ UNEXPECTED ERROR: Failed to ban {member.display_name} ({member.id}) - General error: {e}")
        
        # Send notification to lifecycle channel
        try:
            lifecycle_channel_id = 1399938759876808869  # Council decrees channel
            lifecycle_channel = bot.get_channel(lifecycle_channel_id)
            if lifecycle_channel:
                embed = discord.Embed(
                    title="🚫 Auto-Ban: Member Left Server",
                    description=f"**User:** {member.display_name} (`{member.id}`)\n**Action:** Banned for leaving server",
                    color=0xff4444,
                    timestamp=datetime.now(timezone.utc)
                )
                embed.set_footer(text="Ban-on-Leave System")
                await lifecycle_channel.send(embed=embed)
        except Exception as e:
            print(f"❌ Failed to send ban notification: {e}")
            
    except discord.Forbidden:
        print(f"❌ Missing permissions to ban {member.display_name} ({member.id})")
    except discord.HTTPException as e:
        print(f"❌ Failed to ban {member.display_name} ({member.id}): {e}")
    except Exception as e:
        print(f"❌ Error in ban-on-leave system: {e}")

# Channel reposter message handler
@bot.event
async def on_message(message):
    """Handle message events for channel reposter and other features"""
    # Skip processing commands
    if message.content.startswith(bot.command_prefix):
        await bot.process_commands(message)
        return
    
    # Handle channel reposter functionality
    if channel_reposter:
        try:
            await channel_reposter.handle_message(message)
        except Exception as e:
            print(f"❌ Error in channel reposter: {e}")
    
    # Process other message-based features here if needed
    await bot.process_commands(message)

@bot.event
async def on_ready():
    print(f'{bot.user} has connected to Discord!')
    print(f'Bot is in {len(bot.guilds)} guilds')

    # Setup centralized error logging
    try:
        setup_error_logger(bot)
        await log_workflow_start("Main Discord Bot", {
            "Guilds": len(bot.guilds),
            "User": str(bot.user),
            "Status": "Connected successfully"
        })
    except Exception as e:
        print(f"❌ Failed to setup error logging: {e}")

    # Set custom status and DND (red) status
    try:
        activity = discord.CustomActivity(name="discord.gg/cartel")
        await bot.change_presence(
            status=discord.Status.dnd,  # DND = red status
            activity=activity
        )
        print("✅ Set bot status to DND with 'discord.gg/cartel'")
    except Exception as e:
        print(f"❌ Failed to set bot status: {e}")

    # Add persistent views for buttons
    bot.add_view(SCBotVerificationView())
    bot.add_view(GiveawayView())
    print("✅ Added persistent SCBot verification view")
    print("✅ Added persistent giveaway view")

    # Sync commands - FORCE SYNC to fix all command registration issues
    try:
        print("🔄 Starting command synchronization...")
        synced = await bot.tree.sync()
        print(f"✅ Successfully synced {len(synced)} commands globally:")
        for cmd in synced:
            print(f"  📋 {cmd.name}: {cmd.description}")
        
        # Also sync to the main guild for immediate availability
        guild_id = 872042429472178208  # CARTEL guild
        guild = bot.get_guild(guild_id)
        if guild:
            guild_synced = await bot.tree.sync(guild=guild)
            print(f"✅ Also synced {len(guild_synced)} commands to main guild")
            
    except Exception as e:
        print(f"❌ Failed to sync commands: {e}")
        import traceback
        traceback.print_exc()
    print("✅ Command synchronization completed")

    # Initialize and start splash rotator
    try:
        bot.splash_rotator = ServerSplashRotator(bot)
        await bot.splash_rotator.start_rotation_system()
        print("✅ Started server splash rotation system")
    except Exception as e:
        print(f"❌ Failed to start splash rotator: {e}")

    # Initialize and start cache cleanup system
    try:
        bot.cache_cleanup = CacheCleanupSystem(bot)
        await bot.cache_cleanup.start_cleanup_system()
        print("🧹 Started automatic cache cleanup system")
    except Exception as e:
        print(f"❌ Failed to start cache cleanup: {e}")

    # Start RSI Pledge Store scraper
    try:
        asyncio.create_task(rsi_pledge_scraper.start_continuous_scraping())
        print("🚀 Started RSI Pledge Store scraper")
    except Exception as e:
        print(f"❌ Failed to start pledge scraper: {e}")

    # Connect Enhanced Star Citizen Tracker to main bot
    try:
        # Initialize Enhanced Star Citizen Updates
        global enhanced_sc_updates
        enhanced_sc_updates = EnhancedSCUpdates(bot)
        print("✅ Connected Enhanced Star Citizen Tracker to main bot")
        print("🚀 Star Citizen Wiki API integration enabled for ship/CCU/version tracking")

        # Start Star Citizen monitoring tasks
        async def start_sc_monitoring():
            """Start all Star Citizen monitoring tasks"""
            await asyncio.sleep(10)  # Wait for bot to fully start
            print("🚀 Starting Star Citizen monitoring tasks...")

            # Start monitoring loops
            # Star Citizen monitoring will be handled by separate workflow
            print("✅ Star Citizen ship/CCU/version monitoring active")

        # Schedule monitoring to start after bot connects
        asyncio.create_task(start_sc_monitoring())
        
        # Events monitoring disabled per user request
        # asyncio.create_task(start_sc_events_monitoring())
        
        # Auto-update SCBot panel with YouTube video
        # Auto-update disabled per user request
        # asyncio.create_task(auto_update_scbot_panel())

        # Send latest Star Citizen updates immediately
        print("✅ Enhanced Star Citizen Updates initialized")

    except Exception as e:
        print(f"❌ Failed to connect Star Citizen tracker: {e}")

    # Initialize WoW Updates Tracker
    try:
        global wow_updates_tracker
        wow_updates_tracker = WoWUpdatesTracker(bot)
        
        # Start WoW monitoring
        async def start_wow_monitoring():
            """Start WoW updates monitoring"""
            await asyncio.sleep(15)  # Wait for bot to fully start
            print("🏰 Starting World of Warcraft updates monitoring...")
            await wow_updates_tracker.start_monitoring()
        
        # Schedule WoW monitoring to start after bot connects
        asyncio.create_task(start_wow_monitoring())
        
        print("✅ WoW Updates Tracker initialized")
    except Exception as e:
        print(f"❌ Failed to initialize WoW updates tracker: {e}")

    # Initialize Channel Follower Reposter
    try:
        global channel_reposter
        channel_reposter = ChannelFollowerReposter(bot)
        channel_reposter.load_monitoring_configs()
        print("✅ Channel Follower Reposter initialized")
    except Exception as e:
        print(f"❌ Failed to initialize channel reposter: {e}")

    # Force update SCBot panel with new image
    try:
        async def update_scbot_panel():
            """Update SCBot panel with new image after bot starts"""
            await asyncio.sleep(20)  # Wait for bot to fully connect
            print("🎯 Updating SCBot panel with new image...")
            await force_update_scbot_panel()
        
        # Schedule SCBot panel update
        asyncio.create_task(update_scbot_panel())
        print("✅ SCBot panel update scheduled")
    except Exception as e:
        print(f"❌ Failed to schedule SCBot panel update: {e}")

# Basic ping command
@bot.tree.command(name="ping", description="Check if the bot is responsive")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Pong! Bot is working.")

# Force splash rotation command (admin only)
@bot.tree.command(name="force_splash", description="Force a server splash rotation immediately (Admin only)")
async def force_splash_rotation(interaction: discord.Interaction):
    # Check if user has administrator permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ This command requires administrator permissions.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        if hasattr(bot, 'splash_rotator'):
            await bot.splash_rotator.perform_rotation()
            await interaction.followup.send("✅ Splash rotation completed successfully!")
        else:
            await interaction.followup.send("❌ Splash rotator not initialized.")
    except Exception as e:
        logger.error(f"❌ Error in force splash rotation: {e}")
        await interaction.followup.send(f"❌ Error during rotation: {str(e)}")

# Star Citizen updates command (admin only)
@bot.tree.command(name="send_sc_updates", description="Send latest Star Citizen updates from Wiki API (Admin only)")
async def send_sc_updates(interaction: discord.Interaction):
    """Send latest Star Citizen updates from Wiki API"""
    # Check if user has administrator permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ This command requires administrator permissions.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        if enhanced_sc_updates:
            await enhanced_sc_updates.send_comprehensive_updates()
            await interaction.followup.send("✅ Comprehensive Star Citizen updates sent to updates channel!")
        else:
            await interaction.followup.send("❌ Star Citizen updates system not initialized")
    except Exception as e:
        logger.error(f"❌ Error sending SC updates: {e}")
        await interaction.followup.send(f"❌ Error sending updates: {str(e)}")

# Refresh display titles command (admin only)
@bot.tree.command(name="refresh_display_titles", description="Refresh display titles for all verified users (Admin only)")
async def refresh_display_titles(interaction: discord.Interaction):
    """Refresh display titles for all verified users"""
    # Check if user has administrator permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ This command requires administrator permissions.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        # Get all verified users from database
        import psycopg2
        database_url = os.environ.get('DATABASE_URL')
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        
        cur.execute("SELECT user_id, rsi_handle FROM sc_verifications WHERE verified = true")
        verified_users = cur.fetchall()
        conn.close()
        
        if not verified_users:
            await interaction.followup.send("ℹ️ No verified users found in database.")
            return
        
        refreshed_count = 0
        updated_nicknames = []
        
        for user_id, rsi_handle in verified_users:
            try:
                # Get fresh profile data
                profile_data = await sc_verifier.get_profile_data(rsi_handle)
                
                if profile_data:
                    # Extract display title
                    display_title = (profile_data.get('display_title') or 
                                   profile_data.get('title') or 
                                   profile_data.get('badge'))
                    
                    if display_title:
                        # Update database with new display title
                        conn = psycopg2.connect(database_url)
                        cur = conn.cursor()
                        cur.execute("""
                            UPDATE sc_verifications 
                            SET display_title = %s 
                            WHERE user_id = %s
                        """, (display_title, user_id))
                        conn.commit()
                        conn.close()
                        
                        # Update Discord nickname
                        member = interaction.guild.get_member(user_id)
                        if member:
                            new_nickname = f"{rsi_handle} | {display_title}"
                            try:
                                await member.edit(nick=new_nickname)
                                updated_nicknames.append(f"{rsi_handle} → {display_title}")
                            except:
                                pass  # Skip if permission issues
                        
                        refreshed_count += 1
                        
            except Exception as e:
                logger.error(f"Error refreshing display title for {rsi_handle}: {e}")
                
        result_msg = f"✅ Refreshed display titles for {refreshed_count} users"
        if updated_nicknames:
            result_msg += f"\n\n**Updated nicknames:**\n" + "\n".join(updated_nicknames[:10])
            if len(updated_nicknames) > 10:
                result_msg += f"\n... and {len(updated_nicknames) - 10} more"
                
        await interaction.followup.send(result_msg)
        
    except Exception as e:
        logger.error(f"❌ Error refreshing display titles: {e}")
        await interaction.followup.send(f"❌ Error refreshing display titles: {str(e)}")



# Star Citizen verification command
@bot.tree.command(name="verify", description="Verify your Star Citizen account")
@app_commands.describe(rsi_handle="Your RSI handle (username)")
async def verify_sc(interaction: discord.Interaction, rsi_handle: str):
    """Star Citizen verification with working buttons"""
    await interaction.response.defer()

    try:
        # Clean up handle
        rsi_handle = rsi_handle.strip()

        # Validate RSI handle exists
        is_valid = await sc_verifier.validate_rsi_handle(rsi_handle)
        if not is_valid:
            embed = discord.Embed(
                title="❌ Invalid RSI Handle",
                description=f"The RSI handle `{rsi_handle}` was not found. Please check spelling and try again.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return

        # Generate verification code
        verification_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

        # Store verification attempt
        verification_db.store_verification(interaction.user.id, rsi_handle, verification_code)

        # Create verification embed
        embed = discord.Embed(
            title="🚀 Star Citizen Verification",
            description=f"**RSI Handle:** {rsi_handle}\n\n**Step 1:** Add this verification code to your Star Citizen bio:\n```{verification_code}```\n\n**Step 2:** Click the button below to complete verification.",
            color=0x00bfff
        )
        embed.add_field(
            name="📍 Where to add the code:",
            value="Go to your [RSI Profile](https://robertsspaceindustries.com/account/settings) → Edit Profile → Add the code to your Bio section",
            inline=False
        )

        # Create working verification view
        view = WorkingVerificationView(rsi_handle, verification_code, interaction.user.id)

        await interaction.followup.send(embed=embed, view=view)

    except Exception as e:
        print(f"Verification error: {e}")
        await interaction.followup.send(f"❌ Verification system error: {str(e)}", ephemeral=True)

# Remove duplicate - using the one below

# Remove duplicate theme command - using add-animation-theme below

# Working Verification View with proper error handling
class WorkingVerificationView(EnhancedView):
    def __init__(self, rsi_handle: str, verification_code: str, user_id: int):
        super().__init__(timeout=600)  # 10 minute timeout
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
        self.user_id = user_id

    @discord.ui.button(label="Complete Verification", style=discord.ButtonStyle.green, emoji="✅")
    @safe_button_interaction
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Only allow the original user to verify
        if interaction.user.id != self.user_id:
            await safe_send_response(interaction, "❌ This verification is not for you.", ephemeral=True)
            return

        try:
            # Check if verification code is in RSI profile
            code_found = await sc_verifier.check_verification_code(self.rsi_handle, self.verification_code)

            if code_found:
                # Get profile data to extract display name and avatar
                profile_data = await sc_verifier.get_profile_data(self.rsi_handle)
                
                # Prepare display name with UEE Citizen Record number for the success embed
                display_name = profile_data.get('display_name', 'Unknown') if profile_data else 'Unknown'
                citizen_id = profile_data.get('citizen_id', 'N/A') if profile_data else 'N/A'
                formatted_display_name = f"{display_name} (`{citizen_id}`)"

                # Generate custom verification image with RSI profile picture
                custom_image_path = None
                rsi_avatar_url = profile_data.get('avatar_url') if profile_data else None
                if rsi_avatar_url:
                    try:
                        from utils.verification_image_generator import VerificationImageGenerator
                        generator = VerificationImageGenerator()
                        custom_image_path = await generator.create_verification_image(
                            rsi_avatar_url, interaction.user.id
                        )
                    except Exception as img_error:
                        print(f"Failed to generate custom verification image: {img_error}")

                # Success embed with custom styling
                embed = discord.Embed(
                    title="✅ Verification Complete!",
                    description=f"Successfully verified RSI handle: **{formatted_display_name}**",
                    color=0x00ff00
                )
                
                # Add role information if role was assigned
                role_info = ""
                nickname_info = ""
                
                # Complete verification in database first
                from utils.working_sc_verification import VerificationDatabase
                db = VerificationDatabase()
                display_title = profile_data.get('display_title') if profile_data else None
                verification_success = db.complete_verification(self.user_id, self.rsi_handle, display_title)
                
                if not verification_success:
                    await interaction.followup.send("❌ Database error during verification.", ephemeral=True)
                    return

                # Add verified role if it exists
                if interaction.guild:
                    # Get the configured verification role for this guild
                    verification_role_id = db.get_guild_verification_role(interaction.guild.id)
                    verification_role = None
                    if verification_role_id:
                        verification_role = interaction.guild.get_role(verification_role_id)
                    
                    member = interaction.guild.get_member(interaction.user.id)
                    if verification_role and member and verification_role not in member.roles:
                        try:
                            await member.add_roles(verification_role)
                            role_info = f"🎖️ **Role Assigned:** {verification_role.mention}\n"
                        except discord.Forbidden:
                            pass  # Ignore permission errors
                    
                    # Update nickname with display title if available
                    if member:
                        try:
                            display_title = profile_data.get('display_title') if profile_data else None
                            if display_title:
                                new_nickname = f"{self.rsi_handle} | {display_title}"
                                nickname_info = f"🏷️ **Nickname Updated:** {new_nickname}\n"
                            else:
                                new_nickname = self.rsi_handle
                                nickname_info = f"🏷️ **Nickname Updated:** {new_nickname}\n"
                            await member.edit(nick=new_nickname)
                        except discord.Forbidden:
                            pass  # Ignore if can't change nickname
                
                embed.add_field(
                    name="🎉 Welcome to the Community!",
                    value=f"{role_info}{nickname_info}You now have access to verified member features and exclusive channels.",
                    inline=False
                )
                
                # Disable the button
                for item in self.children:
                    if isinstance(item, discord.ui.Button):
                        item.disabled = True
                        item.label = "Verified ✅"

                # Send lifecycle notification
                try:
                    lifecycle_channel_id = 1328948377810894858
                    lifecycle_channel = interaction.guild.get_channel(lifecycle_channel_id)
                    if lifecycle_channel:
                        lifecycle_embed = discord.Embed(
                            title="✅ User Verified",
                            description=f"{interaction.user.mention} has completed Star Citizen verification",
                            color=0x00ff00
                        )
                        lifecycle_embed.add_field(
                            name="RSI Handle",
                            value=f"**{self.rsi_handle}**",
                            inline=True
                        )
                        lifecycle_embed.add_field(
                            name="User",
                            value=f"{interaction.user.mention}",
                            inline=True
                        )
                        if verification_role:
                            lifecycle_embed.add_field(
                                name="Role Assigned",
                                value=verification_role.mention,
                                inline=True
                            )
                        lifecycle_embed.set_footer(text="CARTEL Verification System")
                        await lifecycle_channel.send(embed=lifecycle_embed)
                        print(f"✅ Sent lifecycle notification for {interaction.user} verification")
                except Exception as e:
                    print(f"❌ Error sending lifecycle notification: {e}")

                # Use custom image if generated successfully, otherwise use default
                if custom_image_path and os.path.exists(custom_image_path):
                    # Upload the custom image to Discord
                    file = discord.File(custom_image_path, filename=f"verification_{interaction.user.id}.png")
                    embed.set_image(url=f"attachment://verification_{interaction.user.id}.png")
                    await interaction.followup.send(embed=embed, file=file)
                else:
                    # Fallback to new verification complete image
                    embed.set_image(url="https://33e3e064-4992-4213-98a8-d6aebd96e858-00-jiddl6zxwpea.worf.replit.dev/images/verification_complete.png")
                    await interaction.followup.send(embed=embed)
                
                await interaction.edit_original_response(view=self)
                db.close()

            else:
                # Code not found
                embed = discord.Embed(
                    title="❌ Verification Code Not Found",
                    description=f"The verification code `{self.verification_code}` was not found in your RSI profile bio.\n\n**Please ensure:**\n• You added the code to your profile bio\n• You saved your profile changes\n• Wait a few minutes for changes to take effect",
                    color=0xff0000
                )
                embed.add_field(
                    name="Need help?",
                    value="Make sure you're editing the correct profile at: https://robertsspaceindustries.com/account/settings",
                    inline=False
                )

                await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            print(f"Verification button error: {e}")
            await interaction.followup.send(f"❌ Verification error: {str(e)}", ephemeral=True)

    async def on_timeout(self):
        # Disable all buttons when timeout
        for item in self.children:
            if isinstance(item, discord.ui.Button):
                item.disabled = True


class VerificationStepView(EnhancedView):
    def __init__(self, handle: str, verification_code: str, user_id: int):
        super().__init__(timeout=300)  # 5 minutes
        self.handle = handle
        self.verification_code = verification_code
        self.user_id = user_id

    @discord.ui.button(label="Verify", style=discord.ButtonStyle.primary, emoji="<:0btn:1403283903648764001>")
    @safe_button_interaction
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            from utils.working_sc_verification import WorkingSCVerifier

            verifier = WorkingSCVerifier()

            # Check if verification code is in the profile bio
            if await verifier.check_verification_code(self.handle, self.verification_code):
                # Get profile data for confirmation
                profile_data = await verifier.get_profile_data(self.handle)

                # Show profile confirmation like SCBot
                confirm_embed = discord.Embed(
                    title="Do you want to link to this Star Citizen account?",
                    color=0xFFD700
                )

                # Add profile info
                profile_info = f"**Handle name** {self.handle}\n"
                if profile_data and profile_data.get('enlisted'):
                    profile_info += f"**Enlisted** {profile_data['enlisted']}\n"

                confirm_embed.add_field(
                    name="Profile Information",
                    value=profile_info,
                    inline=False
                )

                # Add profile confirmation buttons
                confirm_view = ProfileConfirmationView(self.handle, self.verification_code, self.user_id)
                await interaction.followup.send(embed=confirm_embed, view=confirm_view, ephemeral=True)

            else:
                embed = discord.Embed(
                    title="❌ Verification Code Not Found",
                    description=f"The verification code was not found in your RSI profile bio.\n\nMake sure you added:\n`{self.verification_code}`\n\n to your Star Citizen profile bio and try again.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)

            await verifier.close()

        except Exception as e:
            embed = discord.Embed(
                title="❌ Verification Error",
                description="An error occurred during verification. Please try again.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            print(f"Verification error: {e}")

class ProfileConfirmationView(EnhancedView):
    def __init__(self, handle: str, verification_code: str, user_id: int):
        super().__init__(timeout=300)
        self.handle = handle
        self.verification_code = verification_code
        self.user_id = user_id

    @discord.ui.button(label="Yes", style=discord.ButtonStyle.success)
    @safe_button_interaction
    async def yes_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            # Complete the verification process using the correct database method
            from utils.working_sc_verification import VerificationDatabase

            db = VerificationDatabase()
            
            # Get the verification role for this guild
            verification_role_id = db.get_guild_verification_role(interaction.guild.id)
            verification_role = None
            if verification_role_id:
                verification_role = interaction.guild.get_role(verification_role_id)
                print(f"🎖️ Found verification role: {verification_role}")
            else:
                print(f"⚠️ No verification role configured for guild {interaction.guild.id}")
            
            if db.complete_verification(self.user_id, self.handle):
                # Get profile data for enhanced completion
                from utils.working_sc_verification import WorkingSCVerifier
                verifier = WorkingSCVerifier()
                profile_data = await verifier.get_profile_data(self.handle)
                
                # Prepare display name with UEE Citizen Record number for the success embed
                display_name = profile_data.get('display_name', 'Unknown') if profile_data else 'Unknown'
                citizen_id = profile_data.get('citizen_id', 'N/A') if profile_data else 'N/A'
                formatted_display_name = f"{display_name} (`{citizen_id}`)"

                # Generate custom verification image with RSI profile picture
                custom_image_path = None
                rsi_avatar_url = profile_data.get('avatar_url') if profile_data else None
                if rsi_avatar_url:
                    try:
                        from utils.verification_image_generator import VerificationImageGenerator
                        generator = VerificationImageGenerator()
                        custom_image_path = await generator.create_verification_image(
                            rsi_avatar_url, interaction.user.id
                        )
                    except Exception as img_error:
                        print(f"Failed to generate custom verification image: {img_error}")

                # Handle role assignment and build role info
                role_info = ""
                nickname_info = ""
                
                try:
                    member = interaction.guild.get_member(self.user_id)
                    if member and verification_role:
                        await member.add_roles(verification_role)
                        print(f"✅ Added verification role to {member}")
                        role_info = f"🎖️ **Role Assigned:** {verification_role.mention}\n"
                        
                        # Set nickname with display title if available
                        try:
                            if interaction.guild.me.guild_permissions.manage_nicknames:
                                display_title = profile_data.get('display_title') if profile_data else None
                                if display_title:
                                    new_nickname = f"{self.handle} | {display_title}"
                                    nickname_info = f"🏷️ **Nickname Updated:** {new_nickname}\n"
                                else:
                                    new_nickname = self.handle
                                    nickname_info = f"🏷️ **Nickname Updated:** {new_nickname}\n"
                                await member.edit(nick=new_nickname)
                                print(f"✅ Set nickname to: {new_nickname}")
                            else:
                                print(f"❌ Bot lacks 'Manage Nicknames' permission")
                        except Exception as nick_error:
                            print(f"❌ Failed to set nickname: {nick_error}")
                            
                except Exception as role_error:
                    print(f"❌ Failed to add role: {role_error}")
                
                # Enhanced success message
                embed = discord.Embed(
                    title="✅ Verification Complete!",
                    description=f"Successfully verified RSI handle: **{formatted_display_name}**",
                    color=0x00ff00
                )
                
                embed.add_field(
                    name="🎉 Welcome to the Community!",
                    value=f"{role_info}{nickname_info}You now have access to verified member features and exclusive channels.",
                    inline=False
                )
                
                # Send lifecycle notification
                try:
                    lifecycle_channel_id = 1328948377810894858
                    lifecycle_channel = interaction.guild.get_channel(lifecycle_channel_id)
                    if lifecycle_channel:
                        lifecycle_embed = discord.Embed(
                            title="✅ User Verified",
                            description=f"{interaction.user.mention} has completed Star Citizen verification",
                            color=0x00ff00
                        )
                        lifecycle_embed.add_field(
                            name="RSI Handle",
                            value=f"**{self.handle}**",
                            inline=True
                        )
                        lifecycle_embed.add_field(
                            name="User",
                            value=f"{interaction.user.mention}",
                            inline=True
                        )
                        if verification_role:
                            lifecycle_embed.add_field(
                                name="Role Assigned",
                                value=verification_role.mention,
                                inline=True
                            )
                        lifecycle_embed.set_footer(text="CARTEL Verification System")
                        await lifecycle_channel.send(embed=lifecycle_embed)
                        print(f"✅ Sent lifecycle notification for {interaction.user} verification")
                except Exception as e:
                    print(f"❌ Error sending lifecycle notification: {e}")

                # Send enhanced verification completion with custom image
                if custom_image_path and os.path.exists(custom_image_path):
                    # Upload the custom image to Discord
                    file = discord.File(custom_image_path, filename=f"verification_{interaction.user.id}.png")
                    embed.set_image(url=f"attachment://verification_{interaction.user.id}.png")
                    await interaction.followup.send(embed=embed, file=file, ephemeral=True)
                else:
                    # Fallback to new verification complete image
                    embed.set_image(url="https://33e3e064-4992-4213-98a8-d6aebd96e858-00-jiddl6zxwpea.worf.replit.dev/images/verification_complete.png")
                    await interaction.followup.send(embed=embed, ephemeral=True)
                
                await verifier.close()

            else:
                embed = discord.Embed(
                    title="❌ Verification Failed",
                    description="Could not complete verification. Please try again.",
                    color=0xff0000
                )
                await interaction.followup.send(embed=embed, ephemeral=True)

        except Exception as e:
            embed = discord.Embed(
                title="❌ Error",
                description="An error occurred completing verification.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            print(f"Verification completion error: {e}")

    @discord.ui.button(label="No", style=discord.ButtonStyle.danger)
    @safe_button_interaction
    async def no_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="Verification Cancelled",
            description="Star Citizen verification has been cancelled.",
            color=0xff9900
        )
        await safe_send_response(interaction, embed=embed, ephemeral=True)


class SCBotVerifyView(discord.ui.View):
    def __init__(self, rsi_handle: str, verification_code: str, user_id: int):
        super().__init__(timeout=600)  # 10 minute timeout
        self.rsi_handle = rsi_handle
        self.verification_code = verification_code
        self.user_id = user_id

    @discord.ui.button(label="Verify", style=discord.ButtonStyle.primary, emoji="<:0btn:1403283903648764001>")
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("This verification is not for you.", ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        print(f"🔍 Verify button clicked by {interaction.user} for handle: {self.rsi_handle}")

        try:
            # Check if verification code is in RSI profile
            code_found = await sc_verifier.check_verification_code(self.rsi_handle, self.verification_code)
            print(f"🔍 Verification code found in profile: {code_found}")

            if code_found:
                # CRITICAL FIX: Use the existing API data that was already fetched during verification
                # The check_verification_code method already extracted badge data successfully  
                # Get that data and merge it with HTML profile data
                api_data = await sc_verifier.get_api_data_with_verification(self.rsi_handle, self.verification_code)
                
                # Get HTML profile data for other details (enlisted date, etc.)
                profile_data = await sc_verifier.get_profile_data(self.rsi_handle)
                
                # Merge API badge data into profile_data where nickname logic looks for it
                if api_data and 'badge' in api_data and api_data['badge']:
                    profile_data['badge'] = api_data['badge']
                    print(f"✅ MERGED API badge data into profile_data['badge']: '{api_data['badge']}'")
                    
                    # Also preserve other API data
                    if 'organization' in api_data and api_data['organization']:
                        profile_data['api_organization'] = api_data['organization']
                else:
                    print(f"⚠️ No badge data available from API verification")
                
                # CRITICAL FIX: Ensure display_title from profile scraping is preserved
                # The profile scraping found 'Citizen' but it's getting lost
                if profile_data and 'display_title' in profile_data and profile_data['display_title']:
                    print(f"✅ Found display_title in profile_data: '{profile_data['display_title']}'")
                elif hasattr(sc_verifier, 'last_extracted_title') and sc_verifier.last_extracted_title:
                    # Use the title that was extracted during verification
                    profile_data['display_title'] = sc_verifier.last_extracted_title
                    print(f"✅ Using last extracted title from verifier: '{sc_verifier.last_extracted_title}'")
                else:
                    # Check if we have organization rank as fallback
                    if profile_data and 'organization' in profile_data and isinstance(profile_data['organization'], dict):
                        org_data = profile_data['organization']
                        org_rank = org_data.get('rank', '')
                        org_sid = org_data.get('sid', '')
                        
                        # Filter out organization SID being returned as rank (like "CARTELPMC")
                        valid_ranks = [
                            'Colonel', 'Lieutenant', 'Captain', 'Major', 'Admiral', 'Commander', 'General',
                            'Sergeant', 'Corporal', 'Private', 'Officer', 'Pilot', 'Navigator', 'Engineer',
                            'Membre', 'Member', 'Recruit', 'Veteran', 'Leader', 'Deputy', 'Chief'
                        ]
                        
                        if org_rank and org_rank != org_sid:
                            # Valid if it's not all uppercase OR it's a known valid rank OR it's short enough
                            if not org_rank.isupper() or org_rank in valid_ranks or len(org_rank) <= 10:
                                # Additional check: avoid obvious org SIDs that are all caps and longer than typical ranks
                                if not (org_rank.isupper() and len(org_rank) > 10):
                                    profile_data['display_title'] = org_rank
                                    print(f"✅ Using organization rank as display_title: '{org_rank}'")
                    
                print(f"🔍 Final profile_data keys after merge: {list(profile_data.keys())}")
                print(f"🔍 Final badge value: {repr(profile_data.get('badge', 'NOT_FOUND'))}")
                print(f"🔍 Final display_title value: {repr(profile_data.get('display_title', 'NOT_FOUND'))}")

                # Create SCBot-style confirmation embed
                embed = discord.Embed(
                    description="Do you want to link to this Star Citizen account?",
                    color=0x2b2d31
                )

                # Add profile info field exactly like SCBot with Discord timestamp formatting
                enlisted_date_str = profile_data.get('enlisted_date', 'Unknown') if profile_data else 'Unknown'
                enlisted_unix = 0

                # Try to get unix timestamp directly from profile data first
                if profile_data and 'enlisted_unix' in profile_data:
                    enlisted_unix = profile_data['enlisted_unix']
                    print(f"✅ Using enlisted_unix from profile: {enlisted_unix}")

                    # Complete verification by saving to database
                    try:
                        guild_id = interaction.guild.id if interaction.guild else 872042429472178208

                        # Insert verification record into database
                        import psycopg2
                        import os
                        from dotenv import load_dotenv
                        load_dotenv()

                        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                        cursor = conn.cursor()

                        # Check if user already verified
                        cursor.execute("SELECT id FROM verified_users WHERE user_id = %s", (interaction.user.id,))
                        existing = cursor.fetchone()

                        if existing:
                            # Update existing record
                            cursor.execute("""
                                UPDATE verified_users 
                                SET sc_handle = %s, verification_date = NOW()
                                WHERE user_id = %s
                            """, (self.rsi_handle, interaction.user.id))
                        else:
                            # Insert new record - simplified without problematic columns
                            cursor.execute("""
                                INSERT INTO verified_users (user_id, guild_id, sc_handle, verification_date)
                                VALUES (%s, %s, %s, NOW())
                            """, (interaction.user.id, guild_id, self.rsi_handle))

                        conn.commit()
                        cursor.close()
                        conn.close()

                        # Get guild verification role and assign it
                        verification_role = None
                        role_assigned = False
                        try:
                            role_id = verification_db.get_guild_verification_role(interaction.guild.id)
                            if role_id:
                                verification_role = interaction.guild.get_role(role_id)
                                if verification_role:
                                    await interaction.user.add_roles(verification_role, reason=f"Star Citizen verification completed for @{self.rsi_handle}")
                                    role_assigned = True
                                    print(f"✅ Assigned verification role {verification_role.name} to {interaction.user}")
                                else:
                                    print(f"❌ Verification role with ID {role_id} not found in guild")
                            else:
                                print("❌ No verification role configured for guild")
                        except Exception as role_error:
                            print(f"❌ Error assigning verification role: {role_error}")

                        # Update Discord nickname to RSI handle with display title if available
                        nickname_updated = False
                        try:
                            # Check if forced nicknames are enabled
                            guild_conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                            guild_cursor = guild_conn.cursor()
                            guild_cursor.execute("SELECT force_nicknames, nickname_format FROM guild_config WHERE guild_id = %s", (interaction.guild.id,))
                            guild_config = guild_cursor.fetchone()
                            guild_cursor.close()
                            guild_conn.close()
                            
                            if guild_config and guild_config[0]:  # force_nicknames is True
                                nickname_format = guild_config[1] or "{rsi_handle}"
                                
                                # Extract display title from profile data if available
                                display_title = ""
                                if profile_data and isinstance(profile_data, dict):
                                    print(f"🔍 Debug profile data keys: {list(profile_data.keys())}")
                                    print(f"🔍 Debug badge field value: {repr(profile_data.get('badge', 'NOT_FOUND'))}")
                                    
                                    # Priority order: display_title first (from profile scraping), badge second, then organization rank
                                    
                                    # Check for display_title that was extracted during verification
                                    if 'display_title' in profile_data and profile_data['display_title'] and str(profile_data['display_title']).strip():
                                        display_title = str(profile_data['display_title']).strip()
                                        print(f"🔍 Found display_title from profile scraping: {display_title}")
                                    
                                    # Check for badge field directly (from API data)
                                    elif 'badge' in profile_data and profile_data['badge'] and str(profile_data['badge']).strip():
                                        display_title = str(profile_data['badge']).strip()
                                        print(f"🔍 Found Star Citizen badge directly: {display_title}")
                                    
                                    # Check for organization rank as fallback
                                    elif 'organization' in profile_data and isinstance(profile_data['organization'], dict):
                                        org_data = profile_data['organization']
                                        org_rank = org_data.get('rank', '')
                                        org_sid = org_data.get('sid', '')
                                        
                                        # Filter organization rank with same logic as other verification functions
                                        valid_ranks = [
                                            'Colonel', 'Lieutenant', 'Captain', 'Major', 'Admiral', 'Commander', 'General',
                                            'Sergeant', 'Corporal', 'Private', 'Officer', 'Pilot', 'Navigator', 'Engineer',
                                            'Membre', 'Member', 'Recruit', 'Veteran', 'Leader', 'Deputy', 'Chief'
                                        ]
                                        
                                        if org_rank and org_rank != org_sid:
                                            # Valid if it's not all uppercase OR it's a known valid rank OR it's short enough
                                            if not org_rank.isupper() or org_rank in valid_ranks or len(org_rank) <= 10:
                                                # Additional check: avoid obvious org SIDs that are all caps and longer than typical ranks
                                                if not (org_rank.isupper() and len(org_rank) > 10):
                                                    display_title = org_rank
                                                    print(f"🔍 Using organization rank as display_title: {display_title}")
                                        
                                        # Only fall back to short org SID if no valid rank found
                                        if not display_title and org_sid and len(org_sid) <= 6:
                                            display_title = org_sid
                                            print(f"🔍 Using organization SID as display_title fallback: {display_title}")
                                    
                                    # Check for badge in nested profile structure
                                    elif 'profile' in profile_data and isinstance(profile_data['profile'], dict):
                                        nested_profile = profile_data['profile']
                                        print(f"🔍 Debug nested profile badge: {repr(nested_profile.get('badge', 'NOT_FOUND'))}")
                                        if 'badge' in nested_profile and nested_profile['badge'] and str(nested_profile['badge']).strip():
                                            display_title = str(nested_profile['badge']).strip()
                                            print(f"🔍 Found Star Citizen badge from nested profile: {display_title}")
                                    
                                    # Only use fallback keys if nothing else found
                                    if not display_title:
                                        print(f"🔍 No badge or org rank found, checking fallbacks...")
                                        title_keys = ['role', 'occupation', 'title']
                                        for key in title_keys:
                                            print(f"🔍 Checking fallback key '{key}': {repr(profile_data.get(key, 'NOT_FOUND'))}")
                                            if key in profile_data and profile_data[key] and str(profile_data[key]).strip():
                                                potential_title = str(profile_data[key]).strip()
                                                # Filter out UI elements
                                                if potential_title.lower() not in ['profile', 'unknown', 'n/a', ''] and not potential_title.startswith('{'):
                                                    display_title = potential_title
                                                    print(f"🔍 Found display title from fallback {key}: {display_title}")
                                                    break
                                                else:
                                                    print(f"🔍 Skipped filtered fallback {key}: {potential_title}")
                                    
                                    print(f"🔍 Final extracted display title: '{display_title}'")
                                
                                # Apply nickname format
                                new_nickname = nickname_format.format(
                                    rsi_handle=self.rsi_handle,
                                    username=interaction.user.display_name,
                                    title=display_title,
                                    display_title=display_title
                                )
                                
                                # Apply nickname if bot has permissions
                                if interaction.guild.me.guild_permissions.manage_nicknames:
                                    await interaction.user.edit(nick=new_nickname, reason=f"Star Citizen verification: @{self.rsi_handle}")
                                    nickname_updated = True
                                    print(f"✅ Updated nickname to: {new_nickname}")
                                else:
                                    print("❌ Bot lacks permission to manage nicknames")
                            else:
                                print("❌ Forced nicknames not enabled for this guild")
                        except Exception as nick_error:
                            print(f"❌ Error updating nickname: {nick_error}")

                        # Send verification notification to lifecycle channel
                        try:
                            lifecycle_channel = bot.get_channel(1328948377810894858)  # council-decrees channel
                            if lifecycle_channel:
                                notif_embed = discord.Embed(
                                    title="🔐 Star Citizen Verification Complete",
                                    color=0x00ff00
                                )
                                notif_embed.add_field(
                                    name="User",
                                    value=f"{interaction.user.mention} ({interaction.user})",
                                    inline=True
                                )
                                notif_embed.add_field(
                                    name="RSI Handle",
                                    value=f"[@{self.rsi_handle}](https://robertsspaceindustries.com/citizens/{self.rsi_handle})",
                                    inline=True
                                )
                                if verification_role and role_assigned:
                                    notif_embed.add_field(
                                        name="Role Assigned",
                                        value=verification_role.mention,
                                        inline=True
                                    )
                                if nickname_updated:
                                    notif_embed.add_field(
                                        name="Nickname Updated",
                                        value=f"`{new_nickname}`",
                                        inline=True
                                    )
                                notif_embed.timestamp = datetime.now()
                                await lifecycle_channel.send(embed=notif_embed)
                                print(f"✅ Sent verification notification to lifecycle channel")
                        except Exception as notif_error:
                            print(f"❌ Error sending lifecycle notification: {notif_error}")

                        # Create comprehensive verification complete embed with profile picture
                        try:
                            # Import profile image generator
                            from utils.rsi_profile_generator import generate_rsi_profile_image
                            
                            # Generate profile image with verification data
                            profile_image_data = await generate_rsi_profile_image(profile_data, self.rsi_handle, display_title)
                            
                            # Create verification complete embed
                            success_embed = discord.Embed(
                                title="✅ Verification Complete!",
                                description=f"Welcome to the server, {interaction.user.mention}!\nYour Star Citizen profile has been successfully verified.",
                                color=0x00ff00
                            )
                            
                            # Add verification details
                            success_embed.add_field(
                                name="RSI Handle", 
                                value=f"[@{self.rsi_handle}](https://robertsspaceindustries.com/citizens/{self.rsi_handle})",
                                inline=True
                            )
                            
                            if display_title:
                                success_embed.add_field(
                                    name="Title/Rank",
                                    value=display_title,
                                    inline=True
                                )
                            
                            if verification_role and role_assigned:
                                success_embed.add_field(
                                    name="Role Assigned",
                                    value=verification_role.mention,
                                    inline=True
                                )
                            
                            if nickname_updated:
                                success_embed.add_field(
                                    name="Nickname Set",
                                    value=f"`{new_nickname}`",
                                    inline=True
                                )
                            
                            success_embed.set_footer(text="CARTEL • Star Citizen Verification System")
                            success_embed.timestamp = datetime.now()
                            
                            # Attach the generated profile image
                            if profile_image_data:
                                profile_file = discord.File(profile_image_data, filename="rsi_profile.png")
                                success_embed.set_image(url="attachment://rsi_profile.png")
                                await interaction.followup.send(embed=success_embed, file=profile_file, ephemeral=True)
                            else:
                                # Fallback without image if generation fails
                                await interaction.followup.send(embed=success_embed, ephemeral=True)
                                
                        except Exception as embed_error:
                            print(f"❌ Error creating verification complete embed: {embed_error}")
                            # Fallback to simple embed
                            simple_embed = discord.Embed(
                                title="✅ Verification Complete!",
                                description=f"Welcome {interaction.user.mention}! Your RSI handle `{self.rsi_handle}` has been verified.",
                                color=0x00ff00
                            )
                            await interaction.followup.send(embed=simple_embed, ephemeral=True)
                        
                        print(f"✅ Verification completed successfully for {self.rsi_handle}")
                        return

                    except Exception as db_error:
                        print(f"❌ Database error during verification: {db_error}")
                        # Continue with normal flow if database fails

                elif enlisted_date_str and enlisted_date_str != 'Unknown':
                    try:
                        if '<t:' in str(enlisted_date_str) and ':' in str(enlisted_date_str):  # Already formatted Discord timestamp
                            # Extract unix timestamp from Discord format <t:1234567890:d>
                            timestamp_match = re.search(r'<t:(\d+):', str(enlisted_date_str))
                            if timestamp_match:
                                enlisted_unix = int(timestamp_match.group(1))
                            else:
                                enlisted_unix = int(datetime(2012, 10, 10).timestamp())
                        elif re.match(r'[A-Z][a-z]{2}\s+\d{1,2},\s+\d{4}', str(enlisted_date_str)):  # "Nov 14, 2021" format
                            dt = datetime.strptime(str(enlisted_date_str), '%b %d, %Y')
                            enlisted_unix = int(dt.timestamp())
                        elif re.match(r'\d{4}-\d{2}-\d{2}', str(enlisted_date_str)):
                            dt = datetime.strptime(str(enlisted_date_str), '%Y-%m-%d')
                            enlisted_unix = int(dt.timestamp())
                        elif 'T' in str(enlisted_date_str):
                            dt = datetime.fromisoformat(str(enlisted_date_str).replace('Z', '+00:00'))
                            enlisted_unix = int(dt.timestamp())
                        else:
                            enlisted_unix = int(datetime(2012, 10, 10).timestamp())
                    except Exception as e:
                        print(f"❌ Date parsing error: {e}")
                        enlisted_unix = int(datetime(2012, 10, 10).timestamp())
                else:
                    enlisted_unix = int(datetime(2012, 10, 10).timestamp())


                # Extract location and language info
                location_info = ""
                language_info = ""

                if profile_data:
                    # Get location information
                    location = profile_data.get('location', {})
                    if location and isinstance(location, dict):
                        country = location.get('country', '')
                        region = location.get('region', '')
                        if country and region:
                            location_info = f"{region}, {country}"
                        elif country:
                            location_info = country

                    # Get language information
                    fluency = profile_data.get('fluency', [])
                    if fluency:
                        language_info = ", ".join(fluency)

                # Simple profile info without the problematic text
                profile_info = f"**Handle name** **Enlisted**\n@{self.rsi_handle}     <t:{enlisted_unix}:D>"
                embed.add_field(name="Profile Information", value=profile_info, inline=False)

                # RSI profile pictures removed per user request

                # Create Yes/No confirmation view
                view = SCBotConfirmView(self.rsi_handle, self.verification_code, self.user_id)

                await interaction.followup.send(embeds=[embed], view=view, ephemeral=True)

            else:
                # Code not found - Generate a new verification code and edit original message
                
                # Generate a new shorter verification code (8 characters)
                import hashlib
                hash_part = hashlib.md5(f"{self.rsi_handle}_{interaction.user.id}_{datetime.now().isoformat()}".encode()).hexdigest()[:8]
                new_verification_code = f"SCVER-{hash_part}"
                self.verification_code = new_verification_code
                
                # Update the verification attempt in database with new code
                await sc_verifier.store_verification(interaction.user.id, self.rsi_handle, new_verification_code)
                print(f"🔐 Generated new verification code for retry: {new_verification_code}")
                
                # Create error embed
                error_embed = discord.Embed(
                    description="<:0warning:1403284666831736842> The Star Citizen account could not be verified.",
                    color=0xff0000
                )

                # Create profile embed for retry with NEW code
                profile_embed = discord.Embed(
                    description="Add the following text to your Star Citizen bio and click verify:",
                    color=0x2b2d31
                )
                profile_embed.set_thumbnail(url="https://i.ibb.co/60WFJZpv/0rsibrick.png")
                profile_embed.set_image(url="https://i.ibb.co/V0b15HK6/new.gif")

                # Add NEW verification code field
                profile_embed.add_field(
                    name="",
                    value=f"```{new_verification_code}```",
                    inline=False
                )

                # Create verify button view with NEW code
                new_view = SCBotVerifyView(self.rsi_handle, new_verification_code, self.user_id)

                # Edit the ORIGINAL message with both embeds and new code
                await interaction.edit_original_response(embeds=[error_embed, profile_embed], view=new_view)

        except Exception as e:
            print(f"SCBot verification error: {e}")

            # Generate a new shorter verification code (8 characters)
            import hashlib
            hash_part = hashlib.md5(f"{self.rsi_handle}_{interaction.user.id}_{datetime.now().isoformat()}".encode()).hexdigest()[:8]  # 8 characters
            new_verification_code = f"SCVER-{hash_part}"
            self.verification_code = new_verification_code

            # Update the verification attempt in database with new code
            await sc_verifier.store_verification(interaction.user.id, self.rsi_handle, new_verification_code)
            print(f"🔐 Generated new verification code for retry: {new_verification_code}")

            # Create error embed
            error_embed = discord.Embed(
                description="<:0warning:1403284666831736842> The Star Citizen account could not be verified.",
                color=0xff0000
            )

            # Create profile embed with NEW code
            profile_embed = discord.Embed(
                description="Add the following text to your Star Citizen bio and click verify:",
                color=0x2b2d31
            )
            profile_embed.set_thumbnail(url="https://i.ibb.co/60WFJZpv/0rsibrick.png")
            profile_embed.set_image(url="https://i.ibb.co/V0b15HK6/new.gif")

            # Add NEW verification code field
            profile_embed.add_field(
                name="",
                value=f"```{new_verification_code}```",
                inline=False
            )

            # Create verify button view with NEW code
            new_view = SCBotVerifyView(self.rsi_handle, new_verification_code, self.user_id)

            # Edit the ORIGINAL message with both embeds and new code
            await interaction.edit_original_response(embeds=[error_embed, profile_embed], view=new_view)

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

# Remove old CompleteVerificationView - replaced with SCBot style

# Send SCBot-style verification message command
@bot.tree.command(name="send_verification", description="Send SCBot-style verification message to a channel")
@app_commands.describe(channel_id="Channel ID to send verification message to")
async def send_verification(interaction: discord.Interaction, channel_id: str):
    """Send SCBot-style verification message to specified channel"""
    # Check permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        channel = bot.get_channel(int(channel_id))
        if not channel:
            await interaction.followup.send("❌ Channel not found.", ephemeral=True)
            return

        # Create SCBot-style verification embed with specified images
        embed = discord.Embed(color=0xFFD700, title="CARTEL", url="https://robertsspaceindustries.com/en/orgs/CARTELPMC")  # Discord blurple
        embed.add_field(
            name="**ORG Requirements:**",
            value="<:Legatus:1403128248841273417> — [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1273819882168778762> — [Game Package](https://robertsspaceindustries.com/pledge)\n<:spectrum:1406373266754375760> — [Reputable on Spectrum](https://robertsspaceindustries.com/spectrum/community/SC)\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
            inline=False
        )
        
        # Add Star Citizen current event information
        try:
            current_event = await sc_events_tracker.get_current_events()
            event_field = sc_events_tracker.format_event_field(current_event)
            embed.add_field(
                name=event_field['name'],
                value=event_field['value'],
                inline=event_field['inline']
            )
        except Exception as e:
            print(f"❌ Error adding event info to SCBot panel: {e}")
            # Add fallback event field
            embed.add_field(
                name="🌌 **Star Citizen Events**",
                value="Event information temporarily unavailable",
                inline=False
            )
        
        # Set the big image as specified
        embed.set_image(url="https://i.ibb.co/fdRyS2f0/0rock.jpg")
        # Set the thumbnail as specified
        embed.set_thumbnail(url="https://i.ibb.co/wF5tpCgv/0-CIGLOL-1.jpg")

        # Send with persistent verification button
        view = SCBotVerificationView()
        if hasattr(channel, 'send'):
            await channel.send(embed=embed, view=view)
            channel_name = getattr(channel, 'mention', f"#{getattr(channel, 'name', 'unknown')}")
            await interaction.followup.send(f"✅ SCBot-style verification message sent to {channel_name}", ephemeral=True)
        else:
            await interaction.followup.send("❌ Invalid channel type - cannot send messages.", ephemeral=True)

    except ValueError:
        await interaction.followup.send("❌ Invalid channel ID format.", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)

# Edit existing SCBot-style verification message command
@bot.tree.command(name="edit_verification", description="Edit existing SCBot-style verification message")
@app_commands.describe(
    channel_id="Channel ID containing the message",
    message_id="Message ID to edit"
)
async def edit_verification(interaction: discord.Interaction, channel_id: str, message_id: str):
    """Edit existing SCBot-style verification message"""
    # Check permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        channel = bot.get_channel(int(channel_id))
        if not channel:
            await interaction.followup.send("❌ Channel not found.", ephemeral=True)
            return

        message = await channel.fetch_message(int(message_id))
        if not message:
            await interaction.followup.send("❌ Message not found.", ephemeral=True)
            return

        # Create updated SCBot-style verification embed with corrected text
        embed = discord.Embed(color=0xFFD700, title="CARTEL", url="https://robertsspaceindustries.com/en/orgs/CARTELPMC")  # Discord blurple
        embed.add_field(
            name="**ORG Requirements:**",
            value="<:Legatus:1403128248841273417> — [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1273819882168778762> — [Game Package](https://robertsspaceindustries.com/pledge)\n<:spectrum:1406373266754375760> — [Reputable on Spectrum](https://robertsspaceindustries.com/spectrum/community/SC)\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
            inline=False
        )
        
        # Add Star Citizen current event information
        try:
            current_event = await sc_events_tracker.get_current_events()
            event_field = sc_events_tracker.format_event_field(current_event)
            embed.add_field(
                name=event_field['name'],
                value=event_field['value'],
                inline=event_field['inline']
            )
        except Exception as e:
            print(f"❌ Error adding event info to SCBot panel: {e}")
            # Add fallback event field
            embed.add_field(
                name="🌌 **Star Citizen Events**",
                value="Event information temporarily unavailable",
                inline=False
            )
        
        # Set the big image as specified
        embed.set_image(url="https://i.ibb.co/fdRyS2f0/0rock.jpg")
        # Set the thumbnail as specified
        embed.set_thumbnail(url="https://i.ibb.co/wF5tpCgv/0-CIGLOL-1.jpg")

        # Edit with persistent verification button
        view = SCBotVerificationView()
        await message.edit(embed=embed, view=view)

        channel_name = getattr(channel, 'mention', f"#{getattr(channel, 'name', 'unknown')}")
        await interaction.followup.send(f"✅ SCBot verification message updated in {channel_name}", ephemeral=True)

    except ValueError:
        await interaction.followup.send("❌ Invalid channel or message ID format.", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)

# Test Star Citizen events command (admin only)
@bot.tree.command(name="test_sc_events", description="Test Star Citizen events API (Admin only)")
async def test_sc_events(interaction: discord.Interaction):
    """Test Star Citizen events API"""
    # Check permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        # Test the Star Citizen events API
        event_data = await sc_events_tracker.get_current_events()
        
        if event_data:
            event_field = sc_events_tracker.format_event_field(event_data)
            embed = discord.Embed(
                title="🌌 Star Citizen Events Test",
                description="Testing current Star Citizen events from API",
                color=0x00bfff
            )
            embed.add_field(
                name=event_field['name'],
                value=event_field['value'],
                inline=event_field['inline']
            )
            
            # Add debug information
            embed.add_field(
                name="🔍 Debug Info",
                value=f"Event Name: {event_data.get('name', 'N/A')}\nStart Unix: {event_data.get('start_unix', 'N/A')}\nEnd Unix: {event_data.get('end_unix', 'N/A')}\nYouTube ID: {event_data.get('youtube_video_id', 'N/A')}\nComm-Link: {event_data.get('comm_link_url', 'N/A')}",
                inline=False
            )
            
            await interaction.followup.send(embed=embed)
        else:
            embed = discord.Embed(
                title="🌌 Star Citizen Events Test",
                description="No current events found from the API",
                color=0xff9900
            )
            await interaction.followup.send(embed=embed)
            
    except Exception as e:
        await interaction.followup.send(f"❌ Error testing Star Citizen events: {str(e)}")

# Force YouTube video embed refresh command  
@bot.tree.command(name="force_youtube_embed", description="Force refresh YouTube video in SCBot panel")
async def force_youtube_embed(interaction: discord.Interaction):
    """Force refresh the YouTube video embed in SCBot panel"""
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Administrator permissions required.", ephemeral=True)
        return

    await interaction.response.defer()
    
    try:
        channel_id = 1383191739010908270
        message_id = 1405087414753558598
        
        channel = bot.get_channel(channel_id)
        message = await channel.fetch_message(message_id)
        
        # Delete and recreate message to force rich embed
        old_embed = message.embeds[0] if message.embeds else None
        
        # Delete the old message
        await message.delete()
        await asyncio.sleep(1)
        
        # Send new message
        youtube_url = "https://www.youtube.com/watch?v=VppjX4to9s4"
        new_message = await channel.send()
        await asyncio.sleep(3)  # Wait for Discord to generate rich embed
        
        # Edit to add embed and view
        await new_message.edit(content=None, embed=old_embed, view=SCBotVerificationView())
        
        await interaction.followup.send("✅ Forced YouTube embed refresh!", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Error: {str(e)}", ephemeral=True)

# Quick update specific SCBot panel command
@bot.tree.command(name="update_scbot_panel", description="Update the specific SCBot panel from Discord message URL")
async def update_scbot_panel(interaction: discord.Interaction):
    """Update the specific SCBot verification panel"""
    # Check permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        # Specific message: https://discord.com/channels/872042429472178208/1383191739010908270/1405087414753558598
        channel_id = 1383191739010908270
        message_id = 1405087414753558598

        channel = bot.get_channel(channel_id)
        if not channel:
            await interaction.followup.send("❌ Channel not found.", ephemeral=True)
            return

        message = await channel.fetch_message(message_id)
        if not message:
            await interaction.followup.send("❌ Message not found.", ephemeral=True)
            return

        # Create updated SCBot-style verification embed
        embed = discord.Embed(color=0xFFD700, title="CARTEL", url="https://robertsspaceindustries.com/en/orgs/CARTELPMC")
        embed.add_field(
            name="**ORG Requirements:**",
            value="<:Legatus:1403128248841273417> — [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1273819882168778762> — [Game Package](https://robertsspaceindustries.com/pledge)\n<:spectrum:1406373266754375760> — [Reputable on Spectrum](https://robertsspaceindustries.com/spectrum/community/SC)\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
            inline=False
        )
        
        # Add Star Citizen current event information
        try:
            current_event = await sc_events_tracker.get_current_events()
            event_field = sc_events_tracker.format_event_field(current_event)
            embed.add_field(
                name=event_field['name'],
                value=event_field['value'],
                inline=event_field['inline']
            )
        except Exception as e:
            print(f"❌ Error adding event info to SCBot panel: {e}")
            # Add fallback event field
            embed.add_field(
                name="🌌 **Star Citizen Events**",
                value="Event information temporarily unavailable",
                inline=False
            )
        
        # Set the large image and thumbnail
        embed.set_image(url="https://i.ibb.co/5x2SjSym/0veni123.jpg")  # Restored large image
        embed.set_thumbnail(url="https://i.ibb.co/wF5tpCgv/0-CIGLOL-1.jpg")
        
        # Edit with persistent verification button
        view = SCBotVerificationView()
        youtube_url = "https://www.youtube.com/watch?v=VppjX4to9s4"
        
        await message.edit(content=None, embed=embed, view=view)

        await interaction.followup.send("✅ SCBot verification panel updated successfully!", ephemeral=True)

    except Exception as e:
        await interaction.followup.send(f"❌ Error updating panel: {str(e)}", ephemeral=True)

# Send SCBot panel to specified channel command
@bot.tree.command(name="send_scbot_panel", description="Send SCBot verification panel to a specific channel")
@app_commands.describe(channel="Channel to send the SCBot panel to")
async def send_scbot_panel(interaction: discord.Interaction, channel: discord.TextChannel):
    """Send SCBot verification panel to the specified channel"""
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ Administrator permissions required.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        # Create the SCBot verification embed
        embed = discord.Embed(color=0xFFD700, title="CARTEL", url="https://robertsspaceindustries.com/en/orgs/CARTELPMC")
        embed.add_field(
            name="**ORG Requirements:**",
            value="<:Legatus:1403128248841273417> — [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1273819882168778762> — [Game Package](https://robertsspaceindustries.com/pledge)\n<:spectrum:1406373266754375760> — [Reputable on Spectrum](https://robertsspaceindustries.com/spectrum/community/SC)\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
            inline=False
        )
        
        # Add Star Citizen current event information
        try:
            current_event = await sc_events_tracker.get_current_events()
            if current_event:
                event_field = sc_events_tracker.format_event_field(current_event)
                embed.add_field(
                    name=event_field['name'],
                    value=event_field['value'],
                    inline=event_field.get('inline', False)
                )
                # Use event image if available
                if event_field.get('image_url'):
                    embed.set_image(url=event_field['image_url'])
                else:
                    embed.set_image(url="https://i.ibb.co/fdRyS2f0/0rock.jpg")
            else:
                embed.add_field(
                    name="🌌 **Star Citizen Events**",
                    value="No current events found",
                    inline=False
                )
                embed.set_image(url="https://i.ibb.co/fdRyS2f0/0rock.jpg")
        except Exception as e:
            print(f"❌ Error fetching event info: {e}")
            embed.add_field(
                name="🌌 **Star Citizen Events**",
                value="Event information temporarily unavailable",
                inline=False
            )
            embed.set_image(url="https://i.ibb.co/fdRyS2f0/0rock.jpg")
        
        embed.set_thumbnail(url="https://i.ibb.co/wF5tpCgv/0-CIGLOL-1.jpg")
        
        # Create the verification view
        view = SCBotVerificationView()
        
        # Send the panel with YouTube video
        youtube_url = "https://www.youtube.com/watch?v=VppjX4to9s4"
        new_message = await channel.send(youtube_url)
        await asyncio.sleep(3)  # Wait for Discord to generate rich embed
        
        # Edit to add the embed and view
        await new_message.edit(content=youtube_url, embed=embed, view=view)
        
        await interaction.followup.send(f"✅ SCBot verification panel sent to {channel.mention}!", ephemeral=True)
        
    except Exception as e:
        await interaction.followup.send(f"❌ Error sending panel: {str(e)}", ephemeral=True)

def create_comprehensive_ship_embed(ship: dict) -> discord.Embed:
    """Create a comprehensive embed for ship data from the pledge store"""
    
    # Basic info
    name = ship.get('name', 'Unknown Ship')
    manufacturer = ship.get('manufacturer', 'Unknown')
    price = ship.get('price_usd')
    original_price = ship.get('original_price_usd')
    warbond_price = ship.get('warbond_price_usd')
    
    # Create embed
    embed = discord.Embed(
        title=f"🚀 {name}",
        color=0x00D4FF,
        url=ship.get('store_url', '')
    )
    
    # Add manufacturer and type
    type_info = ship.get('type', 'Ship')
    if manufacturer:
        type_info = f"{manufacturer} {type_info}"
    
    embed.add_field(
        name="📋 Basic Info",
        value=f"**Type:** {type_info}\n**Category:** {ship.get('category', 'N/A').title()}\n**Role:** {ship.get('role', ship.get('focus', 'Multi-Role'))}",
        inline=True
    )
    
    # Pricing information
    price_text = ""
    if price:
        price_text = f"**Current:** ${price:,.0f} USD"
    if warbond_price and warbond_price != price:
        price_text += f"\n**Warbond:** ${warbond_price:,.0f} USD"
    if original_price and original_price != price:
        price_text += f"\n**Original:** ${original_price:,.0f} USD"
    
    if price_text:
        embed.add_field(
            name="💰 Pricing",
            value=price_text,
            inline=True
        )
    
    # Status information
    status_items = []
    if ship.get('flight_ready'):
        status_items.append("✅ Flight Ready")
    elif ship.get('concept'):
        status_items.append("🔧 Concept")
    
    if ship.get('lti_included'):
        status_items.append("🛡️ LTI Included")
    elif ship.get('insurance_months'):
        status_items.append(f"🛡️ {ship.get('insurance_months')} Month Insurance")
    
    if ship.get('limited'):
        status_items.append("⭐ Limited")
    
    availability = ship.get('availability', 'Available')
    status_items.append(f"📦 {availability}")
    
    if status_items:
        embed.add_field(
            name="📊 Status",
            value="\n".join(status_items),
            inline=True
        )
    
    # Technical specifications
    specs = []
    if ship.get('size'):
        specs.append(f"**Size:** {ship.get('size')}")
    if ship.get('length'):
        specs.append(f"**Length:** {ship.get('length'):.1f}m")
    if ship.get('beam'):
        specs.append(f"**Beam:** {ship.get('beam'):.1f}m")
    if ship.get('height'):
        specs.append(f"**Height:** {ship.get('height'):.1f}m")
    if ship.get('mass'):
        specs.append(f"**Mass:** {ship.get('mass'):,.0f} kg")
    
    if specs:
        embed.add_field(
            name="📐 Dimensions",
            value="\n".join(specs),
            inline=True
        )
    
    # Performance specs
    performance = []
    if ship.get('cargo_capacity'):
        performance.append(f"**Cargo:** {ship.get('cargo_capacity')} SCU")
    if ship.get('crew_min') or ship.get('crew_max'):
        crew_min = ship.get('crew_min', 1)
        crew_max = ship.get('crew_max', crew_min)
        if crew_min == crew_max:
            performance.append(f"**Crew:** {crew_min}")
        else:
            performance.append(f"**Crew:** {crew_min}-{crew_max}")
    
    if ship.get('max_speed'):
        performance.append(f"**Max Speed:** {ship.get('max_speed')} m/s")
    if ship.get('scm_speed'):
        performance.append(f"**SCM Speed:** {ship.get('scm_speed')} m/s")
    
    if performance:
        embed.add_field(
            name="⚡ Performance",
            value="\n".join(performance),
            inline=True
        )
    
    # Description
    description = ship.get('short_description') or ship.get('description')
    if description:
        # Truncate if too long
        if len(description) > 300:
            description = description[:297] + "..."
        embed.add_field(
            name="📝 Description",
            value=description,
            inline=False
        )
    
    # Set image if available
    primary_image = ship.get('primary_image_url')
    if primary_image:
        embed.set_image(url=primary_image)
    
    # Set thumbnail
    thumbnail = ship.get('thumbnail_url') or primary_image
    if thumbnail:
        embed.set_thumbnail(url=thumbnail)
    
    # Footer with last updated
    if ship.get('last_updated'):
        embed.set_footer(text=f"Last Updated: {ship.get('last_updated').strftime('%Y-%m-%d %H:%M UTC')}")
    else:
        embed.set_footer(text="Star Citizen Pledge Store")
    
    return embed

class ComprehensiveShipView(discord.ui.View):
    """Comprehensive view for ship search results"""
    
    def __init__(self, ships: list, query: str):
        super().__init__(timeout=300)
        self.ships = ships
        self.query = query
        self.current_ship_index = 0
        
        # Add dropdown if multiple ships
        if len(ships) > 1:
            self.add_item(ShipSelectDropdown(ships, query))
        
        # Add navigation buttons if multiple ships
        if len(ships) > 1:
            self.add_item(PreviousShipButton())
            self.add_item(NextShipButton())
        
        # Add view store button
        self.add_item(ViewStoreButton())
        
        # Add images button if ship has images
        if ships[0].get('images'):
            self.add_item(ViewImagesButton())

class ShipSelectDropdown(discord.ui.Select):
    """Dropdown for selecting ships"""
    
    def __init__(self, ships: list, query: str):
        self.ships = ships
        self.query = query
        
        options = []
        for i, ship in enumerate(ships[:25]):  # Discord limit is 25
            name = ship.get('name', 'Unknown')
            manufacturer = ship.get('manufacturer', '')
            price = ship.get('price_usd')
            
            label = name[:100]  # Discord limit
            description = ""
            if manufacturer:
                description += f"{manufacturer}"
            if price:
                description += f" • ${price:,.0f}"
            
            # Truncate description if too long
            if len(description) > 100:
                description = description[:97] + "..."
            
            options.append(discord.SelectOption(
                label=label,
                description=description,
                value=str(i)
            ))
        
        super().__init__(
            placeholder=f"Select a ship ({len(ships)} found)...",
            options=options,
            row=0
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Handle ship selection"""
        try:
            ship_index = int(self.values[0])
            ship = self.ships[ship_index]
            
            # Update the view's current ship
            self.view.current_ship_index = ship_index
            
            # Create new embed
            embed = create_comprehensive_ship_embed(ship)
            
            await interaction.response.edit_message(embed=embed, view=self.view)
            
        except Exception as e:
            logger.error(f"Error in ship selection: {e}")
            await interaction.response.send_message("❌ Error selecting ship", ephemeral=True)

class PreviousShipButton(discord.ui.Button):
    """Previous ship button"""
    
    def __init__(self):
        super().__init__(
            label="◀ Previous",
            style=discord.ButtonStyle.secondary,
            row=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Go to previous ship"""
        try:
            current_index = self.view.current_ship_index
            new_index = (current_index - 1) % len(self.view.ships)
            
            self.view.current_ship_index = new_index
            ship = self.view.ships[new_index]
            
            embed = create_comprehensive_ship_embed(ship)
            await interaction.response.edit_message(embed=embed, view=self.view)
            
        except Exception as e:
            logger.error(f"Error in previous ship: {e}")
            await interaction.response.send_message("❌ Error navigating", ephemeral=True)

class NextShipButton(discord.ui.Button):
    """Next ship button"""
    
    def __init__(self):
        super().__init__(
            label="Next ▶",
            style=discord.ButtonStyle.secondary,
            row=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Go to next ship"""
        try:
            current_index = self.view.current_ship_index
            new_index = (current_index + 1) % len(self.view.ships)
            
            self.view.current_ship_index = new_index
            ship = self.view.ships[new_index]
            
            embed = create_comprehensive_ship_embed(ship)
            await interaction.response.edit_message(embed=embed, view=self.view)
            
        except Exception as e:
            logger.error(f"Error in next ship: {e}")
            await interaction.response.send_message("❌ Error navigating", ephemeral=True)

class ViewStoreButton(discord.ui.Button):
    """View on store button"""
    
    def __init__(self):
        super().__init__(
            label="🛒 View on Store",
            style=discord.ButtonStyle.link,
            row=2
        )
    
    async def callback(self, interaction: discord.Interaction):
        """This won't be called for link buttons"""
        pass

class ViewImagesButton(discord.ui.Button):
    """View images button"""
    
    def __init__(self):
        super().__init__(
            label="🖼️ View Images",
            style=discord.ButtonStyle.primary,
            row=2
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Show ship images"""
        try:
            current_ship = self.view.ships[self.view.current_ship_index]
            images = current_ship.get('images', [])
            
            if not images:
                await interaction.response.send_message("❌ No additional images available", ephemeral=True)
                return
            
            # Create image gallery embed
            embed = discord.Embed(
                title=f"🖼️ {current_ship.get('name', 'Ship')} - Image Gallery",
                color=0x00D4FF
            )
            
            # Show first image
            if images:
                embed.set_image(url=images[0]['url'])
                if images[0].get('description'):
                    embed.add_field(
                        name="Image Description",
                        value=images[0]['description'],
                        inline=False
                    )
            
            embed.set_footer(text=f"Image 1 of {len(images)}")
            
            # Create image navigation view
            image_view = ShipImageView(images, current_ship.get('name', 'Ship'))
            
            await interaction.response.send_message(embed=embed, view=image_view, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error showing images: {e}")
            await interaction.response.send_message("❌ Error loading images", ephemeral=True)

class ShipImageView(discord.ui.View):
    """View for navigating ship images"""
    
    def __init__(self, images: list, ship_name: str):
        super().__init__(timeout=300)
        self.images = images
        self.ship_name = ship_name
        self.current_index = 0
        
        # Only add navigation if multiple images
        if len(images) > 1:
            self.add_item(PreviousImageButton())
            self.add_item(NextImageButton())

class PreviousImageButton(discord.ui.Button):
    """Previous image button"""
    
    def __init__(self):
        super().__init__(
            label="◀ Previous",
            style=discord.ButtonStyle.secondary
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Go to previous image"""
        try:
            self.view.current_index = (self.view.current_index - 1) % len(self.view.images)
            
            image = self.view.images[self.view.current_index]
            
            embed = discord.Embed(
                title=f"🖼️ {self.view.ship_name} - Image Gallery",
                color=0x00D4FF
            )
            embed.set_image(url=image['url'])
            
            if image.get('description'):
                embed.add_field(
                    name="Image Description",
                    value=image['description'],
                    inline=False
                )
            
            embed.set_footer(text=f"Image {self.view.current_index + 1} of {len(self.view.images)}")
            
            await interaction.response.edit_message(embed=embed, view=self.view)
            
        except Exception as e:
            logger.error(f"Error in previous image: {e}")

class NextImageButton(discord.ui.Button):
    """Next image button"""
    
    def __init__(self):
        super().__init__(
            label="Next ▶",
            style=discord.ButtonStyle.secondary
        )
    
    async def callback(self, interaction: discord.Interaction):
        """Go to next image"""
        try:
            self.view.current_index = (self.view.current_index + 1) % len(self.view.images)
            
            image = self.view.images[self.view.current_index]
            
            embed = discord.Embed(
                title=f"🖼️ {self.view.ship_name} - Image Gallery",
                color=0x00D4FF
            )
            embed.set_image(url=image['url'])
            
            if image.get('description'):
                embed.add_field(
                    name="Image Description",
                    value=image['description'],
                    inline=False
                )
            
            embed.set_footer(text=f"Image {self.view.current_index + 1} of {len(self.view.images)}")
            
            await interaction.response.edit_message(embed=embed, view=self.view)
            
        except Exception as e:
            logger.error(f"Error in next image: {e}")

def create_comprehensive_ship_view(ships: list, query: str) -> ComprehensiveShipView:
    """Create comprehensive ship view"""
    view = ComprehensiveShipView(ships, query)
    
    # Set the store URL for the view store button
    if ships and ships[0].get('store_url'):
        for item in view.children:
            if isinstance(item, ViewStoreButton):
                item.url = ships[0]['store_url']
                break
    
    return view

async def auto_update_scbot_panel():
    """Automatically update the SCBot panel with YouTube video on startup"""
    try:
        await asyncio.sleep(15)  # Wait for bot to be fully ready
        
        # Specific message: https://discord.com/channels/872042429472178208/1383191739010908270/1405087414753558598
        channel_id = 1383191739010908270
        message_id = 1405087414753558598

        channel = bot.get_channel(channel_id)
        if not channel:
            print("❌ SCBot panel channel not found")
            return

        try:
            message = await channel.fetch_message(message_id)
        except discord.NotFound:
            print("⚠️ Original message not found, creating new SCBot panel...")
            # Create new message instead
            youtube_url = "https://www.youtube.com/watch?v=VppjX4to9s4"
            new_message = await channel.send()
            await asyncio.sleep(3)  # Wait for rich embed
            
            # Create the embed
            embed = discord.Embed(color=0xFFD700, title="CARTEL", url="https://robertsspaceindustries.com/en/orgs/CARTELPMC")
            embed.add_field(
                name="**ORG Requirements:**",
                value="<:Legatus:1403128248841273417> — [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1273819882168778762> — [Game Package](https://robertsspaceindustries.com/pledge)\n<:spectrum:1406373266754375760> — [Reputable on Spectrum](https://robertsspaceindustries.com/spectrum/community/SC)\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
                inline=False
            )
            
            # Add events
            try:
                current_event = await sc_events_tracker.get_current_events()
                event_field = sc_events_tracker.format_event_field(current_event)
                embed.add_field(
                    name=event_field['name'],
                    value=event_field['value'],
                    inline=event_field['inline']
                )
                
                # Set large image - use new image or event image if available
                if event_field.get('image_url'):
                    embed.set_image(url=event_field['image_url'])
                else:
                    embed.set_image(url="https://i.ibb.co/fdRyS2f0/0rock.jpg")
            except:
                embed.add_field(
                    name="🌌 **Star Citizen Events**",
                    value="Event information temporarily unavailable",
                    inline=False
                )
                # Set default image when event info fails
                embed.set_image(url="https://i.ibb.co/fdRyS2f0/0rock.jpg")
            
            embed.set_thumbnail(url="https://i.ibb.co/wF5tpCgv/0-CIGLOL-1.jpg")
            view = SCBotVerificationView()
            
            await new_message.edit(content=None, embed=embed, view=view)
            print("✅ Created new SCBot panel with YouTube video")
            return

        # Create updated SCBot-style verification embed
        embed = discord.Embed(color=0xFFD700, title="CARTEL", url="https://robertsspaceindustries.com/en/orgs/CARTELPMC")
        embed.add_field(
            name="**ORG Requirements:**",
            value="<:Legatus:1403128248841273417> — [Legatus Navium](https://support.robertsspaceindustries.com/hc/en-us/articles/360002542733-Concierge-Levels-and-Rewards)\n<:StarCitizen:1273819882168778762> — [Game Package](https://robertsspaceindustries.com/pledge)\n<:spectrum:1406373266754375760> — [Reputable on Spectrum](https://robertsspaceindustries.com/spectrum/community/SC)\n> Abide by [Terms](https://dis.gd/terms) and [Guidelines](https://dis.gd/guidelines)",
            inline=False
        )
        
        # Add Star Citizen current event information
        try:
            current_event = await sc_events_tracker.get_current_events()
            event_field = sc_events_tracker.format_event_field(current_event)
            embed.add_field(
                name=event_field['name'],
                value=event_field['value'],
                inline=event_field['inline']
            )
        except Exception as e:
            print(f"❌ Error adding event info to SCBot panel: {e}")
            # Add fallback event field
            embed.add_field(
                name="🌌 **Star Citizen Events**",
                value="Event information temporarily unavailable",
                inline=False
            )
        
        # Set thumbnail
        embed.set_thumbnail(url="https://i.ibb.co/wF5tpCgv/0-CIGLOL-1.jpg")
        
        # Set large image - use new image by default, event image if available
        try:
            current_event = await sc_events_tracker.get_current_events()
            event_field = sc_events_tracker.format_event_field(current_event)
            if event_field.get('image_url'):
                embed.set_image(url=event_field['image_url'])
                print(f"✅ Set large image: {event_field['image_url']}")
            else:
                embed.set_image(url="https://i.ibb.co/fdRyS2f0/0rock.jpg")
                print("✅ Set default large image")
        except:
            embed.set_image(url="https://i.ibb.co/fdRyS2f0/0rock.jpg")
            print("✅ Set fallback large image")
        
        # Edit with persistent verification button and YouTube video as content
        view = SCBotVerificationView()
        youtube_url = "https://www.youtube.com/watch?v=VppjX4to9s4"
        
        # Delete and recreate message to force YouTube rich embed
        await message.delete()
        await asyncio.sleep(1)
        
        # Send new message
        new_message = await channel.send()
        await asyncio.sleep(3)  # Wait for Discord to generate rich embed
        
        # Edit to add the embed and view  
        await new_message.edit(content=None, embed=embed, view=view)
        print("✅ Auto-updated SCBot panel with YouTube video and events")

    except Exception as e:
        print(f"❌ Error auto-updating SCBot panel: {e}")

# LOOTBOX COMMANDS MOVED TO ISOLATED BOT - DO NOT RE-ADD
# Use the separate lootbox bot instance for all lootbox functionality

# Complete SCBot verification command suite
@bot.tree.command(name="setorg", description="Set organization role for verification system")
@app_commands.describe(
    organization="Organization name to set as default",
    role="Role to assign to org members"
)
async def setorg_command(interaction: discord.Interaction, organization: str, role: discord.Role = None):
    """Set organization and role for SCBot verification system"""
    member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
    if not member or not member.guild_permissions.administrator:
        await interaction.response.send_message("❌ Administrator permissions required.", ephemeral=True)
        return

    if not interaction.guild:
        await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
        return

    try:
        # Store organization settings
        verification_db.set_guild_organization(interaction.guild.id, organization, role.id if role else None)

        embed = discord.Embed(
            title="✅ Organization Settings Updated",
            description=f"**Organization:** {organization}\n**Role:** {role.mention if role else 'None'}",
            color=0x00ff00
        )
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        print(f"Setorg error: {e}")
        await interaction.response.send_message("❌ Error updating organization settings.", ephemeral=True)

@bot.tree.command(name="setrole", description="Set verification role for Star Citizen members")
@app_commands.describe(role="Role to assign when users verify")
async def setrole_command(interaction: discord.Interaction, role: discord.Role):
    """Set role for verified Star Citizen members"""
    member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
    if not member or not member.guild_permissions.administrator:
        await interaction.response.send_message("❌ Administrator permissions required.", ephemeral=True)
        return

    if not interaction.guild:
        await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
        return

    try:
        verification_db.set_guild_verification_role(interaction.guild.id, role.id)

        embed = discord.Embed(
            title="✅ Verification Role Set",
            description=f"Verified Star Citizen members will receive {role.mention}",
            color=0x00ff00
        )
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        print(f"Setrole error: {e}")
        await interaction.response.send_message("❌ Error setting verification role.", ephemeral=True)

@bot.tree.command(name="force-nickname", description="Force nickname format for verified users")
@app_commands.describe(
    enabled="Enable/disable forced nicknames",
    format="Nickname format (use {username} and {rsi_handle})"
)
async def force_nickname_command(interaction: discord.Interaction, enabled: bool, format: str = "{username} [{rsi_handle}]"):
    """Configure forced nickname settings"""
    member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
    if not member or not member.guild_permissions.administrator:
        await interaction.response.send_message("❌ Administrator permissions required.", ephemeral=True)
        return

    if not interaction.guild:
        await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
        return

    try:
        verification_db.set_forced_nickname_settings(interaction.guild.id, enabled, format)

        status = "enabled" if enabled else "disabled"
        embed = discord.Embed(
            title=f"✅ Forced Nicknames {status.title()}",
            description=f"**Status:** {status.title()}\n**Format:** `{format}`" if enabled else f"**Status:** {status.title()}",
            color=0x00ff00
        )
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        print(f"Force nickname error: {e}")
        await interaction.response.send_message("❌ Error updating nickname settings.", ephemeral=True)



@bot.tree.command(name="unverify", description="🚫 Remove Star Citizen verification from a user (Admin only)")
@app_commands.describe(user="User to unverify")
async def unverify_command(interaction: discord.Interaction, user: discord.Member):
    """Remove verification from a user (Admins only)"""
    # Check if user has administrator permissions or manage_roles permission
    member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
    if not member or not (member.guild_permissions.administrator or member.guild_permissions.manage_roles):
        await interaction.response.send_message("❌ Administrator or Manage Roles permissions required.", ephemeral=True)
        return

    if not interaction.guild:
        await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
        return

    try:
        await interaction.response.defer()
        
        # Check if user is verified
        import psycopg2
        import os
        from dotenv import load_dotenv
        load_dotenv()

        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cursor = conn.cursor()

        # Get current verification info
        cursor.execute("SELECT sc_handle FROM verified_users WHERE user_id = %s AND guild_id = %s", (user.id, interaction.guild.id))
        verification_record = cursor.fetchone()

        if not verification_record:
            await interaction.followup.send(f"❌ {user.mention} is not currently verified.", ephemeral=True)
            cursor.close()
            conn.close()
            return

        sc_handle = verification_record[0]

        # Remove verification (delete the record)
        cursor.execute("DELETE FROM verified_users WHERE user_id = %s AND guild_id = %s", (user.id, interaction.guild.id))
        conn.commit()
        cursor.close()
        conn.close()

        # Remove verification role if configured
        role_removed = False
        verification_role = None
        try:
            verification_db = VerificationDatabase()
            guild_config = verification_db.get_guild_organization(interaction.guild.id)
            if guild_config and guild_config.get('verification_role_id'):
                verification_role = interaction.guild.get_role(guild_config['verification_role_id'])
                if verification_role and verification_role in user.roles:
                    await user.remove_roles(verification_role, reason=f"Verification removed by {interaction.user}")
                    role_removed = True
                    print(f"✅ Removed verification role {verification_role.name} from {user}")
        except Exception as role_error:
            print(f"❌ Error removing verification role: {role_error}")

        # Reset nickname if it matches RSI handle
        nickname_reset = False
        try:
            if user.nick and (sc_handle.lower() in user.nick.lower() or user.nick.lower().startswith(sc_handle.lower())):
                await user.edit(nick=None, reason=f"Verification removed by {interaction.user}")
                nickname_reset = True
                print(f"✅ Reset nickname for {user}")
        except Exception as nick_error:
            print(f"❌ Error resetting nickname: {nick_error}")

        # Send notification to lifecycle channel
        try:
            lifecycle_channel = bot.get_channel(1328948377810894858)
            if lifecycle_channel:
                notif_embed = discord.Embed(
                    title="🔓 Star Citizen Verification Removed",
                    color=0xff9900
                )
                notif_embed.add_field(
                    name="User",
                    value=f"{user.mention} ({user})",
                    inline=True
                )
                notif_embed.add_field(
                    name="Previous RSI Handle",
                    value=f"[@{sc_handle}](https://robertsspaceindustries.com/citizens/{sc_handle})",
                    inline=True
                )
                notif_embed.add_field(
                    name="Removed By",
                    value=f"{interaction.user.mention}",
                    inline=True
                )
                if role_removed and verification_role:
                    notif_embed.add_field(
                        name="Role Removed",
                        value=verification_role.mention,
                        inline=True
                    )
                if nickname_reset:
                    notif_embed.add_field(
                        name="Nickname Reset",
                        value="✅ Reset to default",
                        inline=True
                    )
                notif_embed.timestamp = datetime.now()
                await lifecycle_channel.send(embed=notif_embed)
                print(f"✅ Sent unverification notification to lifecycle channel")
        except Exception as notif_error:
            print(f"❌ Error sending lifecycle notification: {notif_error}")

        # Send success response
        success_description = f"✅ **Verification Removed**\n\nRemoved Star Citizen verification from {user.mention}\n**Previous Handle:** @{sc_handle}"
        
        if role_removed and verification_role:
            success_description += f"\n\n🎖️ **Role Removed:** {verification_role.mention}"
        
        if nickname_reset:
            success_description += f"\n\n📝 **Nickname Reset:** Default nickname restored"
        
        success_description += f"\n\n**Removed By:** {interaction.user.mention}"

        success_embed = discord.Embed(
            description=success_description,
            color=0xff9900
        )
        await interaction.followup.send(embed=success_embed)
        print(f"✅ Unverification completed for {user} (handle: {sc_handle}) by {interaction.user}")

    except Exception as e:
        print(f"❌ Unverify error: {e}")
        import traceback
        traceback.print_exc()
        try:
            await interaction.followup.send("❌ Error removing verification. Please try again.", ephemeral=True)
        except Exception as response_error:
            print(f"❌ Error sending error message: {response_error}")

@bot.tree.command(name="refresh_nickname", description="🔄 Refresh nickname format for verified users (Admin only)")
@app_commands.describe(user="User to refresh nickname for (optional - leave empty to refresh all verified users)")
async def refresh_nickname_command(interaction: discord.Interaction, user: discord.Member = None):
    """Refresh nickname format for verified users with updated organization rank"""
    # Check permissions
    member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
    if not member or not (member.guild_permissions.administrator or member.guild_permissions.manage_roles):
        await interaction.response.send_message("❌ Administrator or Manage Roles permissions required.", ephemeral=True)
        return

    if not interaction.guild:
        await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
        return

    await interaction.response.defer()
    
    try:
        import psycopg2
        import os
        from dotenv import load_dotenv
        from utils.rsi_scraper import RSIScraper
        
        load_dotenv()
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cursor = conn.cursor()
        
        # Get verified users to refresh
        if user:
            # Refresh specific user
            cursor.execute("SELECT user_id, sc_handle FROM verified_users WHERE user_id = %s", (user.id,))
            verified_users = cursor.fetchall()
            if not verified_users:
                await interaction.followup.send(f"❌ {user.mention} is not verified.", ephemeral=True)
                return
        else:
            # Refresh all verified users in this guild
            cursor.execute("SELECT user_id, sc_handle FROM verified_users")
            verified_users = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        if not verified_users:
            await interaction.followup.send("❌ No verified users found.", ephemeral=True)
            return
        
        # Initialize RSI scraper
        sc_verifier = RSIScraper()
        updated_count = 0
        error_count = 0
        
        nickname_settings = verification_db.get_forced_nickname_settings(interaction.guild.id)
        
        for user_id, sc_handle in verified_users:
            try:
                target_member = interaction.guild.get_member(user_id)
                if not target_member:
                    continue
                
                # Get fresh profile data
                profile_data = await sc_verifier.get_profile_data(sc_handle)
                if not profile_data:
                    print(f"❌ Could not fetch profile for {sc_handle}")
                    error_count += 1
                    continue
                
                # Extract organization rank (same logic as verification)
                display_title = None
                if 'organization' in profile_data and isinstance(profile_data['organization'], dict):
                    org_rank = profile_data['organization'].get('rank')
                    if org_rank:
                        display_title = org_rank
                
                # If no org rank, fall back to badge
                if not display_title:
                    display_title = (profile_data.get('badge') or 
                                   profile_data.get('display_title') or 
                                   profile_data.get('title'))
                
                # Calculate new nickname
                new_nickname = sc_handle
                if nickname_settings and nickname_settings.get('enabled'):
                    # Use format from settings
                    nickname_format = nickname_settings.get('format', '{rsi_handle}')
                    if display_title and '{display_title}' in nickname_format:
                        new_nickname = nickname_format.format(
                            username=target_member.display_name,
                            rsi_handle=sc_handle,
                            display_title=display_title
                        )
                    else:
                        new_nickname = nickname_format.format(
                            username=target_member.display_name,
                            rsi_handle=sc_handle
                        )
                else:
                    # Default format: {rsi_handle} | {display_title}
                    if display_title:
                        new_nickname = f"{sc_handle} | {display_title}"
                    else:
                        new_nickname = sc_handle
                
                # Update nickname if different
                if target_member.nick != new_nickname:
                    await target_member.edit(nick=new_nickname, reason=f"Nickname refresh by {interaction.user}")
                    print(f"✅ Updated nickname for {target_member}: {new_nickname}")
                    updated_count += 1
                    
                    # Update database with new display title
                    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                    cursor = conn.cursor()
                    cursor.execute("""
                        UPDATE verified_users 
                        SET display_title = %s 
                        WHERE user_id = %s
                    """, (display_title, user_id))
                    conn.commit()
                    cursor.close()
                    conn.close()
                
            except Exception as e:
                print(f"❌ Error refreshing nickname for {sc_handle}: {e}")
                error_count += 1
        
        # Send results
        embed = discord.Embed(
            title="🔄 Nickname Refresh Complete",
            description=f"**Updated:** {updated_count} users\n**Errors:** {error_count} users",
            color=0x00ff00 if error_count == 0 else 0xffaa00
        )
        embed.add_field(
            name="Refreshed By",
            value=interaction.user.mention,
            inline=True
        )
        
        if user:
            embed.add_field(
                name="Target User",
                value=user.mention,
                inline=True
            )
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        print(f"❌ Refresh nickname error: {e}")
        import traceback
        traceback.print_exc()
        await interaction.followup.send("❌ Error refreshing nicknames. Please try again.", ephemeral=True)

# Bot Manager: Reset Daily Lootbox Limits Command
@bot.tree.command(name="resetdaily", description="🔄 Bot Manager: Reset user's daily lootbox limits")
@app_commands.describe(
    user="User to reset daily limits for",
    lootbox_name="Specific lootbox to reset (optional - leave empty to reset all)"
)
async def reset_daily_limits_cmd(interaction: discord.Interaction, user: discord.Member, lootbox_name: str = None):
    """Reset a user's daily lootbox limits (Bot Managers only)"""
    # Check if user has administrator permissions or specific bot manager role
    member = interaction.guild.get_member(interaction.user.id) if interaction.guild else None
    if not member or not (member.guild_permissions.administrator or member.guild_permissions.manage_roles):
        await interaction.response.send_message("❌ Administrator or Manage Roles permissions required.", ephemeral=True)
        return

    if not interaction.guild:
        await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        from utils.lootbox_system import LootboxSystem
        lootbox_system = LootboxSystem(bot)
        
        lootbox_id = None
        if lootbox_name:
            # Find specific lootbox by name
            lootboxes = await lootbox_system.get_guild_lootboxes(interaction.guild.id)
            matching_lootbox = None
            for lootbox in lootboxes:
                if lootbox['name'].lower() == lootbox_name.lower():
                    matching_lootbox = lootbox
                    break
            
            if not matching_lootbox:
                await interaction.followup.send(f"❌ Lootbox '{lootbox_name}' not found.", ephemeral=True)
                return
            
            lootbox_id = matching_lootbox['id']

        # Reset the daily limits
        success = await lootbox_system.reset_daily_limit(user.id, interaction.guild.id, lootbox_id)
        
        if success:
            if lootbox_id:
                embed = discord.Embed(
                    title="✅ Daily Limit Reset",
                    description=f"Successfully reset daily limit for {user.mention} on lootbox **{lootbox_name}**",
                    color=0x00ff00
                )
            else:
                embed = discord.Embed(
                    title="✅ All Daily Limits Reset",
                    description=f"Successfully reset all daily lootbox limits for {user.mention}",
                    color=0x00ff00
                )
            embed.add_field(
                name="Reset By",
                value=interaction.user.mention,
                inline=True
            )
            embed.add_field(
                name="Guild",
                value=interaction.guild.name,
                inline=True
            )
            
            # Send notification to lifecycle channel
            try:
                lifecycle_channel = bot.get_channel(1328948377810894858)  # council-decrees channel
                if lifecycle_channel:
                    notif_embed = discord.Embed(
                        title="🔄 Daily Lootbox Limits Reset",
                        color=0x00ff00
                    )
                    notif_embed.add_field(
                        name="User",
                        value=f"{user.mention} ({user})",
                        inline=True
                    )
                    notif_embed.add_field(
                        name="Lootbox",
                        value=lootbox_name if lootbox_name else "All lootboxes",
                        inline=True
                    )
                    notif_embed.add_field(
                        name="Reset By",
                        value=f"{interaction.user.mention}",
                        inline=True
                    )
                    notif_embed.timestamp = datetime.now()
                    await lifecycle_channel.send(embed=notif_embed)
                    print(f"✅ Sent daily limit reset notification to lifecycle channel")
            except Exception as notif_error:
                print(f"❌ Error sending lifecycle notification: {notif_error}")
            
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send("❌ Failed to reset daily limits. Please try again.", ephemeral=True)

    except Exception as e:
        logger.error(f"Reset daily limits error: {e}")
        await interaction.followup.send("❌ Error resetting daily limits. Please try again.", ephemeral=True)

# Animation theme commands moved to isolated lootbox bot



# Crawl animation themes command
@bot.tree.command(name="crawl", description="🔍 Crawl Discord channels for animation themes")
@app_commands.describe(
    action="Action to perform",
    channel_url="Discord channel URL to crawl (optional)",
    theme_name="Specific theme name to search for (optional)"
)
async def crawl_animation_themes_cmd(interaction: discord.Interaction, action: str, channel_url: str = None, theme_name: str = None):
    """Crawl Discord channels for animation themes"""
    try:
        if action.lower() == "animation themes" or action.lower() == "themes":
            # Check permissions
            if not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message(
                    "❌ You need administrator permissions to use this command!", 
                    ephemeral=True
                )
                return

            await interaction.response.defer()

            # Basic crawl functionality - this can be expanded
            embed = discord.Embed(
                title="🔍 Animation Themes Crawler",
                description="Animation theme crawling functionality",
                color=0x5865f2
            )

            if channel_url:
                embed.add_field(name="Target Channel", value=channel_url, inline=False)
            if theme_name:
                embed.add_field(name="Search Term", value=theme_name, inline=False)

            embed.add_field(
                name="Available Actions", 
                value="• `animation themes` - Crawl for animation themes\n• `themes` - Same as animation themes", 
                inline=False
            )

            await interaction.followup.send(embed=embed)
        else:
            await interaction.response.send_message(
                "❌ Unknown crawl action. Use `animation themes` or `themes`", 
                ephemeral=True
            )
    except Exception as e:
        print(f"Crawl animation themes error: {e}")
        if not interaction.response.is_done():
            await interaction.response.send_message("❌ Crawl system error. Please try again.", ephemeral=True)
        else:
            await interaction.followup.send("❌ Crawl system error. Please try again.", ephemeral=True)

# Verification viewing commands
@bot.tree.command(name="verified-users", description="📋 Browse verified users with profile confirmation format (Admin only)")
async def verified_users_cmd(interaction: discord.Interaction):
    """Browse verified users with detailed RSI profile information"""
    # Check if user has administrator permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ This command requires administrator permissions.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    try:
        # Get all verified users from database
        database_url = os.environ.get('DATABASE_URL')
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        
        # Get verified users with display titles and verification details from both tables
        cur.execute("""
            SELECT DISTINCT user_id, sc_handle, display_title, verification_date as verified_at, verified_by, verification_method
            FROM verified_users 
            WHERE sc_handle IS NOT NULL
            UNION 
            SELECT DISTINCT user_id, rsi_handle as sc_handle, display_title, verified_at, verified_by, 'SCBot' as verification_method
            FROM sc_verifications 
            WHERE verified = true AND rsi_handle IS NOT NULL
            ORDER BY verified_at DESC
        """)
        verified_users = cur.fetchall()
        conn.close()
        
        if not verified_users:
            await interaction.followup.send("ℹ️ No verified users found in database.", ephemeral=True)
            return
        
        # Create initial embed with first user's profile
        first_user = verified_users[0]
        user_id, handle, display_title, verified_at, verified_by, verification_method = first_user
        
        # Get fresh profile data for the first user
        from utils.working_sc_verification import WorkingSCVerifier
        verifier = WorkingSCVerifier()
        profile_data = await verifier.get_profile_data(handle)
        await verifier.close()
        
        # Create the profile confirmation format with 2 embeds like SCBot
        # 1. Question embed (above profile)
        confirmation_embed = discord.Embed(
            description="<:0btn:1403283903648764001> Browse [verified](https://discord.com/channels/872042429472178208/1383191739010908270) users",
            color=0x2b2d31
        )
        
        # 2. Profile embed (main content)
        profile_embed = await create_profile_confirmation_embed(user_id, handle, profile_data, interaction.guild, verified_by, verification_method, verified_at)
        
        # Create dropdown view
        view = VerifiedUsersView(verified_users, interaction.guild)
        
        await interaction.followup.send(embeds=[confirmation_embed, profile_embed], view=view, ephemeral=True)
        
    except Exception as e:
        logger.error(f"❌ Error in verified users command: {e}")
        await interaction.followup.send(f"❌ Error retrieving verified users: {str(e)}", ephemeral=True)

@bot.tree.command(name="find-verification", description="🔍 Find verification by RSI handle or Discord user")
@app_commands.describe(
    rsi_handle="RSI handle to search for",
    discord_user="Discord user to search for"
)
async def find_verification_cmd(interaction: discord.Interaction, rsi_handle: str = None, discord_user: discord.Member = None):
    """Find verification by RSI handle or Discord user"""
    try:
        if not rsi_handle and not discord_user:
            await interaction.response.send_message("❌ Please provide either an RSI handle or Discord user.", ephemeral=True)
            return

        import psycopg2

        # Get database connection using correct environment variable
        conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
        cursor = conn.cursor()

        if rsi_handle:
            # Search by RSI handle
            cursor.execute("""
                SELECT user_id, sc_handle, verification_date 
                FROM verified_users 
                WHERE sc_handle ILIKE %s
            """, (f"%{rsi_handle}%",))
        else:
            # Search by Discord user
            cursor.execute("""
                SELECT user_id, sc_handle, verification_date 
                FROM verified_users 
                WHERE user_id = %s
            """, (discord_user.id,))

        result = cursor.fetchone()
        cursor.close()
        conn.close()

        if not result:
            search_term = rsi_handle if rsi_handle else discord_user.display_name
            embed = discord.Embed(
                title="🔍 Verification Search",
                description=f"No verification found for: **{search_term}**",
                color=0xff6b6b
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        user_id, sc_handle, verification_date = result

        try:
            user = bot.get_user(user_id)
            username = user.display_name if user else f"Unknown User"
        except:
            username = "Unknown User"

        verified_date = verification_date.strftime("%B %d, %Y at %I:%M %p") if verification_date else "Unknown"

        embed = discord.Embed(
            title="🔍 Verification Found",
            color=0x00ff00
        )

        embed.add_field(
            name="RSI Handle",
            value=f"@{sc_handle}",
            inline=True
        )

        embed.add_field(
            name="Discord User", 
            value=f"{username}\nID: {user_id}",
            inline=True
        )

        embed.add_field(
            name="Status",
            value="Verified",
            inline=True
        )

        embed.add_field(
            name="Verified Date",
            value=verified_date,
            inline=False
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    except Exception as e:
        print(f"Find verification command error: {e}")
        await interaction.response.send_message("❌ Error searching for verification.", ephemeral=True)

# Comprehensive Star Citizen Ship Commands with StarCitizen API Integration
@bot.tree.command(name="ship-search", description="Search Star Citizen ships and vehicles from the complete RSI pledge store database")
@app_commands.describe(ship_name="Name of the ship to search for (e.g., 'Carrack', 'Aurora', 'Cutlass')")
async def ship_search_command(interaction: discord.Interaction, ship_name: str):
    """Search for Star Citizen ships and display their information"""
    
    # Defer the response since ship search might take time
    await interaction.response.defer()
    
    try:
        # Search for ships using the comprehensive ship database
        ships = await rsi_ship_db.search_ships(ship_name, limit=10)
        
        if not ships:
            # No ships found
            embed = discord.Embed(
                title="🔍 Ship Search Results",
                description=f"No ships found matching **{ship_name}**.\n\nTry searching with:\n• Ship name (e.g., 'Carrack', 'Aurora')\n• Manufacturer (e.g., 'Anvil', 'Origin')\n• Partial names (e.g., 'Cut' for Cutlass)",
                color=0xFF6B6B
            )
            embed.set_footer(text="Star Citizen Ship Database")
            await interaction.followup.send(embed=embed)
            return
        
        # Use enhanced navigation system for all results
        from utils.ship_navigation_view import ShipNavigationView
        
        # Create navigation view for ships
        ship_view = ShipNavigationView(ships, 0, interaction.user.id)
        current_ship = ships[0]
        
        # Get images for first ship
        ship_view.ship_images = await ship_view.get_ship_images(current_ship)
        
        # Create enhanced embed
        embed, _ = await enhanced_ship_embed_system.create_detailed_ship_embed(
            current_ship, 
            interaction.user
        )
        
        # Update embed with navigation info
        embed.title = f"🚀 {current_ship.get('name', 'Unknown Ship')} (1/{len(ships)})"
        
        # Set first image if available
        if ship_view.ship_images:
            embed.set_image(url=ship_view.ship_images[0])
            if len(ship_view.ship_images) > 1:
                embed.add_field(
                    name="📸 Images",
                    value=f"Image 1/{len(ship_view.ship_images)}",
                    inline=True
                )
        
        # Update button states
        ship_view.update_button_states()
        
        message = await interaction.followup.send(embed=embed, view=ship_view)
        ship_view.message = message
        
    except Exception as e:
        logger.error(f"❌ Error in ship search command: {e}")
        
        # Error embed
        embed = discord.Embed(
            title="❌ Ship Search Error",
            description="An error occurred while searching for ships. Please try again later.",
            color=0xFF6B6B
        )
        embed.add_field(
            name="Troubleshooting",
            value="• Check your spelling\n• Try a shorter search term\n• Use ship manufacturer names",
            inline=False
        )
        embed.set_footer(text="Star Citizen Ship Database")
        
        await interaction.followup.send(embed=embed)

@bot.tree.command(name="ship", description="Browse Star Citizen ships by manufacturer with interactive dropdown selection")
async def ship_command(interaction: discord.Interaction):
    """Browse ships by manufacturer selection"""
    try:
        # Don't defer, respond immediately to avoid timeout
        await show_manufacturer_selection(interaction)
    except Exception as e:
        logger.error(f"❌ Error in ship command: {e}")
        
        # Try to respond if we haven't already
        embed = discord.Embed(
            title="❌ Ship Browser Error",
            description="An error occurred while loading the ship browser. Please try again later.",
            color=0xFF6B6B
        )
        embed.add_field(
            name="Alternative",
            value="You can still search for specific ships using `/ship-search search_name:YourShip`",
            inline=False
        )
        embed.set_footer(text="Star Citizen Ship Database")
        
        try:
            if not interaction.response.is_done():
                await interaction.response.send_message(embed=embed, ephemeral=True)
            else:
                await interaction.followup.send(embed=embed, ephemeral=True)
        except:
            pass  # If we can't respond, just log the error

@bot.tree.command(name="vehicle", description="Browse Star Citizen ground vehicles with interactive selection")
async def vehicle_command(interaction: discord.Interaction):
    """Browse ground vehicles by manufacturer selection"""
    try:
        await interaction.response.defer()
        
        # Get all vehicles from database
        vehicles = await get_all_vehicles()
        
        if not vehicles:
            embed = discord.Embed(
                title="❌ No Vehicles Found",
                description="No ground vehicles found in the database. The database may need to be populated.",
                color=0xFF6B6B
            )
            embed.add_field(
                name="Available Commands",
                value="Try using `/ship-search search_name:vehicle search_type:Vehicles Only` to search for vehicles",
                inline=False
            )
            embed.set_footer(text="Star Citizen Vehicle Database")
            await interaction.followup.send(embed=embed)
            return
        
        # Group vehicles by manufacturer
        vehicle_manufacturers = {}
        for vehicle in vehicles:
            manufacturer_code = vehicle.get('manufacturer_code', 'UNKN')
            manufacturer_names = {
                'GRIN': 'Greycat Industrial',
                'TMBL': 'Tumbril Land Systems', 
                'RSI': 'Roberts Space Industries',
                'ORIG': 'Origin Jumpworks'
            }
            manufacturer_name = manufacturer_names.get(manufacturer_code, 'Unknown')
            
            if manufacturer_name not in vehicle_manufacturers:
                vehicle_manufacturers[manufacturer_name] = []
            vehicle_manufacturers[manufacturer_name].append(vehicle)
        
        # Create manufacturer selection embed
        embed = discord.Embed(
            title="🚗 Star Citizen Ground Vehicles",
            description="Select a manufacturer to browse their ground vehicle lineup.",
            color=0x00B4D8,
            timestamp=datetime.now(timezone.utc)
        )
        
        manufacturer_info = ""
        total_vehicles = 0
        for manufacturer, manufacturer_vehicles in vehicle_manufacturers.items():
            vehicle_count = len(manufacturer_vehicles)
            total_vehicles += vehicle_count
            manufacturer_info += f"🏭 **{manufacturer}**: {vehicle_count} vehicles\n"
        
        embed.add_field(name="🌟 Available Manufacturers", value=manufacturer_info, inline=False)
        embed.add_field(name="📊 Database Stats", value=f"**Total Vehicles**: {total_vehicles}", inline=True)
        embed.set_footer(text="Star Citizen Vehicle Database • CARTEL", icon_url="https://robertsspaceindustries.com/favicon.ico")
        
        # Create view with manufacturer selection
        view = VehicleManufacturerSelectionView(vehicle_manufacturers)
        await interaction.followup.send(embed=embed, view=view)
        
    except Exception as e:
        logger.error(f"❌ Error in vehicle command: {e}")
        
        embed = discord.Embed(
            title="❌ Vehicle Browser Error",
            description="An error occurred while loading the vehicle browser. Please try again later.",
            color=0xFF6B6B
        )
        embed.add_field(
            name="Alternative",
            value="Try using `/ship-search search_name:vehicle search_type:Vehicles Only`",
            inline=False
        )
        embed.set_footer(text="Star Citizen Vehicle Database")
        await interaction.followup.send(embed=embed)

async def get_starcitizen_api_data(endpoint: str) -> Optional[Dict]:
    """Get data from starcitizen-api.com using credentials"""
    try:
        api_key = os.getenv('STARCITIZEN_API_KEY')
        backup_key = os.getenv('BACKUPSTARKEY')
        
        if not api_key and not backup_key:
            logger.warning("⚠️ STARCITIZEN_API_KEY and BACKUPSTARKEY not found")
            return None
        
        # Use primary key first, then backup
        keys_to_try = [api_key, backup_key] if api_key else [backup_key]
        
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            
            for key in keys_to_try:
                if not key:
                    continue
                    
                # Try the correct API format based on documentation
                base_urls = [
                    f"https://api.starcitizen-api.com/{key}/v1/auto/{endpoint}",
                    f"https://api.starcitizen-api.com/{key}/v1/cache/{endpoint}",
                    f"https://api.starcitizen-api.com/{key}/v1/live/{endpoint}"
                ]
                
                headers = {
                    'User-Agent': 'CARTEL-Discord-Bot/1.0',
                    'Accept': 'application/json'
                }
                
                for url in base_urls:
                    try:
                        async with session.get(url, headers=headers) as resp:
                            if resp.status == 200:
                                data = await resp.json()
                                if data and data.get('success'):
                                    logger.info(f"✅ StarCitizen API success with {key[:8]}... for {endpoint}")
                                    return data
                            elif resp.status != 404:
                                logger.warning(f"⚠️ StarCitizen API returned status {resp.status} for {url}")
                    except Exception as e:
                        continue
            
            logger.warning(f"⚠️ All StarCitizen API endpoints failed for {endpoint}")
            return None
                    
    except Exception as e:
        logger.error(f"❌ Error fetching from StarCitizen API: {e}")
        return None

async def get_pledge_store_ship_images(ship_name: str) -> List[str]:
    """Get ship images from RSI pledge store and various sources"""
    images = []
    
    try:
        # First try to get images from StarCitizen API
        api_data = await get_starcitizen_api_data(f"ships")
        if api_data and api_data.get('success') and api_data.get('data'):
            # Search for the ship in the API data
            for ship in api_data['data']:
                if ship.get('name', '').lower() == ship_name.lower():
                    ship_data = ship
                    
                    # Add media images from API
                    if ship_data.get('media'):
                        for media in ship_data['media']:
                            # Try different URL formats from RSI
                            if media.get('source_url'):
                                images.append(media['source_url'])
                            elif media.get('urls'):
                                for url_type, url in media['urls'].items():
                                    if url and url.startswith('/media/'):
                                        full_url = f"https://robertsspaceindustries.com{url}"
                                        images.append(full_url)
                    
                    # Add gallery images
                    if ship_data.get('images'):
                        for img in ship_data['images']:
                            if isinstance(img, str) and img.startswith('/media/'):
                                full_url = f"https://robertsspaceindustries.com{img}"
                                images.append(full_url)
                            elif isinstance(img, str):
                                images.append(img)
                    break
                
            # Add pledge store specific images
            if ship_data.get('pledge_url'):
                # Try to scrape pledge store page for additional images
                pledge_images = await scrape_pledge_store_images(ship_data['pledge_url'])
                images.extend(pledge_images)
        
        # Fallback to Star Citizen Tools Wiki
        wiki_images = await get_ship_images_from_wiki(ship_name)
        images.extend(wiki_images)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_images = []
        for img in images:
            if img not in seen:
                seen.add(img)
                unique_images.append(img)
        
        logger.info(f"✅ Found {len(unique_images)} images for {ship_name}")
        return unique_images[:10]  # Limit to 10 images max
        
    except Exception as e:
        logger.error(f"❌ Error getting ship images for {ship_name}: {e}")
        return []

async def scrape_pledge_store_images(pledge_url: str) -> List[str]:
    """Enhanced scraping of images from RSI pledge store page"""
    images = []
    
    try:
        # Import the enhanced crawler
        from rsi_pledge_store_crawler import RSIPledgeStoreCrawler
        
        crawler = RSIPledgeStoreCrawler()
        try:
            ship_data = await crawler.crawl_ship_page(pledge_url)
            if ship_data and ship_data.get('images'):
                images.extend(ship_data['images'])
        finally:
            await crawler.close()
            
        # Fallback to basic scraping if crawler fails
        if not images:
            timeout = aiohttp.ClientTimeout(total=30)
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache'
            }
            
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(pledge_url, headers=headers) as resp:
                    if resp.status == 200:
                        from bs4 import BeautifulSoup
                        html = await resp.text()
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # Enhanced image selectors matching RSI structure
                        image_selectors = [
                            '.swiper-slide img',  # Swiper carousel images
                            '.orion-c-slideShow_slide img',  # Slideshow images
                            '.a-image__img',  # Image component images
                            'img[src*="media"]',
                            'img[src*="/i/"]',  # RSI image service paths
                            'img[data-src*="media"]',
                            '.gallery img',
                            '.hero-image img',
                            '.ship-image img',
                            '.concept-image img',
                            '.js-gallery-image',
                            '.pledge-image',
                            'img[class*="ship"]',
                            'img[class*="gallery"]',
                            'img[loading="lazy"]'  # Lazy loaded images
                        ]
                        
                        found_images = set()
                        for selector in image_selectors:
                            imgs = soup.select(selector)
                            for img in imgs:
                                src = img.get('src') or img.get('data-src') or img.get('data-original')
                                if src:
                                    if src.startswith('/'):
                                        src = f"https://robertsspaceindustries.com{src}"
                                    
                                                    # Enhanced filtering for ship-related images
                                    if (any(keyword in src.lower() for keyword in ['media', 'ship', 'concept', 'gallery', '/i/', 'pledge', 'resize(']) 
                                        and not any(exclude in src.lower() for exclude in ['thumb', 'icon', 'logo', 'favicon'])
                                        and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp'])
                                        and src not in found_images):
                                        found_images.add(src)
                                        images.append(src)
                        
                        logger.info(f"✅ Scraped {len(images)} images from pledge store")
                    
    except Exception as e:
        logger.warning(f"⚠️ Error scraping pledge store images: {e}")
    
    return images

async def get_ship_images_from_wiki(ship_name: str) -> List[str]:
    """Get ship images from Star Citizen Tools wiki"""
    images = []
    
    try:
        # Search for ship on Star Citizen Tools wiki
        search_url = f"https://starcitizen.tools/api.php"
        params = {
            'action': 'query',
            'format': 'json',
            'list': 'search',
            'srsearch': ship_name,
            'srlimit': 5
        }
        
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(search_url, params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get('query', {}).get('search'):
                        for result in data['query']['search'][:3]:  # Check top 3 results
                            page_images = await get_wiki_page_images(result['title'])
                            images.extend(page_images)
        
        logger.info(f"✅ Found {len(images)} wiki images for {ship_name}")
        
    except Exception as e:
        logger.warning(f"⚠️ Error getting wiki images: {e}")
    
    return images

async def get_wiki_page_images(page_title: str) -> List[str]:
    """Get images from a specific wiki page"""
    images = []
    
    try:
        # Get page images
        images_url = f"https://starcitizen.tools/api.php"
        params = {
            'action': 'query',
            'format': 'json',
            'titles': page_title,
            'prop': 'images',
            'imlimit': 20
        }
        
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(images_url, params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    pages = data.get('query', {}).get('pages', {})
                    for page_data in pages.values():
                        if page_data.get('images'):
                            for img in page_data['images'][:10]:  # Limit to 10 images per page
                                img_title = img['title']
                                if any(ext in img_title.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                                    # Get the actual image URL
                                    img_url = await get_wiki_image_url(img_title)
                                    if img_url:
                                        images.append(img_url)
        
    except Exception as e:
        logger.warning(f"⚠️ Error getting page images: {e}")
    
    return images

async def get_wiki_image_url(image_title: str) -> Optional[str]:
    """Get the actual URL for a wiki image"""
    try:
        url = f"https://starcitizen.tools/api.php"
        params = {
            'action': 'query',
            'format': 'json',
            'titles': image_title,
            'prop': 'imageinfo',
            'iiprop': 'url'
        }
        
        timeout = aiohttp.ClientTimeout(total=15)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, params=params) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    pages = data.get('query', {}).get('pages', {})
                    for page_data in pages.values():
                        if page_data.get('imageinfo'):
                            return page_data['imageinfo'][0]['url']
        
    except Exception as e:
        logger.warning(f"⚠️ Error getting image URL: {e}")
    
    return None

async def get_manufacturers() -> List[Dict]:
    """Get all ship manufacturers from database with proper code mapping"""
    try:
        from utils.database_connection import get_db_connection
        
        # Create mapping between manufacturer codes used in ships table and manufacturer names
        manufacturer_code_mapping = {
            'AEGS': 'aegis',
            'ANVL': 'anvil', 
            'CNOU': 'consolidated-outland',
            'CRUS': 'crusader',
            'DRAK': 'drake',
            'GRIN': 'greycat',
            'KRIG': 'kruger',
            'MISC': 'misc',
            'ORIG': 'origin',
            'RSI': 'rsi',
            'TMBL': 'tumbril'
        }
        
        async with get_db_connection() as conn:
            # Get ship counts by manufacturer from comprehensive ships table
            ship_counts_result = await conn.fetch("""
                SELECT manufacturer, COUNT(*) as ship_count 
                FROM rsi_comprehensive_ships 
                GROUP BY manufacturer
            """)
            
            # Map manufacturer names to the codes used in get_ships_by_manufacturer
            manufacturer_to_code_mapping = {
                'Aegis Dynamics': 'aegis',
                'Anvil Aerospace': 'anvil', 
                'Consolidated Outland': 'consolidated-outland',
                'Crusader Industries': 'crusader',
                'Drake Interplanetary': 'drake',
                'Greycat Industrial': 'greycat',
                'Kruger Intergalactic': 'kruger',
                'MISC': 'misc',
                'Origin Jumpworks': 'origin',
                'Roberts Space Industries': 'rsi',
                'Tumbril Land Systems': 'tumbril',
                'Banu': 'banu',
                'Esperia': 'esperia',
                'Aopoa': 'aopoa',
                'Argo Astronautics': 'argo',
                'Vanduul': 'vanduul'
            }
            
            ship_counts = {}
            for row in ship_counts_result:
                manufacturer_name = row['manufacturer']
                manufacturer_code = manufacturer_to_code_mapping.get(manufacturer_name, manufacturer_name.lower().replace(' ', '-'))
                ship_counts[manufacturer_code] = row['ship_count']
            
            # Get manufacturers from comprehensive ships data
            rows = await conn.fetch("""
                SELECT DISTINCT manufacturer as name
                FROM rsi_comprehensive_ships 
                ORDER BY manufacturer
            """)
            
            manufacturers = []
            for row in rows:
                manufacturer_name = row['name']
                manufacturer_code = manufacturer_to_code_mapping.get(manufacturer_name, manufacturer_name.lower().replace(' ', '-'))
                ship_count = ship_counts.get(manufacturer_code, 0)
                if ship_count > 0:  # Only include manufacturers with ships
                    manufacturers.append({
                        "name": manufacturer_name,
                        "code": manufacturer_code, 
                        "logo": f"https://starcitizen.tools/images/thumb/b/bb/{manufacturer_name.replace(' ', '_')}_logo.svg/120px-{manufacturer_name.replace(' ', '_')}_logo.svg.png",
                        "ship_count": ship_count
                    })
            
            # Sort by ship count descending
            manufacturers.sort(key=lambda x: x['ship_count'], reverse=True)
            
            if manufacturers:
                logger.info(f"✅ Loaded {len(manufacturers)} manufacturers with {sum(m['ship_count'] for m in manufacturers)} total ships")
                return manufacturers
                
    except Exception as e:
        logger.warning(f"⚠️ Error loading manufacturers from database: {e}")
    
    # If database fails, return empty list - scraper will populate it
    logger.warning("⚠️ No manufacturers found in database - run RSI scraper to populate data")
    return []

async def get_ships_by_manufacturer(manufacturer_code: str) -> List[Dict]:
    """Get ships for a specific manufacturer from database with proper code mapping"""
    try:
        from utils.database_connection import get_db_connection
        
        # Map manufacturer codes to full names used in database
        manufacturer_name_mapping = {
            'aegis': 'Aegis Dynamics',
            'anvil': 'Anvil Aerospace', 
            'consolidated-outland': 'Consolidated Outland',
            'crusader': 'Crusader Industries',
            'drake': 'Drake Interplanetary',
            'greycat': 'Greycat Industrial',
            'kruger': 'Kruger Intergalactic',
            'misc': 'MISC',
            'origin': 'Origin Jumpworks',
            'rsi': 'Roberts Space Industries',
            'tumbril': 'Tumbril Land Systems',
            'banu': 'Banu',
            'esperia': 'Esperia',
            'aopoa': 'Aopoa',
            'argo': 'Argo Astronautics',
            'vanduul': 'Vanduul'
        }
        
        # Get the full manufacturer name for database lookup
        manufacturer_name = manufacturer_name_mapping.get(manufacturer_code, manufacturer_code)
        
        async with get_db_connection() as conn:
            rows = await conn.fetch("""
                SELECT s.*, 
                       ARRAY_AGG(si.image_url ORDER BY si.sort_order) as images
                FROM rsi_comprehensive_ships s 
                LEFT JOIN rsi_ship_images si ON s.ship_id = si.ship_id
                WHERE s.manufacturer ILIKE $1 
                GROUP BY s.id, s.name, s.type, s.size, s.price_usd, s.concept, 
                         s.length, s.beam, s.height, s.crew_min, s.crew_max, s.cargo_capacity, 
                         s.description, s.store_url, s.flight_ready
                ORDER BY s.concept ASC, s.price_usd ASC
            """, manufacturer_name)
            
            ships = []
            for row in rows:
                ship_data = {
                    "name": row['name'],
                    "type": row['type'],
                    "size": row['size'],
                    "price": float(row['price_usd']) if row['price_usd'] else None,
                    "price_usd": float(row['price_usd']) if row['price_usd'] else None,
                    "concept": row['concept'],
                    "flight_ready": row['flight_ready'],
                    "length": float(row['length']) if row['length'] else None,
                    "beam": float(row['beam']) if row['beam'] else None,
                    "height": float(row['height']) if row['height'] else None,
                    "crew_min": row['crew_min'],
                    "crew_max": row['crew_max'],
                    "cargo_capacity": row['cargo_capacity'],
                    "description": row['description'],
                    "pledge_url": row['store_url'],
                    "store_url": row['store_url'],
                    "images": [img for img in row['images'] if img] if row['images'] else []
                }
                ships.append(ship_data)
            
            if ships:
                logger.info(f"✅ Loaded {len(ships)} ships for {manufacturer_code} ({manufacturer_name}) from database")
                return ships
                
    except Exception as e:
        logger.warning(f"⚠️ Error loading ships from database: {e}")
    
    # If database fails, return empty list - scraper will populate it
    logger.warning(f"⚠️ No ships found for {manufacturer_code} - run RSI scraper to populate data")
    return []

async def search_vehicles(vehicle_name: str) -> List[Dict]:
    """Search vehicles in the database"""
    try:
        from utils.database_connection import get_db_connection
        
        async with get_db_connection() as conn:
            rows = await conn.fetch("""
                SELECT v.*, 
                       ARRAY_AGG(vi.image_url ORDER BY vi.order_index) as images
                FROM vehicles v 
                LEFT JOIN vehicle_images vi ON v.id = vi.vehicle_id
                WHERE LOWER(v.name) LIKE LOWER($1) 
                   OR LOWER(v.vehicle_type) LIKE LOWER($1)
                   OR LOWER(v.manufacturer_code) IN (
                       SELECT LOWER(code) FROM (VALUES 
                           ('GRIN'), ('TMBL'), ('RSI'), ('ORIG')
                       ) AS m(code) WHERE LOWER(code) LIKE LOWER($1)
                   )
                GROUP BY v.id
                ORDER BY v.name
                LIMIT 10
            """, f"%{vehicle_name}%")
            
            return [dict(row) for row in rows] if rows else []
            
    except Exception as e:
        logger.error(f"❌ Error searching vehicles: {e}")
        return []

async def get_all_vehicles() -> List[Dict]:
    """Get all vehicles from the database"""
    try:
        from utils.database_connection import get_db_connection
        
        async with get_db_connection() as conn:
            rows = await conn.fetch("""
                SELECT v.*, 
                       ARRAY_AGG(vi.image_url ORDER BY vi.order_index) as images
                FROM vehicles v 
                LEFT JOIN vehicle_images vi ON v.id = vi.vehicle_id
                GROUP BY v.id
                ORDER BY v.manufacturer_code, v.name
            """)
            
            return [dict(row) for row in rows] if rows else []
            
    except Exception as e:
        logger.error(f"❌ Error getting all vehicles: {e}")
        return []

class VehicleManufacturerSelectionView(discord.ui.View):
    """View for selecting vehicle manufacturer"""
    
    def __init__(self, vehicle_manufacturers: Dict[str, List[Dict]]):
        super().__init__(timeout=300)
        self.vehicle_manufacturers = vehicle_manufacturers
        
        # Create manufacturer dropdown
        self.manufacturer_select = VehicleManufacturerSelect(vehicle_manufacturers)
        self.add_item(self.manufacturer_select)

class VehicleManufacturerSelect(discord.ui.Select):
    """Dropdown for selecting vehicle manufacturer"""
    
    def __init__(self, vehicle_manufacturers: Dict[str, List[Dict]]):
        self.vehicle_manufacturers = vehicle_manufacturers
        
        # Create manufacturer options
        options = []
        manufacturer_logos = {
            'Greycat Industrial': '🏭',
            'Tumbril Land Systems': '🚛',
            'Roberts Space Industries': '🚀',
            'Origin Jumpworks': '✨'
        }
        
        for manufacturer, vehicles in vehicle_manufacturers.items():
            emoji = manufacturer_logos.get(manufacturer, '🏢')
            vehicle_count = len(vehicles)
            options.append(discord.SelectOption(
                label=manufacturer,
                value=manufacturer,
                description=f"{vehicle_count} ground vehicles available",
                emoji=emoji
            ))
        
        super().__init__(
            placeholder="Choose a manufacturer to browse vehicles...",
            options=options,
            min_values=1,
            max_values=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        selected_manufacturer = self.values[0]
        vehicles = self.vehicle_manufacturers.get(selected_manufacturer, [])
        
        if not vehicles:
            await interaction.followup.send("❌ No vehicles found for this manufacturer.", ephemeral=True)
            return
        
        # Create vehicles list embed
        embed = discord.Embed(
            title=f"🚗 {selected_manufacturer} Vehicles",
            description=f"Available ground vehicles from {selected_manufacturer}",
            color=0x00B4D8,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Add vehicle summary
        vehicle_list = ""
        for vehicle in vehicles:
            name = vehicle.get('name', 'Unknown')
            price = f"${vehicle.get('price')}" if vehicle.get('price') else "TBD"
            status = "🎨" if vehicle.get('concept', False) else "✅"
            vehicle_list += f"{status} **{name}** - {price}\n"
        
        embed.add_field(name="Available Vehicles", value=vehicle_list, inline=False)
        embed.set_footer(text=f"{selected_manufacturer} • CARTEL Vehicle Database", icon_url="https://robertsspaceindustries.com/favicon.ico")
        
        # Create view for vehicle selection
        view = VehicleSelectionView(vehicles, selected_manufacturer)
        await interaction.followup.send(embed=embed, view=view)

async def get_ship_details(ship_name: str) -> Optional[Dict]:
    """Get detailed information for a specific ship from database"""
    try:
        from utils.database_connection import get_db_connection
        
        async with get_db_connection() as conn:
            # Search by exact name or partial match
            row = await conn.fetchrow("""
                SELECT s.*, 
                       ARRAY_AGG(si.image_url ORDER BY si.order_index) as images,
                       ARRAY_AGG(ss.spec_name || ': ' || ss.spec_value) as specifications
                FROM ships s 
                LEFT JOIN ship_images si ON s.id = si.ship_id
                LEFT JOIN ship_specifications ss ON s.id = ss.ship_id
                WHERE LOWER(s.name) = LOWER($1) OR LOWER(s.name) LIKE LOWER($2)
                GROUP BY s.id
                LIMIT 1
            """, ship_name, f"%{ship_name}%")
            
            if row:
                ship_data = {
                    "name": row['name'],
                    "manufacturer": row['manufacturer_code'],
                    "type": row['ship_type'],
                    "size": row['size'],
                    "price": float(row['price']) if row['price'] else None,
                    "concept": row['concept'],
                    "length": float(row['length']) if row['length'] else None,
                    "beam": float(row['beam']) if row['beam'] else None,
                    "height": float(row['height']) if row['height'] else None,
                    "crew": row['crew'],
                    "cargo_capacity": row['cargo_capacity'],
                    "description": row['description'],
                    "pledge_url": row['pledge_url'],
                    "images": [img for img in row['images'] if img] if row['images'] else [],
                    "specifications": [spec for spec in row['specifications'] if spec and spec != ': '] if row['specifications'] else []
                }
                logger.info(f"✅ Found ship details for {ship_name} from database")
                return ship_data
                
    except Exception as e:
        logger.warning(f"⚠️ Error loading ship details from database: {e}")
    
    logger.warning(f"⚠️ Ship '{ship_name}' not found in database")
    return None

async def show_manufacturer_selection(interaction):
    """Show manufacturer selection dropdown"""
    manufacturers = await get_manufacturers()
    
    embed = discord.Embed(
        title="🚀 Star Citizen Ship Pledge Store",
        description="Select a manufacturer to browse their ships, or search for a specific ship using `/ship-search ship_name:YourShip`",
        color=0x00B4D8,
        timestamp=datetime.now(timezone.utc)
    )
    
    if manufacturers:
        embed.add_field(
            name="🏭 Available Manufacturers",
            value=f"Browse ships from {len(manufacturers)} different manufacturers including concept ships, variants, and limited editions.",
            inline=False
        )
    else:
        embed.add_field(
            name="⚠️ Database Loading",
            value="Ship database is being populated from RSI pledge store. Please wait a few minutes and try again.",
            inline=False
        )
    
    embed.add_field(
        name="💰 Features",
        value="• Official pledge store prices\n• High-resolution images\n• Ship specifications\n• CCU upgrade paths\n• Concept ship status",
        inline=True
    )
    
    embed.add_field(
        name="🎨 Gallery",
        value="• Manufacturer logos\n• In-game screenshots\n• Concept art\n• Technical drawings\n• Interior layouts",
        inline=True
    )
    
    embed.set_footer(text="CARTEL Ship Database • Powered by starcitizen-api.com", icon_url="https://robertsspaceindustries.com/favicon.ico")
    embed.set_thumbnail(url="https://i.ibb.co/k635DYBT/000bannersc.jpg")
    
    # Create manufacturer selection view
    view = ManufacturerSelectionView(manufacturers)
    
    # Respond to the interaction
    if not interaction.response.is_done():
        await interaction.response.send_message(embed=embed, view=view)
    else:
        await interaction.followup.send(embed=embed, view=view)

async def display_ship_details(interaction, ship_data: Dict):
    """Display detailed ship information with enhanced image gallery and specifications"""
    ship_name = ship_data.get('name', 'Unknown Ship')
    manufacturer = ship_data.get('manufacturer', 'Unknown')
    
    # Get comprehensive images from all sources
    comprehensive_images = await get_pledge_store_ship_images(ship_name)
    
    # Use orange color for concept ships, blue for flight ready
    color = 0xFF6B35 if ship_data.get('concept', False) else 0x00B4D8
    
    embed = discord.Embed(
        title=f"🚀 {ship_name}",
        description=ship_data.get('description', ship_data.get('type', 'Multi-role spacecraft')),
        color=color,
        timestamp=datetime.now(timezone.utc)
    )
    
    # Enhanced pricing display
    price_text = "Not Currently Sold"
    if ship_data.get('price'):
        price_text = f"${ship_data['price']:,}"
    elif ship_data.get('msrp'):
        price_text = f"${ship_data['msrp']:,}"
    elif ship_data.get('pledge_cost'):
        price_text = f"${ship_data['pledge_cost']:,}"
    
    embed.add_field(name="💰 Pledge Store Price", value=price_text, inline=True)
    
    # Enhanced specifications
    if ship_data.get('length'):
        embed.add_field(name="📏 Length", value=f"{ship_data['length']}m", inline=True)
    if ship_data.get('beam'):
        embed.add_field(name="📐 Beam", value=f"{ship_data['beam']}m", inline=True)
    if ship_data.get('height'):
        embed.add_field(name="📐 Height", value=f"{ship_data['height']}m", inline=True)
    
    # Crew information
    crew_text = "Unknown"
    if ship_data.get('crew'):
        crew_text = str(ship_data['crew'])
    elif ship_data.get('max_crew'):
        crew_text = str(ship_data['max_crew'])
    embed.add_field(name="👥 Crew", value=crew_text, inline=True)
    
    # Ship type and size
    if ship_data.get('type'):
        embed.add_field(name="🎯 Role", value=ship_data['type'], inline=True)
    if ship_data.get('size'):
        embed.add_field(name="📊 Size", value=ship_data['size'], inline=True)
    
    # Additional specifications
    if ship_data.get('cargo_capacity'):
        embed.add_field(name="📦 Cargo", value=f"{ship_data['cargo_capacity']} SCU", inline=True)
    
    # Enhanced concept status with pledge store link
    concept_status = ship_data.get('concept', False)
    if concept_status:
        status_text = "⚠️ **Concept Ship** - In Development\nNot yet available in-game"
        if ship_data.get('pledge_url'):
            status_text += f"\n[📺 View in Pledge Store]({ship_data['pledge_url']})"
        embed.add_field(name="🛠️ Development Status", value=status_text, inline=False)
    else:
        status_text = "**Flight Ready** - Available in Alpha PU"
        if ship_data.get('pledge_url'):
            status_text += f"\n[🛒 Purchase from Pledge Store]({ship_data['pledge_url']})"
        embed.add_field(name="✅ Development Status", value=status_text, inline=False)
    
    # Add gallery information
    if comprehensive_images:
        embed.add_field(
            name="🖼️ Image Gallery", 
            value=f"**{len(comprehensive_images)} images available**\nConcept art, in-game screenshots, and official renders\nUse the navigation buttons below to browse", 
            inline=False
        )
    
    # Set main image from comprehensive collection
    if comprehensive_images:
        embed.set_image(url=comprehensive_images[0])
    elif ship_data.get('images') and len(ship_data['images']) > 0:
        embed.set_image(url=ship_data['images'][0])
    elif ship_data.get('media') and len(ship_data['media']) > 0:
        embed.set_image(url=ship_data['media'][0]['source_url'])
    
    # Get manufacturer logo for thumbnail
    manufacturers = await get_manufacturers()
    manufacturer_logo = None
    for mfr in manufacturers:
        if mfr['name'].lower() == manufacturer.lower() or mfr['code'].lower() == manufacturer.lower():
            manufacturer_logo = mfr.get('logo')
            break
    
    if manufacturer_logo:
        embed.set_thumbnail(url=manufacturer_logo)
    
    # Enhanced footer with manufacturer info
    embed.set_footer(
        text=f"Manufactured by {manufacturer} • CARTEL Ship Database • Images from RSI & Community", 
        icon_url="https://robertsspaceindustries.com/favicon.ico"
    )
    
    # Use comprehensive images for gallery
    images = comprehensive_images if comprehensive_images else []
    
    # Fallback to ship_data images if no comprehensive images found
    if not images:
        images = ship_data.get('images', [])
        if ship_data.get('media'):
            # Add media URLs to images list
            for media in ship_data['media']:
                if media.get('source_url'):
                    images.append(media['source_url'])
    
    if len(images) > 1:
        view = ShipGalleryView(ship_data, images)
        await interaction.followup.send(embed=embed, view=view)
    else:
        await interaction.followup.send(embed=embed)


class ManufacturerSelectionView(discord.ui.View):
    """View for selecting ship manufacturers"""
    
    def __init__(self, manufacturers: List[Dict]):
        super().__init__(timeout=300)
        self.manufacturers = manufacturers
        
        # Create manufacturer dropdown
        self.manufacturer_select = ManufacturerSelect(manufacturers)
        self.add_item(self.manufacturer_select)


class ManufacturerSelect(discord.ui.Select):
    """Dropdown for selecting manufacturers"""
    
    def __init__(self, manufacturers: List[Dict]):
        self.manufacturers = manufacturers
        
        # Create options for dropdown (max 25)
        options = []
        for mfr in manufacturers[:25]:
            options.append(discord.SelectOption(
                label=mfr['name'],
                value=mfr['code'],
                description=f"Browse {mfr['name']} ships",
                emoji="🏭"
            ))
        
        super().__init__(
            placeholder="Select a manufacturer to browse their ships...",
            options=options,
            min_values=1,
            max_values=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        selected_code = self.values[0]
        manufacturer = next((m for m in self.manufacturers if m['code'] == selected_code), None)
        
        if not manufacturer:
            await interaction.followup.send("❌ Manufacturer not found.", ephemeral=True)
            return
        
        # Get ships for this manufacturer
        ships = await get_ships_by_manufacturer(selected_code)
        
        if not ships:
            await interaction.followup.send(f"❌ No ships found for {manufacturer['name']}.", ephemeral=True)
            return
        
        # Use enhanced navigation system for manufacturer ships
        from utils.ship_navigation_view import ShipNavigationView
        
        # Create navigation view for manufacturer ships
        ship_view = ShipNavigationView(ships, 0, interaction.user.id)
        current_ship = ships[0]
        
        # Get images for first ship
        ship_view.ship_images = await ship_view.get_ship_images(current_ship)
        
        # Create enhanced embed
        embed, _ = await enhanced_ship_embed_system.create_detailed_ship_embed(
            current_ship, 
            interaction.user
        )
        
        # Update embed with manufacturer context
        embed.title = f"🏭 {current_ship.get('name', 'Unknown Ship')} (1/{len(ships)})"
        embed.description = f"**{manufacturer['name']} Ships**\n" + (embed.description or "")
        
        # Set first image if available
        if ship_view.ship_images:
            embed.set_image(url=ship_view.ship_images[0])
            if len(ship_view.ship_images) > 1:
                embed.add_field(
                    name="📸 Images",
                    value=f"Image 1/{len(ship_view.ship_images)}",
                    inline=True
                )
        
        # Update button states
        ship_view.update_button_states()
        
        message = await interaction.followup.send(embed=embed, view=ship_view)
        ship_view.message = message


class ShipSelectionView(discord.ui.View):
    """View for selecting specific ships"""
    
    def __init__(self, ships: List[Dict], manufacturer: Dict):
        super().__init__(timeout=300)
        self.ships = ships
        self.manufacturer = manufacturer
        
        # Create ship dropdown
        self.ship_select = ShipSelect(ships, manufacturer)
        self.add_item(self.ship_select)


class ShipSelect(discord.ui.Select):
    """Dropdown for selecting specific ships"""
    
    def __init__(self, ships: List[Dict], manufacturer: Dict):
        self.ships = ships
        self.manufacturer = manufacturer
        
        # Create options for dropdown
        options = []
        for ship in ships[:25]:
            ship_name = ship.get('name', 'Unknown')
            ship_type = ship.get('type', 'Unknown Type')
            ship_price = f"${ship.get('price')}" if ship.get('price') else "TBD"
            concept_emoji = "🎨" if ship.get('concept', False) else "🚀"
            
            options.append(discord.SelectOption(
                label=ship_name,
                value=ship_name,
                description=f"{ship_type} • {ship_price}",
                emoji=concept_emoji
            ))
        
        super().__init__(
            placeholder="Select a ship to view details...",
            options=options,
            min_values=1,
            max_values=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        selected_ship_name = self.values[0]
        ship_data = next((s for s in self.ships if s.get('name') == selected_ship_name), None)
        
        if not ship_data:
            await interaction.followup.send("❌ Ship not found.", ephemeral=True)
            return
        
        # Try to get detailed ship data from API
        detailed_ship = await get_ship_details(selected_ship_name)
        if detailed_ship:
            ship_data = detailed_ship
        
        # Create detailed ship embed
        await self.display_detailed_ship(interaction, ship_data)
    
    async def display_detailed_ship(self, interaction, ship_data: Dict):
        """Display detailed ship information"""
        ship_name = ship_data.get('name', 'Unknown Ship')
        manufacturer = self.manufacturer['name']
        
        embed = discord.Embed(
            title=f"🚀 {ship_name}",
            description=ship_data.get('description', ship_data.get('technical_overview', ship_data.get('short_description', 'A magnificent vessel from the stars.'))),
            color=0x00B4D8,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Ship specifications
        specs_text = ""
        if ship_data.get('length'):
            specs_text += f"📏 **Length:** {ship_data['length']}m\n"
        if ship_data.get('beam'):
            specs_text += f"📐 **Beam:** {ship_data['beam']}m\n"
        if ship_data.get('height'):
            specs_text += f"📐 **Height:** {ship_data['height']}m\n"
        if ship_data.get('mass'):
            specs_text += f"⚖️ **Mass:** {ship_data['mass']:,} kg\n"
        
        if specs_text:
            embed.add_field(name="📊 Specifications", value=specs_text, inline=True)
        
        # Pricing and status
        status_text = ""
        if ship_data.get('price'):
            status_text += f"💰 **Price:** ${ship_data['price']}\n"
        
        concept_status = "🎨 Concept Ship" if ship_data.get('concept', False) else "✅ Flight Ready"
        status_text += f"🚀 **Status:** {concept_status}\n"
        
        if ship_data.get('type'):
            status_text += f"🎯 **Type:** {ship_data['type']}\n"
        
        if ship_data.get('size'):
            status_text += f"📦 **Size:** {ship_data['size']}\n"
        
        embed.add_field(name="🏷️ Details", value=status_text, inline=True)
        
        # Performance specs if available
        performance_text = ""
        if ship_data.get('max_speed'):
            performance_text += f"🏃 **Max Speed:** {ship_data['max_speed']} m/s\n"
        if ship_data.get('crew'):
            performance_text += f"👥 **Crew:** {ship_data['crew']}\n"
        if ship_data.get('cargo'):
            performance_text += f"📦 **Cargo:** {ship_data['cargo']} SCU\n"
        
        if performance_text:
            embed.add_field(name="⚡ Performance", value=performance_text, inline=True)
        
        # Set manufacturer logo as thumbnail
        manufacturer_logos = {
            'Aegis Dynamics': 'https://starcitizen.tools/images/thumb/e/ee/Aegis_Dynamics_logo.svg/150px-Aegis_Dynamics_logo.svg.png',
            'Anvil Aerospace': 'https://starcitizen.tools/images/thumb/8/8a/Anvil_Aerospace_logo.svg/150px-Anvil_Aerospace_logo.svg.png',
            'Drake Interplanetary': 'https://starcitizen.tools/images/thumb/4/4c/Drake_Interplanetary_logo.svg/150px-Drake_Interplanetary_logo.svg.png',
            'MISC': 'https://starcitizen.tools/images/thumb/4/48/MISC_logo.svg/150px-MISC_logo.svg.png',
            'Origin Jumpworks': 'https://starcitizen.tools/images/thumb/f/f0/Origin_Jumpworks_logo.svg/150px-Origin_Jumpworks_logo.svg.png',
            'Roberts Space Industries': 'https://starcitizen.tools/images/thumb/8/88/Roberts_Space_Industries_logo.svg/150px-Roberts_Space_Industries_logo.svg.png',
            'Crusader Industries': 'https://starcitizen.tools/images/thumb/d/d7/Crusader_Industries_logo.svg/150px-Crusader_Industries_logo.svg.png',
            'Consolidated Outland': 'https://starcitizen.tools/images/thumb/8/80/Consolidated_Outland_logo.svg/150px-Consolidated_Outland_logo.svg.png',
            'Greycat Industrial': 'https://starcitizen.tools/images/thumb/f/f4/Greycat_Industrial_logo.svg/150px-Greycat_Industrial_logo.svg.png',
            'Tumbril Land Systems': 'https://starcitizen.tools/images/thumb/3/30/Tumbril_logo.svg/150px-Tumbril_logo.svg.png',
            'Kruger Intergalactic': 'https://starcitizen.tools/images/thumb/b/b4/Kruger_Intergalactic_logo.svg/150px-Kruger_Intergalactic_logo.svg.png'
        }
        logo_url = manufacturer_logos.get(manufacturer, self.manufacturer.get('logo'))
        if logo_url:
            embed.set_thumbnail(url=logo_url)
        
        # Get ship images from database
        ship_images = await get_ship_images_from_db(ship_data.get('id', ship_name))
        if ship_images:
            embed.set_image(url=ship_images[0])
        elif ship_data.get('images', []):
            embed.set_image(url=ship_data['images'][0])
        
        embed.set_footer(text=f"Manufactured by {manufacturer} • CARTEL Ship Database", icon_url="https://robertsspaceindustries.com/favicon.ico")
        
        # Create enhanced view with gallery and pledge store
        view = ShipDetailView(ship_data, ship_images, self.manufacturer)
        await interaction.followup.send(embed=embed, view=view)




class PreviousImageButton(discord.ui.Button):
    def __init__(self):
        super().__init__(style=discord.ButtonStyle.secondary, emoji="⬅️", label="Previous")
    
    async def callback(self, interaction: discord.Interaction):
        view = self.view
        if view.current_index > 0:
            view.current_index -= 1
            await view.update_image(interaction)

class NextImageButton(discord.ui.Button):
    def __init__(self):
        super().__init__(style=discord.ButtonStyle.secondary, emoji="➡️", label="Next")
    
    async def callback(self, interaction: discord.Interaction):
        view = self.view
        if view.current_index < len(view.images) - 1:
            view.current_index += 1
            await view.update_image(interaction)

class ImageCounterButton(discord.ui.Button):
    def __init__(self, current: int, total: int):
        super().__init__(style=discord.ButtonStyle.primary, label=f"{current + 1}/{total}", disabled=True)
    
    def update_label(self, current: int, total: int):
        self.label = f"{current + 1}/{total}"

class ShipDetailView(discord.ui.View):
    """Enhanced view for ship details with gallery and pledge store"""
    
    def __init__(self, ship_data: Dict, images: List[str], manufacturer: Dict):
        super().__init__(timeout=300)
        self.ship_data = ship_data
        self.images = images
        self.manufacturer = manufacturer
        self.current_index = 0
        
        # Add pledge store button if URL available
        if ship_data.get('pledge_url'):
            pledge_button = discord.ui.Button(
                label="View on Pledge Store",
                style=discord.ButtonStyle.link,
                url=ship_data['pledge_url'],
                emoji="🛒"
            )
            self.add_item(pledge_button)
        
        # Add manufacturer website button
        manufacturer_urls = {
            'Aegis Dynamics': 'https://robertsspaceindustries.com/pledge/ships/aegis-dynamics',
            'Anvil Aerospace': 'https://robertsspaceindustries.com/pledge/ships/anvil-aerospace', 
            'Drake Interplanetary': 'https://robertsspaceindustries.com/pledge/ships/drake-interplanetary',
            'MISC': 'https://robertsspaceindustries.com/pledge/ships/misc',
            'Origin Jumpworks': 'https://robertsspaceindustries.com/pledge/ships/origin-jumpworks',
            'Roberts Space Industries': 'https://robertsspaceindustries.com/pledge/ships/roberts-space-industries',
            'Crusader Industries': 'https://robertsspaceindustries.com/pledge/ships/crusader-industries'
        }
        
        manufacturer_name = manufacturer.get('name', '')
        if manufacturer_name in manufacturer_urls:
            manufacturer_button = discord.ui.Button(
                label=f"More {manufacturer_name}",
                style=discord.ButtonStyle.link,
                url=manufacturer_urls[manufacturer_name],
                emoji="🏭"
            )
            self.add_item(manufacturer_button)
        
        # Add image navigation if multiple images
        if len(images) > 1:
            self.add_item(PreviousImageButton())
            self.add_item(NextImageButton())
            self.counter_button = ImageCounterButton(0, len(images))
            self.add_item(self.counter_button)
    
    async def update_image(self, interaction: discord.Interaction):
        """Update the displayed image"""
        embed = interaction.message.embeds[0]
        if self.images and self.current_index < len(self.images):
            embed.set_image(url=self.images[self.current_index])
            
            # Update counter button
            if hasattr(self, 'counter_button'):
                self.counter_button.update_label(self.current_index, len(self.images))
        
        await interaction.response.edit_message(embed=embed, view=self)
    
    def update_buttons(self):
        """Update button states based on current position"""
        self.clear_items()
        
        # Previous button
        prev_button = discord.ui.Button(
            label="◀️ Previous",
            style=discord.ButtonStyle.secondary,
            disabled=self.current_index == 0
        )
        prev_button.callback = self.previous_image
        self.add_item(prev_button)
        
        # Image counter
        counter_button = discord.ui.Button(
            label=f"{self.current_index + 1}/{len(self.images)}",
            style=discord.ButtonStyle.secondary,
            disabled=True
        )
        self.add_item(counter_button)
        
        # Next button
        next_button = discord.ui.Button(
            label="Next ▶️",
            style=discord.ButtonStyle.secondary,
            disabled=self.current_index >= len(self.images) - 1
        )
        next_button.callback = self.next_image
        self.add_item(next_button)
        
        # Pledge store button
        if self.ship_data.get('pledge_url'):
            pledge_button = discord.ui.Button(
                label="🛒 View in Pledge Store",
                style=discord.ButtonStyle.link,
                url=self.ship_data['pledge_url']
            )
            self.add_item(pledge_button)
    
    async def previous_image(self, interaction: discord.Interaction):
        """Navigate to previous image"""
        try:
            if self.current_index > 0:
                self.current_index -= 1
                await self.update_embed(interaction)
            else:
                await interaction.response.defer()
        except Exception as e:
            logger.error(f"❌ Error in previous_image: {e}")
            await interaction.response.defer()
    
    async def next_image(self, interaction: discord.Interaction):
        """Navigate to next image"""
        try:
            if self.current_index < len(self.images) - 1:
                self.current_index += 1
                await self.update_embed(interaction)
            else:
                await interaction.response.defer()
        except Exception as e:
            logger.error(f"❌ Error in next_image: {e}")
            await interaction.response.defer()
    
    async def update_embed(self, interaction: discord.Interaction):
        """Update embed with current image"""
        try:
            # Get the current embed and update the image
            original_embed = interaction.message.embeds[0] if interaction.message.embeds else None
            if not original_embed:
                await interaction.response.defer()
                return
            
            # Create new embed with same content but new image
            embed = discord.Embed(
                title=original_embed.title,
                description=original_embed.description,
                color=original_embed.color,
                timestamp=original_embed.timestamp
            )
            
            # Copy all fields
            for field in original_embed.fields:
                embed.add_field(name=field.name, value=field.value, inline=field.inline)
            
            # Set the new image
            if self.current_index < len(self.images):
                embed.set_image(url=self.images[self.current_index])
            
            # Keep original thumbnail and footer
            if original_embed.thumbnail:
                embed.set_thumbnail(url=original_embed.thumbnail.url)
            if original_embed.footer:
                embed.set_footer(text=original_embed.footer.text, icon_url=original_embed.footer.icon_url)
            
            # Update button states
            self.update_buttons()
            
            await interaction.response.edit_message(embed=embed, view=self)
            
        except Exception as e:
            logger.error(f"❌ Error updating embed: {e}")
            await interaction.response.defer()

@bot.tree.command(name="universe", description="🌌 Get Star Citizen universe information")
@app_commands.describe(
    query_type="Type of universe information to search",
    search_term="What to search for"
)
@app_commands.choices(query_type=[
    app_commands.Choice(name="🌍 Planets", value="planets"),
    app_commands.Choice(name="🏢 Locations", value="locations"), 
    app_commands.Choice(name="🌟 Star Systems", value="systems"),
    app_commands.Choice(name="🏭 Organizations", value="organizations"),
    app_commands.Choice(name="📰 Game News", value="news")
])
async def universe_command(interaction: discord.Interaction, query_type: app_commands.Choice[str], search_term: str = None):
    """Get Star Citizen universe information"""
    await interaction.response.defer()

    try:
        if query_type.value == "planets":
            data = await star_citizen_wiki.get_planet_info(search_term)
        elif query_type.value == "locations":
            data = await star_citizen_wiki.get_location_info(search_term)
        elif query_type.value == "systems":
            data = await star_citizen_wiki.get_system_info(search_term)
        elif query_type.value == "organizations":
            data = await star_citizen_wiki.get_organization_info(search_term)
        elif query_type.value == "news":
            data = await star_citizen_wiki.get_game_news()
        else:
            await interaction.followup.send("❌ Invalid query type selected.")
            return

        if not data:
            embed = discord.Embed(
                title="🔍 No Results Found",
                description=f"No {query_type.name.lower()} found for: **{search_term}**" if search_term else f"No {query_type.name.lower()} data available",
                color=0xff6b6b
            )
            await interaction.followup.send(embed=embed)
            return

        # Handle different data types
        if query_type.value == "news" and isinstance(data, list):
            # Display latest news
            embed = discord.Embed(
                title="📰 Latest Star Citizen News",
                color=0x00ff7f
            )

            for i, article in enumerate(data[:5]):  # Show top 5 articles
                embed.add_field(
                    name=f"{i+1}. {article.get('title', 'No Title')}",
                    value=f"{article.get('summary', 'No summary available')[:100]}..." if len(article.get('summary', '')) > 100 else article.get('summary', 'No summary available'),
                    inline=False
                )

        else:
            # Single item display
            embed = discord.Embed(
                title=f"{query_type.name} {data.get('name', search_term)}",
                description=data.get('description', 'No description available'),
                color=0x00ff7f,
                url=data.get('wiki_url', '')
            )

            # Add relevant fields based on data type
            for key, value in data.items():
                if key not in ['name', 'description', 'wiki_url', 'image_url'] and value:
                    embed.add_field(name=key.title(), value=str(value), inline=True)

            if data.get('image_url'):
                embed.set_image(url=data['image_url'])

        embed.set_footer(text="Data from Star Citizen Wiki")
        await interaction.followup.send(embed=embed)

    except Exception as e:
        print(f"Universe command error: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="Failed to fetch universe information. Please try again.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed)

@bot.tree.command(name="starcitizen", description="🌟 General Star Citizen game information and status")
@app_commands.describe(info_type="Type of Star Citizen information")
@app_commands.choices(info_type=[
    app_commands.Choice(name="🎮 Game Status", value="status"),
    app_commands.Choice(name="📊 Player Count", value="players"),
    app_commands.Choice(name="🗓️ Roadmap", value="roadmap"),
    app_commands.Choice(name="💰 Funding", value="funding"),
    app_commands.Choice(name="📈 Statistics", value="stats")
])
async def starcitizen_command(interaction: discord.Interaction, info_type: app_commands.Choice[str]):
    """Get general Star Citizen game information"""
    await interaction.response.defer()

    try:
        if info_type.value == "status":
            data = await star_citizen_wiki.get_game_status()
        elif info_type.value == "players":
            data = await star_citizen_wiki.get_player_stats()
        elif info_type.value == "roadmap":
            data = await star_citizen_wiki.get_roadmap()
        elif info_type.value == "funding":
            data = await star_citizen_wiki.get_funding_stats()
        elif info_type.value == "stats":
            data = await star_citizen_wiki.get_general_stats()
        else:
            await interaction.followup.send("❌ Invalid information type selected.")
            return

        if not data:
            embed = discord.Embed(
                title="❌ No Data Available",
                description=f"Could not retrieve {info_type.name.lower()} information at this time.",
                color=0xff6b6b
            )
            await interaction.followup.send(embed=embed)
            return

        embed = discord.Embed(
            title=f"🌟 Star Citizen {info_type.name}",
            color=0x00ff7f
        )

        # Format the data based on type
        if isinstance(data, dict):
            for key, value in data.items():
                if value:
                    embed.add_field(name=key.replace('_', ' ').title(), value=str(value), inline=True)
        else:
            embed.description = str(data)

        embed.set_footer(text="Data from Star Citizen APIs")
        await interaction.followup.send(embed=embed)

    except Exception as e:
        print(f"Star Citizen command error: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="Failed to fetch Star Citizen information. Please try again.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed)

async def create_profile_confirmation_embed(user_id: int, handle: str, profile_data: dict, guild: discord.Guild, verified_by: int = None, verification_method: str = None, verified_at=None):
    """Create a profile confirmation embed matching the verification style"""
    
    # Get Discord user
    try:
        user = guild.get_member(user_id) or await guild.fetch_member(user_id)
        user_mention = user.mention if user else f"<@{user_id}>"
    except:
        user_mention = f"<@{user_id}>"
    
    if not profile_data or not profile_data.get('exists'):
        # Fallback embed if profile data unavailable
        embed = discord.Embed(
            title=f"❌ Profile Unavailable",
            description=f"**Discord User:** {user_mention}\n**RSI Handle:** `@{handle}`\n\nProfile data temporarily unavailable.",
            color=0xff0000
        )
        return embed
    
    # Extract profile information exactly like verification confirmation
    display_name = profile_data.get('display_name', 'Unknown')
    citizen_id = profile_data.get('citizen_id', 'N/A')
    
    # Handle enlisted date with Unix timestamp formatting like verification
    enlisted_unix = profile_data.get('enlisted_unix', int(datetime(2012, 10, 10).timestamp()))
    enlisted_date = f"<t:{enlisted_unix}:D>" if enlisted_unix else 'N/A'
    
    # Extract location and language with same logic as verification
    location_info = "N/A"
    language_info = "N/A"
    
    location = profile_data.get('location', 'N/A')
    if location and location != 'N/A':
        if isinstance(location, dict):
            country = location.get('country', '')
            region = location.get('region', '')
            if country and region:
                location_info = f"{region}, {country}"
            elif country:
                location_info = country
        elif isinstance(location, str):
            location_info = location
    
    language = profile_data.get('language', 'N/A')
    fluency = profile_data.get('fluency', [])
    if language and language != 'N/A':
        language_info = language
    elif fluency and isinstance(fluency, list) and len(fluency) > 0:
        valid_languages = [lang for lang in fluency if lang and lang.strip()]
        if valid_languages:
            language_info = ", ".join(valid_languages)
    
    organization = profile_data.get('organization')
    
    # Format the title with UEE Citizen Record (exactly like verification)
    if citizen_id and citizen_id != 'N/A':
        # Ensure citizen_id has # prefix if it's a real ID
        if not str(citizen_id).startswith('#'):
            citizen_id = f"#{citizen_id}"
        formatted_title = f"{display_name} ({citizen_id})"
    else:
        formatted_title = f"{display_name} (N/A)"
    
    # Create main embed with same color as verification confirmation 
    embed = discord.Embed(
        title=formatted_title,
        url=f"https://robertsspaceindustries.com/citizens/{handle}",
        color=0x2b2d31  # Same color as verification confirmation
    )
    
    # Add profile information field (exactly like verification confirmation)
    profile_info = f"**RSI Handle:** `@{handle.lower()}`\n**Enlisted:** {enlisted_date}\n**Location:** {location_info}\n**Language:** {language_info}"
    
    embed.add_field(
        name="Profile Information",
        value=profile_info,
        inline=False
    )
    
    # Add profile picture if available
    profile_pic_url = profile_data.get('avatar_url')
    if profile_pic_url:
        embed.set_thumbnail(url=profile_pic_url)
    
    # Add organization banner (enhanced scraping like in verification)
    org_banner_url = "https://i.ibb.co/k635DYBT/000bannersc.jpg"  # Updated CARTEL banner
    if organization and organization.get('sid'):
        org_sid = organization.get('sid', '')
        print(f"🌐 Organization SID found: {org_sid}")
        
        if org_sid:
            try:
                import requests
                from bs4 import BeautifulSoup

                # Construct RSI org page URL
                org_url = f"https://robertsspaceindustries.com/orgs/{org_sid}"
                print(f"🌐 Fetching org page: {org_url}")

                # Fetch the organization page
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/53.36'
                }
                response = requests.get(org_url, headers=headers, timeout=10)

                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'html.parser')

                    # Look for the banner image in various possible locations
                    banner_img = None

                    # Check for main banner image
                    banner_selectors = [
                        'img.organization-banner',
                        '.organization-banner img',
                        '.banner-image img',
                        '.org-banner img',
                        'img[src*="banner"]',
                        'img[src*="cover"]'
                    ]

                    for selector in banner_selectors:
                        banner_img = soup.select_one(selector)
                        if banner_img:
                            break

                    # If no specific banner, look for large images that might be banners
                    if not banner_img:
                        all_images = soup.find_all('img')
                        for img in all_images:
                            src = img.get('src', '')
                            # Look for images that are likely banners based on URL patterns
                            if any(term in src.lower() for term in ['banner', 'cover', 'header', 'organization']):
                                if 'heap_infobox' not in src:  # Exclude small logos
                                    banner_img = img
                                    break

                    if banner_img:
                        banner_src = banner_img.get('src', '')
                        if banner_src:
                            # Make sure it's a full URL
                            if banner_src.startswith('//'):
                                banner_src = 'https:' + banner_src
                            elif banner_src.startswith('/'):
                                banner_src = 'https://robertsspaceindustries.com' + banner_src

                            if banner_src.startswith('http'):
                                # Add cache-busting parameter to force fresh image load
                                import time
                                cache_buster = f"?v={int(time.time())}"
                                org_banner_url = banner_src + cache_buster
                                print(f"✅ Found organization banner: {org_banner_url}")
                            else:
                                print(f"❌ Invalid banner URL: {banner_src}")
                        else:
                            print(f"❌ No banner src found")
                    else:
                        print(f"❌ No banner image found on org page")
                else:
                    print(f"❌ Failed to fetch org page: {response.status_code}")

            except Exception as e:
                print(f"❌ Error fetching org banner: {e}")
        else:
            print(f"❌ No organization SID found")
    else:
        print(f"❌ No organization data found")
    
    # Set the organization banner image
    embed.set_image(url=org_banner_url)
    
    # Add verification details if available
    if verified_by or verification_method or verified_at:
        verification_info = ""
        
        # Add Discord user mention who verified
        if verified_by:
            try:
                verifier_user = guild.get_member(verified_by) or await guild.fetch_member(verified_by)
                verification_info += f"**Verified by:** {verifier_user.mention}\n"
            except:
                verification_info += f"**Verified by:** <@{verified_by}>\n"
        
        # Add verification method
        if verification_method:
            verification_info += f"**Method:** {verification_method}\n"
        
        # Add verification date
        if verified_at:
            try:
                if hasattr(verified_at, 'timestamp'):
                    unix_timestamp = int(verified_at.timestamp())
                    verification_info += f"**Verified:** <t:{unix_timestamp}:F>"
                else:
                    verification_info += f"**Verified:** {verified_at}"
            except:
                verification_info += f"**Verified:** {verified_at}"
        
        if verification_info:
            embed.add_field(
                name="Verification Details",
                value=verification_info.strip(),
                inline=False
            )
    
    return embed

class VerifiedUsersView(discord.ui.View):
    """View with dropdown to browse verified users"""
    
    def __init__(self, verified_users: list, guild: discord.Guild):
        super().__init__(timeout=300)  # 5 minutes
        self.verified_users = verified_users
        self.guild = guild
        
        # Create dropdown options (max 25)
        options = []
        for i, (user_id, handle, display_title, verified_at, verified_by, verification_method) in enumerate(verified_users[:25]):
            try:
                user = guild.get_member(user_id)
                user_name = user.display_name if user else f"User {user_id}"
            except:
                user_name = f"User {user_id}"
            
            # Format display title
            title_display = display_title if display_title else "Citizen"
            
            # Format verified date
            if verified_at:
                try:
                    if hasattr(verified_at, 'strftime'):
                        date_str = verified_at.strftime("%m/%d/%y")
                    else:
                        date_str = str(verified_at)[:10]
                except:
                    date_str = "Unknown"
            else:
                date_str = "Unknown"
            
            option_label = f"{user_name} | {handle}"
            option_description = f"{title_display} • Verified {date_str}"
            
            options.append(discord.SelectOption(
                label=option_label[:100],  # Discord limit
                description=option_description[:100],  # Discord limit
                value=str(i)
            ))
        
        # Add the dropdown
        self.add_item(VerifiedUsersDropdown(options, verified_users, guild))

class VerifiedUsersDropdown(discord.ui.Select):
    """Dropdown to select verified users"""
    
    def __init__(self, options: list, verified_users: list, guild: discord.Guild):
        super().__init__(placeholder="Select a verified user to view their profile...", options=options)
        self.verified_users = verified_users
        self.guild = guild
    
    async def callback(self, interaction: discord.Interaction):
        """Handle user selection"""
        await interaction.response.defer()
        
        try:
            # Get selected user index
            selected_index = int(self.values[0])
            user_id, handle, display_title, verified_at, verified_by, verification_method = self.verified_users[selected_index]
            
            # Get fresh profile data
            from utils.working_sc_verification import WorkingSCVerifier
            verifier = WorkingSCVerifier()
            profile_data = await verifier.get_profile_data(handle)
            await verifier.close()
            
            # Create updated embeds in profile confirmation format
            confirmation_embed = discord.Embed(
                description="<:0btn:1403283903648764001> Browse [verified](https://discord.com/channels/872042429472178208/1383191739010908270) users",
                color=0x2b2d31
            )
            profile_embed = await create_profile_confirmation_embed(user_id, handle, profile_data, self.guild, verified_by, verification_method, verified_at)
            
            # Update the message with both embeds
            await interaction.edit_original_response(embeds=[confirmation_embed, profile_embed])
            
        except Exception as e:
            logger.error(f"❌ Error in dropdown callback: {e}")
            await interaction.followup.send(f"❌ Error loading user profile: {str(e)}", ephemeral=True)

# WoW Updates Commands
@bot.tree.command(name="wow_set_channel", description="Set the channel for WoW updates (Admin only)")
async def wow_set_channel(interaction: discord.Interaction, channel: discord.TextChannel):
    """Set the channel where WoW updates should be posted"""
    # Check permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        if wow_updates_tracker:
            wow_updates_tracker.set_updates_channel(channel.id)
            await interaction.followup.send(f"✅ WoW updates channel set to {channel.mention}")
        else:
            await interaction.followup.send("❌ WoW updates tracker not initialized yet.")
    except Exception as e:
        await interaction.followup.send(f"❌ Error setting WoW channel: {str(e)}")

@bot.tree.command(name="wow_updates", description="Manually trigger WoW updates (Admin only)")
async def wow_manual_updates(interaction: discord.Interaction):
    """Manually trigger WoW updates"""
    # Check permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        if wow_updates_tracker:
            await wow_updates_tracker.post_wow_updates()
            await interaction.followup.send("✅ WoW updates posted successfully!")
        else:
            await interaction.followup.send("❌ WoW updates tracker not initialized yet.")
    except Exception as e:
        await interaction.followup.send(f"❌ Error posting WoW updates: {str(e)}")

@bot.tree.command(name="wow_status", description="Check WoW updates tracker status")
async def wow_status(interaction: discord.Interaction):
    """Check WoW updates tracker status"""
    await interaction.response.defer()

    try:
        if wow_updates_tracker:
            channel_id = wow_updates_tracker.wow_updates_channel_id
            if channel_id:
                channel = bot.get_channel(channel_id)
                channel_name = channel.mention if channel else f"Channel ID: {channel_id}"
                
                embed = discord.Embed(
                    title="🏰 WoW Updates Tracker Status",
                    color=0xF4C430,
                    timestamp=datetime.now(timezone.utc)
                )
                embed.add_field(
                    name="📺 Updates Channel", 
                    value=channel_name, 
                    inline=True
                )
                embed.add_field(
                    name="🔑 API Status", 
                    value="✅ Connected" if wow_updates_tracker.client_id else "❌ Not configured", 
                    inline=True
                )
                embed.add_field(
                    name="📊 Posted Updates", 
                    value=f"{len(wow_updates_tracker.posted_updates)} cached", 
                    inline=True
                )
                embed.set_footer(text="World of Warcraft Updates • Blizzard Entertainment")
                
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send("⚠️ WoW updates tracker is running but no channel is configured. Use `/wow_set_channel` to set one.")
        else:
            await interaction.followup.send("❌ WoW updates tracker not initialized.")
    except Exception as e:
        await interaction.followup.send(f"❌ Error checking WoW status: {str(e)}")

@bot.tree.command(name="wow_find_channel", description="Find channels that might be 'scrolls of note' (Admin only)")
async def wow_find_channel(interaction: discord.Interaction):
    """Find potential 'scrolls of note' channels"""
    # Check permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        guild = interaction.guild
        if not guild:
            await interaction.followup.send("❌ This command must be used in a server.")
            return

        potential_channels = []
        
        # Search for channels containing relevant keywords
        for channel in guild.text_channels:
            channel_name = channel.name.lower().replace('-', ' ').replace('_', ' ')
            if any(keyword in channel_name for keyword in ['scrolls', 'note', 'wow', 'world', 'warcraft', 'updates', 'news']):
                potential_channels.append(f"#{channel.name} - {channel.mention} (ID: {channel.id})")
        
        if potential_channels:
            embed = discord.Embed(
                title="📜 Potential WoW Updates Channels Found",
                description="\n".join(potential_channels[:10]),  # Limit to 10 channels
                color=0xF4C430
            )
            embed.set_footer(text="Use /wow_set_channel to configure one of these channels")
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send("❌ No potential channels found. Create a channel or use `/wow_set_channel` with any text channel.")
    except Exception as e:
        await interaction.followup.send(f"❌ Error finding channels: {str(e)}")

# Admin command to sync slash commands
@bot.tree.command(name="sync_commands", description="Sync slash commands (Admin only)")
async def sync_commands(interaction: discord.Interaction):
    """Manually sync slash commands"""
    # Check permissions
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need administrator permissions to use this command.", ephemeral=True)
        return

    await interaction.response.defer()

    try:
        # Sync commands to current guild
        synced = await bot.tree.sync(guild=interaction.guild)
        await interaction.followup.send(f"✅ Synced {len(synced)} commands to this server.")
        
        # Also sync globally
        synced_global = await bot.tree.sync()
        await interaction.followup.send(f"✅ Synced {len(synced_global)} commands globally.")
        
    except Exception as e:
        await interaction.followup.send(f"❌ Error syncing commands: {str(e)}")



# Run the bot
if __name__ == "__main__":
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN') or os.getenv('MAIN_BOT_TOKEN')
    if not token:
        print("❌ DISCORD_TOKEN, DISCORD_BOT_TOKEN, or MAIN_BOT_TOKEN not found in environment variables")
        exit(1)

    try:
        bot.run(token)
    except Exception as e:
        print(f"❌ Error starting bot: {e}")