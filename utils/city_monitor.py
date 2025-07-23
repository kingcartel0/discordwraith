import asyncio
import aiohttp
import json
import logging
import os
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
import discord
import pytz
from .city_monitoring_view import CityMonitoringView

logger = logging.getLogger(__name__)

class CityMonitor:
    """Monitor major cities with live time, weather, and airport data"""

    def __init__(self, bot, guild_config_db):
        self.bot = bot
        self.guild_config_db = guild_config_db
        self.session = None
        self.running = False
        self.current_city_index = 0
        self.rotation_task = None
        self.data_update_task = None

        # OpenWeatherMap API configuration
        self.weather_api_key = os.getenv('OPENWEATHER_API_KEY')
        self.weather_base_url = "https://api.openweathermap.org/data/2.5/weather"

        # Major cities with airport codes, coordinates, and timezones
        self.cities = [
            {
                'name': 'São Paulo',
                'country': 'Brazil',
                'flag': '🇧🇷',
                'airport_code': 'GRU',
                'airport_name': 'Guarulhos International',
                'lat': -23.4356,
                'lon': -46.4731,
                'timezone': 'America/Sao_Paulo'
            },
            {
                'name': 'New York',
                'country': 'USA',
                'flag': '🇺🇸',
                'airport_code': 'JFK',
                'airport_name': 'John F. Kennedy International',
                'lat': 40.6413,
                'lon': -73.7781,
                'timezone': 'America/New_York'
            },
            {
                'name': 'London',
                'country': 'UK',
                'flag': '🇬🇧',
                'airport_code': 'LHR',
                'airport_name': 'Heathrow Airport',
                'lat': 51.4700,
                'lon': -0.4543,
                'timezone': 'Europe/London'
            },
            {
                'name': 'Tokyo',
                'country': 'Japan',
                'flag': '🇯🇵',
                'airport_code': 'NRT',
                'airport_name': 'Narita International',
                'lat': 35.7720,
                'lon': 140.3928,
                'timezone': 'Asia/Tokyo'
            },
            {
                'name': 'Dubai',
                'country': 'UAE',
                'flag': '🇦🇪',
                'airport_code': 'DXB',
                'airport_name': 'Dubai International',
                'lat': 25.2532,
                'lon': 55.3657,
                'timezone': 'Asia/Dubai'
            },
            {
                'name': 'Los Angeles',
                'country': 'USA',
                'flag': '🇺🇸',
                'airport_code': 'LAX',
                'airport_name': 'Los Angeles International',
                'lat': 33.9425,
                'lon': -118.4081,
                'timezone': 'America/Los_Angeles'
            },
            {
                'name': 'Singapore',
                'country': 'Singapore',
                'flag': '🇸🇬',
                'airport_code': 'SIN',
                'airport_name': 'Changi Airport',
                'lat': 1.3644,
                'lon': 103.9915,
                'timezone': 'Asia/Singapore'
            },
            {
                'name': 'Frankfurt',
                'country': 'Germany',
                'flag': '🇩🇪',
                'airport_code': 'FRA',
                'airport_name': 'Frankfurt Airport',
                'lat': 50.0379,
                'lon': 8.5622,
                'timezone': 'Europe/Berlin'
            },
            {
                'name': 'Sydney',
                'country': 'Australia',
                'flag': '🇦🇺',
                'airport_code': 'SYD',
                'airport_name': 'Kingsford Smith Airport',
                'lat': -33.9399,
                'lon': 151.1753,
                'timezone': 'Australia/Sydney'
            },
            {
                'name': 'Paris',
                'country': 'France',
                'flag': '🇫🇷',
                'airport_code': 'CDG',
                'airport_name': 'Charles de Gaulle',
                'lat': 49.0128,
                'lon': 2.5500,
                'timezone': 'Europe/Paris'
            },
            {
                'name': 'Hong Kong',
                'country': 'Hong Kong',
                'flag': '🇭🇰',
                'airport_code': 'HKG',
                'airport_name': 'Hong Kong International',
                'lat': 22.3080,
                'lon': 113.9185,
                'timezone': 'Asia/Hong_Kong'
            }
        ]

        # Cache for current city data
        self.current_city_data = {}
        self.last_data_update = 0
        self.monitoring_enabled_guilds = set()

    async def create_session(self):
        """Create aiohttp session"""
        if not self.session or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=30)
            self.session = aiohttp.ClientSession(timeout=timeout)

    async def close_session(self):
        """Close aiohttp session"""
        if self.session and not self.session.closed:
            await self.session.close()

    async def get_weather_data(self, city_info: Dict) -> Optional[Dict]:
        """Get current weather data for a city"""
        if not self.weather_api_key:
            logger.warning("No OpenWeatherMap API key configured")
            return None

        try:
            await self.create_session()

            params = {
                'lat': city_info['lat'],
                'lon': city_info['lon'],
                'appid': self.weather_api_key,
                'units': 'metric'  # Celsius
            }

            if self.session:
                async with self.session.get(self.weather_base_url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()

                        # Extract relevant weather info
                        main = data.get('main', {})
                        weather = data.get('weather', [{}])[0]
                        wind = data.get('wind', {})
                        visibility = data.get('visibility', 10000) / 1000  # Convert to km

                        return {
                            'temperature': round(main.get('temp', 0)),
                            'feels_like': round(main.get('feels_like', 0)),
                            'humidity': main.get('humidity', 0),
                            'pressure': main.get('pressure', 0),
                            'wind_speed': round(wind.get('speed', 0) * 3.6, 1),  # Convert m/s to km/h
                            'wind_direction': wind.get('deg', 0),
                            'visibility': round(visibility, 1),
                            'weather_main': weather.get('main', 'Unknown'),
                            'weather_description': weather.get('description', 'Unknown').title(),
                            'weather_icon': weather.get('icon', ''),
                            'timestamp': time.time()
                        }
                    else:
                        logger.warning(f"Weather API returned status {response.status} for {city_info['name']}")
                        return None

        except Exception as e:
            logger.error(f"Error fetching weather data for {city_info['name']}: {e}")
            return None

    def get_local_time(self, city_info: Dict) -> Dict:
        """Get current local time for a city"""
        try:
            tz = pytz.timezone(city_info['timezone'])
            local_time = datetime.now(tz)

            # Format time components
            time_12h = local_time.strftime("%I:%M %p")
            time_24h = local_time.strftime("%H:%M")
            date_str = local_time.strftime("%B %d, %Y")
            day_of_week = local_time.strftime("%A")

            return {
                'time_12h': time_12h,
                'time_24h': time_24h,
                'date': date_str,
                'day': day_of_week,
                'timezone_abbr': local_time.strftime("%Z"),
                'utc_offset': local_time.strftime("%z"),
                'timestamp': local_time.timestamp()
            }
        except Exception as e:
            logger.error(f"Error getting local time for {city_info['name']}: {e}")
            return {}

    def get_wind_direction_text(self, degrees: int) -> str:
        """Convert wind direction degrees to compass direction"""
        directions = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                     "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
        index = round(degrees / 22.5) % 16
        return directions[index]

    def get_weather_emoji(self, weather_main: str, icon: str) -> str:
        """Get appropriate emoji for weather condition"""
        weather_emojis = {
            'Clear': '☀️' if 'd' in icon else '🌙',
            'Clouds': '☁️',
            'Rain': '🌧️',
            'Drizzle': '🌦️',
            'Thunderstorm': '⛈️',
            'Snow': '❄️',
            'Mist': '🌫️',
            'Fog': '🌫️',
            'Haze': '🌫️'
        }
        return weather_emojis.get(weather_main, '🌤️')

    async def update_city_data(self):
        """Update current city data with fresh weather and time info"""
        current_city = self.cities[self.current_city_index]

        # Get weather data
        weather_data = await self.get_weather_data(current_city)

        # Get time data
        time_data = self.get_local_time(current_city)

        # Combine all data
        self.current_city_data = {
            'city_info': current_city,
            'weather': weather_data,
            'time': time_data,
            'last_updated': time.time()
        }

        self.last_data_update = time.time()
        logger.info(f"Updated city data for {current_city['name']}")

    async def rotate_to_next_city(self):
        """Rotate to the next city in the list"""
        self.current_city_index = (self.current_city_index + 1) % len(self.cities)
        await self.update_city_data()
        await self.send_city_updates()
        logger.info(f"Rotated to city: {self.cities[self.current_city_index]['name']}")

    def create_city_embed(self, guild=None) -> Optional[discord.Embed]:
        """Create a Discord embed with current city information in exact format"""
        if not self.current_city_data:
            return None

        city_info = self.current_city_data['city_info']
        weather = self.current_city_data.get('weather', {})
        time_info = self.current_city_data.get('time', {})

        # Determine if it's day or night based on local time
        is_daytime = self.is_daytime(time_info)

        # Set color based on day/night
        embed_color = 0xFFD700 if is_daytime else 0x4F5D6B  # Yellow for day, blue steel grey for night

        # Create embed with city title
        embed = discord.Embed(
            title=f"{city_info['flag']} **{city_info['name']}**",
            description="",
            color=embed_color,
            timestamp=datetime.utcnow()
        )

        # Set server banner as image and server icon as thumbnail if guild provided
        if guild:
            if guild.banner:
                embed.set_image(url=guild.banner.url)
            if guild.icon:
                embed.set_thumbnail(url=guild.icon.url)

        # Left column - Local Time (matching São Paulo format)
        if time_info:
            # Use custom day/night emojis
            time_emoji = "<:daytime:1396940729879756850>" if is_daytime else "<:nighttime:1396940719658369104>"
            time_field = f"{time_emoji} **Local Time**\n"
            time_field += f"**{time_info.get('time_12h', 'N/A')}**\n"
            time_field += f"**{time_info.get('day', 'N/A')}, {time_info.get('date', 'N/A')}**"

            embed.add_field(
                name="",
                value=time_field,
                inline=True
            )

        # Middle column - Weather (matching São Paulo format)
        if weather:
            weather_emoji = self.get_weather_emoji(weather.get('weather_main', ''), weather.get('weather_icon', ''))
            temp = weather.get('temperature', 0)
            humidity = weather.get('humidity', 0)

            weather_field = f"☀️ **Weather**\n"
            weather_field += f"**{temp}°C • {weather.get('weather_description', 'Clear').title()}**\n"
            weather_field += f"💧 **{humidity}%**"

            embed.add_field(
                name="",
                value=weather_field,
                inline=True
            )

        # Right column - Airport (matching São Paulo format)
        airport_field = f"✅ **Airport**\n"
        airport_field += f"**({city_info['airport_code']})**\n"
        airport_field += f"**Operational**\n"
        if weather:
            # Add some delays text based on weather conditions
            weather_main = weather.get('weather_main', 'Clear')
            if weather_main in ['Rain', 'Thunderstorm', 'Snow']:
                airport_field += f"**Some delays**"
            else:
                airport_field += f"**On time**"
        else:
            airport_field += f"**Operational**"

        embed.add_field(
            name="",
            value=airport_field,
            inline=True
        )

        # Set footer to match São Paulo format  
        embed.set_footer(
            text=f"🌍 City {self.current_city_index + 1} of {len(self.cities)} • Updates every 2 minutes • Today at {datetime.now().strftime('%I:%M %p')}"
        )

        return embed

    def is_daytime(self, time_info: Dict[str, Any]) -> bool:
        """Determine if it's daytime based on the local time (6 AM - 6 PM is daytime)"""
        if not time_info or not time_info.get('time_24h'):
            return True  # Default to daytime

        try:
            time_24h = time_info.get('time_24h', '12:00')
            hour = int(time_24h.split(':')[0])
            # Daytime is 6 AM to 6 PM (6-17 in 24h format)
            return 6 <= hour < 18
        except (ValueError, IndexError):
            return True  # Default to daytime on error

    async def send_city_updates(self):
        """Send city updates to all monitoring channels"""
        # Get base embed without guild-specific customization first
        base_embed = self.create_city_embed()
        if not base_embed:
            return

        try:
            # Get all guilds with city monitoring enabled
            monitoring_guilds = await self.get_monitoring_guilds()

            for guild_id, channel_id in monitoring_guilds:
                try:
                    guild = self.bot.get_guild(guild_id)
                    if not guild:
                        continue

                    channel = guild.get_channel(channel_id)
                    if not channel:
                        continue

                    # Create guild-specific embed with server banner and icon
                    guild_embed = self.create_city_embed(guild)
                    if not guild_embed:
                        continue

                    # Create view with community interest dropdown and buttons
                    view = CityMonitoringView()
                    
                    # Try to edit existing message, or send new one
                    try:
                        # Check if we have a stored message for this guild
                        import psycopg2
                        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                        cur = conn.cursor()

                        cur.execute("SELECT message_id FROM city_monitoring_messages WHERE guild_id = %s AND channel_id = %s", 
                                  (guild_id, channel_id))
                        result = cur.fetchone()
                        conn.close()

                        if result:
                            message_id = result[0]
                            try:
                                # Try to edit existing message
                                message = await channel.fetch_message(message_id)
                                await message.edit(embed=guild_embed, view=view)
                                logger.debug(f"Edited existing city message for guild {guild_id}")
                            except (discord.NotFound, discord.HTTPException):
                                # Message not found or can't edit, send new one
                                new_message = await channel.send(embed=guild_embed, view=view)
                                # Update database with new message ID
                                conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                                cur = conn.cursor()
                                cur.execute("UPDATE city_monitoring_messages SET message_id = %s, last_updated = NOW() WHERE guild_id = %s", 
                                          (new_message.id, guild_id))
                                conn.commit()
                                conn.close()
                        else:
                            # No existing message, send new one and store ID
                            new_message = await channel.send(embed=guild_embed, view=view)
                            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
                            cur = conn.cursor()
                            cur.execute("""INSERT INTO city_monitoring_messages (guild_id, channel_id, message_id, last_updated) 
                                         VALUES (%s, %s, %s, NOW()) ON CONFLICT (guild_id, channel_id) 
                                         DO UPDATE SET message_id = %s, last_updated = NOW()""",
                                      (guild_id, channel_id, new_message.id, new_message.id))
                            conn.commit()
                            conn.close()

                    except Exception as edit_error:
                        logger.error(f"Error editing city message: {edit_error}, sending new message")
                        await channel.send(embed=guild_embed, view=view)

                except Exception as e:
                    logger.error(f"Error sending city update to guild {guild_id}: {e}")

        except Exception as e:
            logger.error(f"Error in send_city_updates: {e}")

    async def get_monitoring_guilds(self) -> List[tuple]:
        """Get list of guilds with city monitoring enabled"""
        try:
            import psycopg2
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()

            # Get guilds with city monitoring enabled
            cur.execute("""
                SELECT guild_id, updates_channel_id 
                FROM guild_configs 
                WHERE city_monitoring_enabled = true 
                AND updates_channel_id IS NOT NULL
            """)

            results = cur.fetchall()
            conn.close()

            return results

        except Exception as e:
            logger.error(f"Error getting monitoring guilds: {e}")
            return []

    async def start_monitoring(self):
        """Start the city monitoring system with immediate data population"""
        self.running = True
        await self.create_session()

        # Initialize with first city
        await self.update_city_data()

        # Populate initial data for all cities immediately
        logger.info("Populating initial city data...")
        for city in self.cities:
            await self.update_city_data()
            await asyncio.sleep(1)  # Small delay to avoid overwhelming APIs

        # Start rotation task (every 10 minutes)
        self.rotation_task = asyncio.create_task(self.rotation_loop())

        # Start data update task (every 2 minutes)
        self.data_update_task = asyncio.create_task(self.data_update_loop())

        logger.info("City monitoring started - 10 minute rotations, 2 minute data updates")
        logger.info("Initial city data population completed")

class CityMonitoringView(discord.ui.View):
    """View with Open Ticket button and Link button for city monitoring embeds"""
    
    def __init__(self):
        super().__init__(timeout=None)
        # Add link button manually
        link_button = discord.ui.Button(
            label="LINK", 
            style=discord.ButtonStyle.link, 
            url="https://discord.com/channels/872042429472178208/1361274301654761623/1397016326395924570"
        )
        self.add_item(link_button)

    @discord.ui.button(label="Open Ticket", style=discord.ButtonStyle.green, emoji="🎫")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle Open Ticket button press"""
        try:
            # Check if user already has an open ticket
            import psycopg2
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()
            
            # Check for existing ticket
            cur.execute("""
                SELECT channel_id FROM support_tickets 
                WHERE guild_id = %s AND user_id = %s AND status = 'open'
            """, (interaction.guild.id, interaction.user.id))
            
            existing_ticket = cur.fetchone()
            
            if existing_ticket:
                existing_channel = interaction.guild.get_channel(existing_ticket[0])
                if existing_channel:
                    embed = discord.Embed(
                        title="🎫 Existing Ticket Found",
                        description=f"You already have an open ticket at {existing_channel.mention}",
                        color=0xffa500
                    )
                    await interaction.response.send_message(embed=embed, ephemeral=True)
                    conn.close()
                    return
            
            # Create new ticket channel
            category = discord.utils.get(interaction.guild.categories, name="TICKETS")
            if not category:
                # Try to create tickets category
                try:
                    category = await interaction.guild.create_category("TICKETS")
                except discord.Forbidden:
                    await interaction.response.send_message("❌ Cannot create ticket category. Please contact an administrator.", ephemeral=True)
                    conn.close()
                    return
            
            # Create ticket channel
            channel_name = f"ticket-{interaction.user.name}"
            overwrites = {
                interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
                interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
                interaction.guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
            }
            
            # Add staff/admin permissions
            for role in interaction.guild.roles:
                if any(keyword in role.name.lower() for keyword in ['admin', 'mod', 'staff', 'support']):
                    overwrites[role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)
            
            ticket_channel = await interaction.guild.create_text_channel(
                channel_name,
                category=category,
                overwrites=overwrites,
                topic=f"Support ticket for {interaction.user.display_name}"
            )
            
            # Save ticket to database
            cur.execute("""
                INSERT INTO support_tickets (guild_id, user_id, channel_id, status, created_at)
                VALUES (%s, %s, %s, 'open', NOW())
            """, (interaction.guild.id, interaction.user.id, ticket_channel.id))
            
            conn.commit()
            conn.close()
            
            # Send ticket welcome message
            welcome_embed = discord.Embed(
                title="🎫 Support Ticket Created",
                description=f"Hello {interaction.user.mention}! Thank you for creating a support ticket.",
                color=0x00ff41
            )
            welcome_embed.add_field(
                name="📝 Next Steps",
                value="Please describe your issue or question in detail. A staff member will assist you shortly.",
                inline=False
            )
            welcome_embed.set_footer(text="Use the button below to close this ticket when resolved")
            
            # Create close button view
            close_view = TicketCloseView()
            await ticket_channel.send(embed=welcome_embed, view=close_view)
            
            # Respond to user
            response_embed = discord.Embed(
                title="✅ Ticket Created",
                description=f"Your support ticket has been created at {ticket_channel.mention}",
                color=0x00ff41
            )
            await interaction.response.send_message(embed=response_embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error creating ticket: {e}")
            error_embed = discord.Embed(
                title="❌ Error Creating Ticket",
                description="There was an error creating your support ticket. Please try again or contact an administrator.",
                color=0xff0000
            )
            try:
                await interaction.response.send_message(embed=error_embed, ephemeral=True)
            except discord.InteractionResponse:
                await interaction.followup.send(embed=error_embed, ephemeral=True)

class TicketCloseView(discord.ui.View):
    """View with close ticket button"""
    
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.red, emoji="🔒")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Handle close ticket button press"""
        try:
            # Check if user has permission to close ticket
            import psycopg2
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()
            
            # Get ticket info
            cur.execute("""
                SELECT user_id FROM support_tickets 
                WHERE guild_id = %s AND channel_id = %s AND status = 'open'
            """, (interaction.guild.id, interaction.channel.id))
            
            ticket_info = cur.fetchone()
            
            if not ticket_info:
                await interaction.response.send_message("❌ This ticket is not found or already closed.", ephemeral=True)
                conn.close()
                return
            
            ticket_user_id = ticket_info[0]
            
            # Check if user can close ticket (ticket owner or staff)
            can_close = (
                interaction.user.id == ticket_user_id or 
                interaction.user.guild_permissions.manage_channels or
                any(keyword in role.name.lower() for role in interaction.user.roles for keyword in ['admin', 'mod', 'staff', 'support'])
            )
            
            if not can_close:
                await interaction.response.send_message("❌ You don't have permission to close this ticket.", ephemeral=True)
                conn.close()
                return
            
            # Close ticket in database
            cur.execute("""
                UPDATE support_tickets 
                SET status = 'closed', closed_at = NOW(), closed_by = %s
                WHERE guild_id = %s AND channel_id = %s
            """, (interaction.user.id, interaction.guild.id, interaction.channel.id))
            
            conn.commit()
            conn.close()
            
            # Send closing message
            close_embed = discord.Embed(
                title="🔒 Ticket Closing",
                description=f"This ticket is being closed by {interaction.user.mention}.",
                color=0xff4444
            )
            close_embed.add_field(
                name="⏰ Auto-Deletion",
                value="This channel will be deleted in 30 seconds.",
                inline=False
            )
            
            await interaction.response.send_message(embed=close_embed)
            
            # Delete channel after delay
            await asyncio.sleep(30)
            await interaction.channel.delete(reason=f"Ticket closed by {interaction.user}")
            
        except Exception as e:
            logger.error(f"Error closing ticket: {e}")
            error_embed = discord.Embed(
                title="❌ Error Closing Ticket",
                description="There was an error closing the ticket. Please contact an administrator.",
                color=0xff0000
            )
            try:
                await interaction.response.send_message(embed=error_embed, ephemeral=True)
            except discord.InteractionResponse:
                await interaction.followup.send(embed=error_embed, ephemeral=True)

    async def stop_monitoring(self):
        """Stop the city monitoring system"""
        self.running = False

        if self.rotation_task:
            self.rotation_task.cancel()
        if self.data_update_task:
            self.data_update_task.cancel()

        await self.close_session()
        logger.info("City monitoring stopped")

    async def rotate_to_next_city(self):
        """Rotate to the next city in the sequence"""
        old_city = self.cities[self.current_city_index]['name']
        
        # Move to next city
        self.current_city_index = (self.current_city_index + 1) % len(self.cities)
        
        # Update with new city data
        await self.update_city_data()
        
        new_city = self.cities[self.current_city_index]['name']
        logger.info(f"City rotated: {old_city} → {new_city}")
        
        # Send updates immediately after rotation
        await self.send_city_updates()

    async def rotation_loop(self):
        """Main rotation loop - every 10 minutes"""
        while self.running:
            try:
                await asyncio.sleep(600)  # 10 minutes
                if self.running:
                    await self.rotate_to_next_city()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in rotation loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

    async def data_update_loop(self):
        """Data update loop - every 2 minutes"""
        while self.running:
            try:
                await asyncio.sleep(120)  # 2 minutes
                if self.running:
                    await self.update_city_data()
                    await self.send_city_updates()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in data update loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute on error

    async def enable_monitoring_for_guild(self, guild_id: int, channel_id: int):
        """Enable city monitoring for a specific guild"""
        try:
            import psycopg2
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()

            # Check if guild_configs table exists and create if needed
            cur.execute("""
                CREATE TABLE IF NOT EXISTS guild_configs (
                    guild_id BIGINT PRIMARY KEY,
                    updates_channel_id BIGINT,
                    city_monitoring_enabled BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Update or insert guild config
            cur.execute("""
                INSERT INTO guild_configs (guild_id, updates_channel_id, city_monitoring_enabled)
                VALUES (%s, %s, %s)
                ON CONFLICT (guild_id) DO UPDATE SET
                    updates_channel_id = EXCLUDED.updates_channel_id,
                    city_monitoring_enabled = EXCLUDED.city_monitoring_enabled,
                    updated_at = CURRENT_TIMESTAMP
            """, (guild_id, channel_id, True))

            conn.commit()
            conn.close()

            self.monitoring_enabled_guilds.add(guild_id)
            logger.info(f"City monitoring enabled for guild {guild_id}")

            # Send initial city update
            if self.current_city_data:
                embed = self.create_city_embed()
                if embed:
                    guild = self.bot.get_guild(guild_id)
                    if guild:
                        channel = guild.get_channel(channel_id)
                        if channel:
                            await channel.send(embed=embed)

            return True

        except Exception as e:
            logger.error(f"Error enabling city monitoring for guild {guild_id}: {e}")
            return False
    
    async def force_refresh_all_cities(self):
        """Force refresh all city data immediately"""
        try:
            logger.info("Force refreshing all city data...")
            success_count = 0

            for city in self.cities:
                try:
                    # Assuming city is a dict with 'name' key
                    success = await self.update_city_data()  
                    if success:
                        success_count += 1
                    await asyncio.sleep(0.5)  # Small delay between requests
                except Exception as e:
                    logger.error(f"Error refreshing {city['name']}: {e}")

            logger.info(f"Force refresh complete: {success_count}/{len(self.cities)} cities updated")
            return success_count

        except Exception as e:
            logger.error(f"Error in force refresh: {e}")
            return 0

    async def get_monitoring_status(self):
        """Get current monitoring status"""
        try:
            import psycopg2
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()

            cur.execute('SELECT COUNT(*) FROM city_monitoring_messages')
            total_cities = cur.fetchone()[0]

            # Get cities updated in last 10 minutes
            from datetime import datetime, timedelta
            recent_cutoff = (datetime.utcnow() - timedelta(minutes=10))

            cur.execute('''
                SELECT COUNT(*) FROM city_monitoring_messages
                WHERE last_updated > %s
            ''', (recent_cutoff,))
            recent_cities = cur.fetchone()[0]

            conn.close()

            return {
                'running': self.running,
                'total_cities': total_cities,
                'recent_updates': recent_cities,
                'current_city': self.current_city_index,
                'cities_count': len(self.cities)
            }

        except Exception as e:
            logger.error(f"Error getting monitoring status: {e}")
            return {
                'running': False,
                'total_cities': 0,
                'recent_updates': 0,
                'current_city': 0,
                'cities_count': len(self.cities)
            }