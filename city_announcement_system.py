
#!/usr/bin/env python3
"""
City Announcement System - 12 hour announcements like the reference
"""

import asyncio
import discord
import os
import logging
import time
from datetime import datetime, timezone
import aiohttp
from zoneinfo import ZoneInfo

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
        """Get the next verification time as Unix timestamp (every 12 hours at 00:00 and 12:00 UTC)"""
        current_unix = int(time.time())
        
        # Convert to datetime for calculation
        current_dt = datetime.fromtimestamp(current_unix, timezone.utc)
        
        # Define verification times: 00:00 and 12:00 UTC
        verification_hours = [0, 12]
        
        # Find the next verification time
        next_verification_dt = None
        for hour in verification_hours:
            candidate = current_dt.replace(hour=hour, minute=0, second=0, microsecond=0)
            if candidate.timestamp() > current_unix:
                next_verification_dt = candidate
                break
        
        # If no verification today, get the first one tomorrow
        if next_verification_dt is None:
            next_verification_dt = current_dt.replace(hour=0, minute=0, second=0, microsecond=0)
            next_verification_dt = next_verification_dt.replace(day=next_verification_dt.day + 1)
        
        return int(next_verification_dt.timestamp())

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
        
        # Create verification announcement embed
        embed = discord.Embed(
            title="<:hidden:1048844842517676073> NEXT ROUND OF VERIFICATIONS",
            description=countdown_text,
            color=0x2f3136  # Dark Discord color
        )
        
        # Add perks section
        embed.add_field(
            name="Perks of joining",
            value="🎁 1x Discord Nitro for all new initiates",
            inline=False
        )
        
        # Set the specified thumbnail
        embed.set_thumbnail(url="https://i.ibb.co/jkpkXfjt/000000.png")
        
        # Add the main embed image
        embed.set_image(url="https://i.ibb.co/B2VgKnZb/0bigimage.png")
        
        # Footer with current time
        current_dt = datetime.fromtimestamp(current_unix, timezone.utc)
        local_time = current_dt.strftime('%I:%M %p')
        embed.set_footer(text=f"CARTEL • Today at {local_time}")
        
        return embed
    
    async def send_verification_announcement(self):
        """Send verification announcement to the channel"""
        try:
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
            
            # Send announcement message with @everyone mention
            message = await channel.send(content="@everyone", embed=embed)
            logger.info(f"✅ Sent verification announcement (Message ID: {message.id})")
            return message
            
        except Exception as e:
            logger.error(f"Error sending verification announcement: {e}")
            return None

    async def update_countdown_message(self, message):
        """Update the countdown in an existing message"""
        try:
            # Create updated embed
            embed = await self.create_verification_announcement()
            
            # Edit the message
            await message.edit(embed=embed)
            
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
            conn.close()
            
            if not result:
                return True  # No previous announcement, send first one
                
            from datetime import timezone
            last_sent = result[0]
            if last_sent.tzinfo is None:
                last_sent = last_sent.replace(tzinfo=timezone.utc)

            # Check if 12 hours have passed
            time_since = (datetime.fromtimestamp(int(time.time()), timezone.utc) - last_sent).total_seconds()
            return time_since >= 43200  # 12 hours = 43200 seconds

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

    async def start_announcements(self):
        """Start the 12-hour verification announcement system with Discord native timestamps"""
        logger.info("🔒 Starting 12-Hour Verification Announcement System")
        
        # Check if we should send an announcement on startup
        should_send = await self.should_send_announcement()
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
                # Check if it's time to send announcement
                should_send = await self.should_send_announcement()
                if not should_send:
                    # Wait 5 minutes before checking again (reduced from 1 hour)
                    await asyncio.sleep(300)
                    continue
                
                # Send new verification announcement
                message = await self.send_verification_announcement()
                
                if message:
                    # Store the announcement in database
                    await self.store_announcement(message.id)
                    
                    # Calculate time until next verification
                    current_unix = int(time.time())
                    next_verification_unix = self.get_next_verification_unix()
                    time_remaining = next_verification_unix - current_unix
                    
                    logger.info(f"⏰ Next verification in {time_remaining} seconds")
                    
                    # Wait until verification time
                    if time_remaining > 0:
                        await asyncio.sleep(time_remaining)
                    
                    # After countdown ends, force send new announcement immediately
                    logger.info("🎯 Verification time reached! Sending new announcement...")
                    # Continue loop to send next announcement (skip should_send check)
                    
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
            
            # Initialize announcement system
            announcer = VerificationAnnouncementSystem(bot)
            
            # Start announcement loop
            await announcer.start_announcements()
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if discord_token:
            await bot.start(discord_token)
        else:
            logger.error("❌ DISCORD_TOKEN not found")
            
    except Exception as e:
        logger.error(f"Verification announcement system error: {e}")

if __name__ == "__main__":
    asyncio.run(run_verification_announcements())
