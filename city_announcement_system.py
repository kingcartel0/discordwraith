#!/usr/bin/env python3
"""
City Announcement System - 12 hour announcements like the reference
"""

import asyncio
import discord
from discord.ext import commands
from discord import ui
import os
import logging
import time
from datetime import datetime, timezone
import aiohttp
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Sentry monitoring
from utils.sentry_config import init_sentry, capture_workflow_exception, add_breadcrumb
init_sentry("12 Hour Verification Announcements")

# Initialize DataDog monitoring
from utils.datadog_config import init_datadog
datadog_monitor = init_datadog("12 Hour Verification Announcements")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GiveawayView(ui.View):
    """View for the Recent Giveaways button"""

    def __init__(self):
        super().__init__(timeout=None)  # Persistent view

    @ui.button(label="🎁 Recent Giveaways", style=discord.ButtonStyle.secondary, custom_id="recent_giveaways")
    async def recent_giveaways_button(self, interaction: discord.Interaction, button: ui.Button):
        """Show recent giveaways when button is clicked"""

        try:
            # Check if interaction is already responded to
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True)

            # Import the game artwork service
            from utils.game_artwork_service import game_artwork_service

            # Create multiple embeds for each giveaway category
            embeds = []

            # Calculate current totals with taxes included (Nebraska tax rate):
            # BF6: 2x $75.49 = $150.98 (includes NE tax)
            # Crew: 1x $139.29 = $139.29 (includes NE tax) 
            # Nitro: 9x $10.79 = $97.11 (includes NE tax)
            # Nameplates: 3x $5.39 avg = $16.17 (includes NE tax)
            # Bleed Bot: 1x $33.49 = $33.49 (includes NE tax)
            total_value = 150.98 + 139.29 + 97.11 + 16.17 + 33.49  # $437.04
            
            # Overview embed
            overview_embed = discord.Embed(
                title="🎁 Recent Community Giveaways",
                description=f"We've given away **${total_value:.2f}** worth of prizes to our community members!",
                color=0x7289da
            )
            overview_embed.add_field(
                name="📊 Giveaway Summary",
                value="• Gaming: 3 games worth $290.27 (inc. NE tax)\n• Discord Nitro: 9 subscriptions worth $97.11 (inc. NE tax)\n• Discord Nameplates: 3 exclusive items worth $16.17 (inc. NE tax)\n• Bot Subscriptions: 1 lifetime subscription worth $33.49 (inc. NE tax)",
                inline=False
            )
            overview_embed.add_field(
                name="📅 Giveaway Period",
                value="Since <t:1754089200:D>",
                inline=False
            )
            overview_embed.set_footer(text="CARTEL • Swipe through to see individual items")
            embeds.append(overview_embed)

            # Get Battlefield 6 artwork
            bf6_artwork = await game_artwork_service.get_game_artwork('Battlefield 6', 2807960)

            # Battlefield 6 embed
            bf6_embed = discord.Embed(
                title="🎮 Battlefield 6 - Standard Edition (Preorder)",
                description="**2x copies given away**\nPlatform: Steam\nBase Value: $69.99 each + NE tax ($75.49)\nTotal Value: $150.98",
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
                value="• Base Price: $69.99\n• Nebraska Sales Tax (7.857%): $5.50\n• Final Price: $75.49 each",
                inline=False
            )
            bf6_embed.add_field(
                name="📸 Proof",
                value="[View Giveaway Screenshot](https://imgur.com/a/giveaway-proof-discord-gg-cartel-po9ZMLh)",
                inline=False
            )
            bf6_embed.set_footer(text="CARTEL • Total Value: $150.48 (including taxes)")
            embeds.append(bf6_embed)

            # Get The Crew Motorfest artwork
            crew_artwork = await game_artwork_service.get_game_artwork('The Crew Motorfest', 2698940)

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
            nitro_embed = discord.Embed(
                title="💎 Discord Nitro Subscriptions",
                description="**9x subscriptions given away**\nBase Value: $9.99 each + tax ($10.74)\nTotal Value: $96.66",
                color=0x5865f2
            )

            # Set specific Discord Nitro image
            nitro_embed.set_image(url="https://i.ibb.co/392yqDXL/0dnitro.jpg")

            # Set specific Discord Nitro thumbnail
            nitro_embed.set_thumbnail(url="https://i.ibb.co/tPwzKjJp/0nitroicon.png")

            nitro_embed.add_field(
                name="Nitro Benefits",
                value="• Higher quality screen sharing\n• Custom emoji anywhere\n• Larger file uploads (100MB)\n• HD video streaming\n• Server boosting perks",
                inline=False
            )
            nitro_embed.add_field(
                name="💰 Tax Information",
                value="• Base Price: $9.99\n• Sales Tax (7.5%): $0.75\n• Final Price: $10.74 each",
                inline=False
            )
            nitro_embed.add_field(
                name="📸 Proof",
                value="[View Giveaway Screenshot](https://imgur.com/a/giveaway-proof-discord-gg-cartel-po9ZMLh)",
                inline=False
            )
            nitro_embed.set_footer(text="CARTEL • Total Value: $96.66 (including taxes)")
            embeds.append(nitro_embed)

            # Discord Profile Nameplates embed
            discord_nameplate_embed = discord.Embed(
                title="🎭 Discord Profile Nameplates",
                description="**3x exclusive Discord nameplates given away**\nCustomizable name displays for your Discord profile\nTotal Value: $16.11 (including taxes)",
                color=0x5865f2
            )

            # Set local Discord nameplate image using dynamic domain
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
                # Fallback to external hosted image
                discord_nameplate_embed.set_image(url="https://i.ibb.co/9yKt2hZ/discord-nameplates.png")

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

            # Bleed Bot Lifetime embed
            bleed_embed = discord.Embed(
                title="🤖 Bleed Bot Lifetime Subscription",
                description="**1x lifetime subscription given away**\nAdvanced Discord moderation and utility bot\nBase Value: $31.00 + tax ($33.33)\nTotal Value: $33.33",
                color=0xff0000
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
                bleed_embed.set_image(url=bleed_bot_url)
            else:
                # Fallback to external hosted image
                bleed_embed.set_image(url="https://i.ibb.co/k2hb1tvL/0bf610best.jpg")

            # Set specific Bleed Bot thumbnail
            bleed_embed.set_thumbnail(url="https://i.ibb.co/vJtCsPRb/0bleedicon.png")

            bleed_embed.add_field(
                name="Bot Features",
                value="• Advanced moderation tools\n• Custom commands\n• Server analytics\n• Anti-spam protection\n• Role management",
                inline=False
            )
            bleed_embed.add_field(
                name="💰 Tax Information",
                value="• Base Price: $31.00\n• Sales Tax (7.5%): $2.33\n• Final Price: $33.33",
                inline=False
            )
            bleed_embed.add_field(
                name="📸 Proof",
                value="[View Giveaway Screenshot](https://imgur.com/gallery/bleed-lifetime-giveaway-discord-gg-cartel-Ir4QOwJ)",
                inline=False
            )
            bleed_embed.set_footer(text="CARTEL • Total Value: $33.33 (including taxes)")
            embeds.append(bleed_embed)

            # Send all embeds as follow-up (since we already deferred)
            await interaction.followup.send(embeds=embeds, ephemeral=True)

        except Exception as e:
            logger.error(f"Giveaway button error: {e}")
            # Only try to respond if we haven't already
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message("❌ Theme system error. Please try again.", ephemeral=True)
                else:
                    await interaction.followup.send("❌ Theme system error. Please try again.", ephemeral=True)
            except:
                pass  # Ignore if we can't send error message

class VerificationAnnouncementSystem:
    """12-hour verification announcement system exactly like the reference"""

    def __init__(self, bot):
        self.bot = bot
        self.session = None
        self.weather_api_key = os.getenv('WEATHER_API_KEY') or os.getenv('OPENWEATHER_API_KEY')
        self.current_city_index = 0
        self.announcement_interval = 43200  # 12 hours
        self.guild_id = 872042429472178208
        self.channel_id = 1373451738379583529

        # Cities list (21 cities total)
        self.cities = [
            {'name': 'São Paulo', 'country_code': 'BR', 'timezone': 'America/Sao_Paulo', 'flag_emoji': '🇧🇷', 'airport_code': 'GRU', 'coords': {'lat': -23.5505, 'lon': -46.6333}},
            {'name': 'New York', 'country_code': 'US', 'timezone': 'America/New_York', 'flag_emoji': '🇺🇸', 'airport_code': 'JFK', 'coords': {'lat': 40.7128, 'lon': -74.0060}},
            {'name': 'London', 'country_code': 'GB', 'timezone': 'Europe/London', 'flag_emoji': '🇬🇧', 'airport_code': 'LHR', 'coords': {'lat': 51.5074, 'lon': -0.1278}},
            {'name': 'Tokyo', 'country_code': 'JP', 'timezone': 'Asia/Tokyo', 'flag_emoji': '🇯🇵', 'airport_code': 'NRT', 'coords': {'lat': 35.6762, 'lon': 139.6503}},
            {'name': 'Paris', 'country_code': 'FR', 'timezone': 'Europe/Paris', 'flag_emoji': '🇫🇷', 'airport_code': 'CDG', 'coords': {'lat': 48.8566, 'lon': 2.3522}},
            {'name': 'Sydney', 'country_code': 'AU', 'timezone': 'Australia/Sydney', 'flag_emoji': '🇦🇺', 'airport_code': 'SYD', 'coords': {'lat': -33.8688, 'lon': 151.2093}},
            {'name': 'Berlin', 'country_code': 'DE', 'timezone': 'Europe/Berlin', 'flag_emoji': '🇩🇪', 'airport_code': 'BER', 'coords': {'lat': 52.5200, 'lon': 13.4050}},
            {'name': 'Dubai', 'country_code': 'AE', 'timezone': 'Asia/Dubai', 'flag_emoji': '🇦🇪', 'airport_code': 'DXB', 'coords': {'lat': 25.2048, 'lon': 55.2708}},
            {'name': 'Singapore', 'country_code': 'SG', 'timezone': 'Asia/Singapore', 'flag_emoji': '🇸🇬', 'airport_code': 'SIN', 'coords': {'lat': 1.3521, 'lon': 103.8198}},
            {'name': 'Hong Kong', 'country_code': 'HK', 'timezone': 'Asia/Hong_Kong', 'flag_emoji': '🇭🇰', 'airport_code': 'HKG', 'coords': {'lat': 22.3193, 'lon': 114.1694}},
            {'name': 'Los Angeles', 'country_code': 'US', 'timezone': 'America/Los_Angeles', 'flag_emoji': '🇺🇸', 'airport_code': 'LAX', 'coords': {'lat': 34.0522, 'lon': -118.2437}},
            {'name': 'Moscow', 'country_code': 'RU', 'timezone': 'Europe/Moscow', 'flag_emoji': '🇷🇺', 'airport_code': 'SVO', 'coords': {'lat': 55.7558, 'lon': 37.6176}},
            {'name': 'Toronto', 'country_code': 'CA', 'timezone': 'America/Toronto', 'flag_emoji': '🇨🇦', 'airport_code': 'YYZ', 'coords': {'lat': 43.6532, 'lon': -79.3832}},
            {'name': 'Mexico City', 'country_code': 'MX', 'timezone': 'America/Mexico_City', 'flag_emoji': '🇲🇽', 'airport_code': 'MEX', 'coords': {'lat': 19.4326, 'lon': -99.1332}},
            {'name': 'Mumbai', 'country_code': 'IN', 'timezone': 'Asia/Kolkata', 'flag_emoji': '🇮🇳', 'airport_code': 'BOM', 'coords': {'lat': 19.0760, 'lon': 72.8777}},
            {'name': 'Istanbul', 'country_code': 'TR', 'timezone': 'Europe/Istanbul', 'flag_emoji': '🇹🇷', 'airport_code': 'IST', 'coords': {'lat': 41.0082, 'lon': 28.9784}},
            {'name': 'Bangkok', 'country_code': 'TH', 'timezone': 'Asia/Bangkok', 'flag_emoji': '🇹🇭', 'airport_code': 'BKK', 'coords': {'lat': 13.7563, 'lon': 100.5018}},
            {'name': 'Cape Town', 'country_code': 'ZA', 'timezone': 'Africa/Johannesburg', 'flag_emoji': '🇿🇦', 'airport_code': 'CPT', 'coords': {'lat': -33.9249, 'lon': 18.4241}},
            {'name': 'Seoul', 'country_code': 'KR', 'timezone': 'Asia/Seoul', 'flag_emoji': '🇰🇷', 'airport_code': 'ICN', 'coords': {'lat': 37.5665, 'lon': 126.9780}},
            {'name': 'Lagos', 'country_code': 'NG', 'timezone': 'Africa/Lagos', 'flag_emoji': '🇳🇬', 'airport_code': 'LOS', 'coords': {'lat': 6.5244, 'lon': 3.3792}},
            {'name': 'Buenos Aires', 'country_code': 'AR', 'timezone': 'America/Argentina/Buenos_Aires', 'flag_emoji': '🇦🇷', 'airport_code': 'EZE', 'coords': {'lat': -34.6118, 'lon': -58.3960}}
        ]

    async def create_session(self):
        """Create HTTP session"""
        if self.session and not self.session.closed:
            return
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))

    async def fetch_weather_data(self, city: dict):
        """Fetch real weather data from OpenWeatherMap API"""
        try:
            if not self.weather_api_key or len(self.weather_api_key) < 10:
                return None

            await self.create_session()
            coords = city['coords']
            url = "https://api.openweathermap.org/data/2.5/weather"
            params = {
                'lat': coords['lat'],
                'lon': coords['lon'],
                'appid': self.weather_api_key,
                'units': 'metric'
            }

            if not self.session:
                await self.create_session()
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return {
                        'temp': round(data['main']['temp']),
                        'humidity': data['main']['humidity'],
                        'description': data['weather'][0]['description'].title(),
                        'icon': data['weather'][0]['icon']
                    }
        except Exception as e:
            logger.error(f"Weather API error: {e}")
        return None

    def get_next_verification_unix(self):
        """Get the next verification time as Unix timestamp (exactly 12 hours from now)"""
        current_unix = int(time.time())
        # Always 12 hours (43200 seconds) from current time
        return current_unix + 43200

    async def create_verification_announcement(self, message_to_edit=None):
        """Create verification announcement embed with Unix-based countdown"""

        current_unix = int(time.time())
        next_verification_unix = self.get_next_verification_unix()

        time_remaining = next_verification_unix - current_unix
        hours_remaining = time_remaining // 3600
        minutes_remaining = (time_remaining % 3600) // 60

        # Create Discord timestamp format for live countdown
        # Format: <t:UNIX_TIMESTAMP:R> shows "in X hours" with live updates
        countdown_text = f"Countdown: <t:{next_verification_unix}:R>"

        # Create verification announcement embed with countdown
        embed = discord.Embed(
            title="<:hidden:1048844842517676073> NEXT ROUND OF VERIFICATIONS",
            description=countdown_text,
            color=0x000000,  # Black color
            timestamp=datetime.fromtimestamp(current_unix, timezone.utc)
        )

        embed.add_field(
            name="Perks of joining",
            value="<:nitro:1403197614320779334> 1× Discord Nitro\n<:aUEC:1403321245377761322> [50M AUEC](https://support.robertsspaceindustries.com/hc/en-us/articles/360006492734-Currencies-of-Star-Citizen-UEC-aUEC-REC-Store-Credit)\n> Abide by [Terms](https://discord.com/terms/) and [Guidelines](https://discord.com/guidelines/)",
            inline=False
        )

        # Add the large image
        embed.set_image(url="https://i.ibb.co/RkfkWBd9/correctbanner.jpg")

        # Set the thumbnail
        embed.set_thumbnail(url="https://i.ibb.co/Zzbf4Zz8/000000.png")

        embed.set_footer(text="CARTEL")

        return embed

    async def delete_old_announcement(self):
        """Delete the previous verification announcement"""
        try:
            import psycopg2
            DATABASE_URL = os.getenv('DATABASE_URL')

            if not DATABASE_URL:
                return

            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            # Get the previous announcement message ID
            cur.execute("""
                SELECT message_id FROM verification_announcements_12h 
                WHERE guild_id = %s AND channel_id = %s AND is_active = true
                ORDER BY last_sent DESC LIMIT 1
            """, (self.guild_id, self.channel_id))

            result = cur.fetchone()
            conn.close()

            if result:
                old_message_id = result[0]
                guild = self.bot.get_guild(self.guild_id)
                if guild:
                    channel = guild.get_channel(self.channel_id)
                    if channel:
                        try:
                            old_message = await channel.fetch_message(old_message_id)
                            await old_message.delete()
                            logger.info(f"✅ Deleted old verification announcement (Message ID: {old_message_id})")
                        except discord.NotFound:
                            logger.info(f"Old message {old_message_id} already deleted")
                        except discord.HTTPException as e:
                            logger.warning(f"Failed to delete old message {old_message_id}: {e}")
            
            # Also check for and delete the specific old message the user mentioned
            guild = self.bot.get_guild(self.guild_id)
            if guild:
                channel = guild.get_channel(self.channel_id)
                if channel:
                    try:
                        specific_old_message = await channel.fetch_message(1403742144975339662)
                        await specific_old_message.delete()
                        logger.info(f"✅ Deleted specific old verification announcement (Message ID: 1403742144975339662)")
                    except discord.NotFound:
                        logger.info(f"Specific old message 1403742144975339662 already deleted")
                    except discord.HTTPException as e:
                        logger.warning(f"Failed to delete specific old message 1403742144975339662: {e}")

        except Exception as e:
            logger.error(f"Error deleting old announcement: {e}")

    async def send_verification_announcement(self):
        """Send verification announcement to the channel"""
        try:
            # First, delete the old announcement
            await self.delete_old_announcement()

            guild = self.bot.get_guild(self.guild_id)
            if not guild:
                logger.error("Guild not found")
                return None

            channel = guild.get_channel(self.channel_id)
            if not channel:
                logger.error("Channel not found")
                return None

            # Create verification announcement embed
            embed = await self.create_verification_announcement()

            # Create the giveaway view with button
            view = GiveawayView()

            # Send announcement message with @everyone mention and button
            message = await channel.send(content="@everyone", embed=embed, view=view)
            logger.info(f"✅ Sent new verification announcement with giveaway button (Message ID: {message.id})")
            return message

        except Exception as e:
            logger.error(f"Error sending verification announcement: {e}")
            return None

    async def update_countdown_message(self, message):
        """Update the countdown in an existing message"""
        try:
            # Create updated embed
            embed = await self.create_verification_announcement()

            # Create the giveaway view with button
            view = GiveawayView()

            # Edit the message with embed and view
            await message.edit(embed=embed, view=view)

        except Exception as e:
            logger.error(f"Error updating countdown message: {e}")

    async def countdown_updater(self, message):
        """Continuously update the countdown every minute using Unix time"""
        try:
            logger.info(f"🔄 Starting countdown updater for message {message.id}")
            while True:
                current_unix = int(time.time())
                next_verification_unix = self.get_next_verification_unix()
                time_remaining = next_verification_unix - current_unix
                hours_remaining = time_remaining // 3600
                minutes_remaining = (time_remaining % 3600) // 60

                logger.info(f"⏰ Countdown update: {hours_remaining}h {minutes_remaining}m remaining")

                # If less than 1 minute remaining, stop updating
                if time_remaining < 60:
                    logger.info("🎯 Verification time reached!")
                    break

                # Update the message
                await self.update_countdown_message(message)
                logger.info(f"✅ Updated countdown message {message.id}")

                # Wait 1 minute before next update
                await asyncio.sleep(60)

        except Exception as e:
            logger.error(f"Countdown updater error: {e}")

    async def prepare_next_announcement(self):
        """Prepare for next verification announcement"""
        logger.info("🔄 Preparing for next verification round")

    async def should_send_announcement(self):
        """Check if it's time to send a new announcement"""
        try:
            import psycopg2
            DATABASE_URL = os.getenv('DATABASE_URL')

            if not DATABASE_URL:
                return True  # If no database, send announcement

            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            # Create table if it doesn't exist
            cur.execute("""
                CREATE TABLE IF NOT EXISTS verification_announcements_12h (
                    id SERIAL PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    channel_id BIGINT NOT NULL,
                    last_sent TIMESTAMP WITH TIME ZONE NOT NULL,
                    message_id BIGINT,
                    is_active BOOLEAN DEFAULT true,
                    UNIQUE(guild_id, channel_id)
                )
            """)

            # Check last announcement time
            cur.execute("""
                SELECT last_sent FROM verification_announcements_12h 
                WHERE guild_id = %s AND channel_id = %s AND is_active = true
            """, (self.guild_id, self.channel_id))

            result = cur.fetchone()

            # If we have a result, check if 12 hours have passed
            if result:
                from datetime import timezone
                last_sent = result[0]
                if last_sent.tzinfo is None:
                    last_sent = last_sent.replace(tzinfo=timezone.utc)

                # Check if exactly 12 hours have passed
                time_since = (datetime.fromtimestamp(int(time.time()), timezone.utc) - last_sent).total_seconds()
                should_send = time_since >= 43200  # Exactly 12 hours = 43200 seconds

                # Force reset if announcement is stuck (more than 12.5 hours old) 
                if time_since >= 45000:  # 12.5 hours (allowing 30 minute buffer)
                    logger.warning(f"🔄 Forcing verification announcement reset - {time_since/3600:.1f} hours since last")
                    # Clear the stuck record
                    cur.execute("DELETE FROM verification_announcements_12h WHERE guild_id = %s AND channel_id = %s", 
                              (self.guild_id, self.channel_id))
                    conn.commit()
                    conn.close()
                    return True

                if should_send:
                    logger.info(f"✅ Exactly 12 hours completed - {time_since/3600:.1f} hours since last announcement")
                else:
                    time_remaining = 43200 - time_since
                    hours_remaining = int(time_remaining / 3600)
                    minutes_remaining = int((time_remaining % 3600) / 60)
                    logger.info(f"⏳ Next announcement in {hours_remaining}h {minutes_remaining}m")

                conn.close()
                return should_send
            else:
                conn.close()
                return True  # No previous announcement, send first one

        except Exception as e:
            logger.error(f"❌ Error checking announcement timing: {e}")
            return True  # Default to sending if there's an error

    async def store_announcement(self, message_id: int):
        """Store announcement in database"""
        try:
            import psycopg2
            DATABASE_URL = os.getenv('DATABASE_URL')

            if not DATABASE_URL:
                return

            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            # Insert or update announcement record
            cur.execute("""
                INSERT INTO verification_announcements_12h (guild_id, channel_id, last_sent, message_id, is_active)
                VALUES (%s, %s, %s, %s, true)
                ON CONFLICT (guild_id, channel_id)
                DO UPDATE SET last_sent = %s, message_id = %s, is_active = true
            """, (self.guild_id, self.channel_id, datetime.fromtimestamp(int(time.time()), timezone.utc), message_id, 
                  datetime.fromtimestamp(int(time.time()), timezone.utc), message_id))

            conn.commit()
            conn.close()
            logger.info(f"✅ Stored verification announcement record (Message ID: {message_id})")

        except Exception as e:
            logger.error(f"❌ Error storing announcement: {e}")

    async def update_existing_announcement_image(self):
        """Update the existing announcement message with new banner image"""
        try:
            # Target the specific message ID provided by the user
            target_message_id = 1404333688623206504
            guild = self.bot.get_guild(self.guild_id)
            if guild:
                channel = guild.get_channel(self.channel_id)
                if channel:
                    try:
                        message = await channel.fetch_message(target_message_id)
                        
                        # Create updated embed with new image
                        embed = await self.create_verification_announcement()
                        view = GiveawayView()
                        
                        # Edit the existing message
                        await message.edit(embed=embed, view=view)
                        logger.info(f"✅ Updated existing announcement image (Message ID: {target_message_id})")
                        
                    except discord.NotFound:
                        logger.error(f"Message {target_message_id} not found")
                    except Exception as e:
                        logger.error(f"Error updating message: {e}")
                        
        except Exception as e:
            logger.error(f"Error updating existing announcement: {e}")

    async def add_persistent_view_to_existing_message(self):
        """Add the giveaway button to existing verification announcement"""
        try:
            import psycopg2
            DATABASE_URL = os.getenv('DATABASE_URL')

            if not DATABASE_URL:
                return

            conn = psycopg2.connect(DATABASE_URL)
            cur = conn.cursor()

            # Get the latest verification announcement message
            cur.execute("""
                SELECT message_id FROM verification_announcements_12h 
                WHERE guild_id = %s AND channel_id = %s AND is_active = true
                ORDER BY last_sent DESC LIMIT 1
            """, (self.guild_id, self.channel_id))

            result = cur.fetchone()
            conn.close()

            if result:
                message_id = result[0]
                guild = self.bot.get_guild(self.guild_id)
                if guild:
                    channel = guild.get_channel(self.channel_id)
                    if channel:
                        try:
                            message = await channel.fetch_message(message_id)
                            # Add the giveaway view to existing message
                            view = GiveawayView()
                            await message.edit(view=view)
                            logger.info(f"✅ Added giveaway button to existing message {message_id}")
                        except discord.NotFound:
                            logger.warning(f"Message {message_id} not found")
                        except discord.HTTPException as e:
                            logger.error(f"Failed to edit message {message_id}: {e}")

        except Exception as e:
            logger.error(f"Error adding persistent view to existing message: {e}")

    async def start_announcements(self):
        """Start the 12-hour verification announcement system with Discord native timestamps"""
        logger.info("🔒 Starting 12-Hour Verification Announcement System")

        # Check if we should send an announcement on startup
        should_send = await self.should_send_announcement()

        if should_send:
            logger.info("🚀 Sending verification announcement (12+ hours since last)")
            message = await self.send_verification_announcement()
            if message:
                await self.store_announcement(message.id)
                logger.info("✅ Sent verification announcement with countdown")
        else:
            logger.info("⏸️ Skipping announcement - sent recently")
            # Add giveaway button to existing announcement instead
            await self.add_persistent_view_to_existing_message()
        if not should_send:
            # Calculate time remaining until next announcement
            try:
                import psycopg2
                DATABASE_URL = os.getenv('DATABASE_URL')
                conn = psycopg2.connect(DATABASE_URL)
                cur = conn.cursor()
                cur.execute("""
                    SELECT last_sent FROM verification_announcements_12h 
                    WHERE guild_id = %s AND channel_id = %s AND is_active = true
                """, (self.guild_id, self.channel_id))
                result = cur.fetchone()
                conn.close()

                if result:
                    from datetime import timezone
                    last_sent = result[0]
                    if last_sent.tzinfo is None:
                        last_sent = last_sent.replace(tzinfo=timezone.utc)
                    time_since = (datetime.fromtimestamp(int(time.time()), timezone.utc) - last_sent).total_seconds()
                    time_remaining = 43200 - time_since  # 12 hours - time passed
                    hours_remaining = int(time_remaining / 3600)
                    minutes_remaining = int((time_remaining % 3600) / 60)
                    logger.info(f"⏳ Bot restarted - Next verification announcement in {hours_remaining}h {minutes_remaining}m")

                    # Wait until it's time to send the next announcement
                    await asyncio.sleep(max(time_remaining, 60))  # At least 1 minute
            except Exception as e:
                logger.error(f"Error calculating wait time: {e}")

        while True:
            try:
                # Check if it's time to send an announcement
                should_send = await self.should_send_announcement()
                if not should_send:
                    # Wait 1 minute before checking again
                    await asyncio.sleep(60)
                    continue

                # Send new verification announcement (which includes deleting old one)
                message = await self.send_verification_announcement()

                if message:
                    # Store the announcement in database
                    await self.store_announcement(message.id)

                    # Wait exactly 12 hours (43200 seconds) before next announcement
                    logger.info("⏰ Starting 12-hour countdown timer...")
                    await asyncio.sleep(43200)  # Always wait exactly 12 hours

                    # After 12 hours, immediately send new announcement and delete old one
                    logger.info("🎯 12 hours completed! Sending new announcement and deleting old one...")

                else:
                    # If message sending failed, wait and retry
                    await asyncio.sleep(300)

            except Exception as e:
                logger.error(f"Verification announcement error: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error

async def run_verification_announcements():
    """Run the verification announcement system"""
    logger.info("🚀 Starting Verification Announcement System...")

    try:
        # Set up Discord intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True

        bot = discord.Client(intents=intents)

        @bot.event
        async def on_ready():
            logger.info(f"🔒 Verification Announcement System connected as {bot.user}")

            # Add persistent view for giveaway button
            bot.add_view(GiveawayView())

            # Initialize announcement system
            announcer = VerificationAnnouncementSystem(bot)

            # Update the existing message with new image first
            await announcer.update_existing_announcement_image()

            # Start announcement loop
            await announcer.start_announcements()

        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN or DISCORD_BOT_TOKEN not found")

    except Exception as e:
        logger.error(f"Verification announcement system error: {e}")

if __name__ == "__main__":
    asyncio.run(run_verification_announcements())