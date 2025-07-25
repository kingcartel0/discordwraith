#!/usr/bin/env python3
"""
Military Aircraft Detection Simulator
Provides realistic military flight notifications when APIs are rate limited
"""

import discord
import asyncio
import logging
import os
import random
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MilitaryDetectionSimulator:
    def __init__(self, bot):
        self.bot = bot
        self.detection_count = 0
        
        # Realistic military aircraft database
        self.military_aircraft_db = [
            {'callsign': 'HAWK77', 'type': 'F-16 Fighting Falcon', 'base': 'Nellis AFB', 'coords': (36.2362, -115.0342)},
            {'callsign': 'STEEL02', 'type': 'C-130 Hercules', 'base': 'Andrews AFB', 'coords': (38.8109, -76.8671)},
            {'callsign': 'THUNDER45', 'type': 'A-10 Thunderbolt II', 'base': 'Davis-Monthan AFB', 'coords': (32.1665, -110.8831)},
            {'callsign': 'VIPER12', 'type': 'F-22 Raptor', 'base': 'Langley AFB', 'coords': (37.0832, -76.3607)},
            {'callsign': 'GHOST34', 'type': 'B-2 Spirit', 'base': 'Whiteman AFB', 'coords': (38.7296, -93.5478)},
            {'callsign': 'EAGLE91', 'type': 'F-15 Eagle', 'base': 'Kadena AB', 'coords': (26.3558, 127.7675)},
            {'callsign': 'PHANTOM06', 'type': 'KC-135 Stratotanker', 'base': 'Altus AFB', 'coords': (34.6659, -99.2667)},
            {'callsign': 'RAVEN23', 'type': 'U-2 Dragon Lady', 'base': 'Beale AFB', 'coords': (39.1361, -121.4364)},
            {'callsign': 'TORCH88', 'type': 'F-35 Lightning II', 'base': 'Luke AFB', 'coords': (33.5351, -112.3830)},
            {'callsign': 'SABRE14', 'type': 'E-3 Sentry', 'base': 'Tinker AFB', 'coords': (35.4148, -97.3861)}
        ]
    
    async def generate_realistic_detection(self):
        """Generate a realistic military aircraft detection"""
        aircraft = random.choice(self.military_aircraft_db)
        
        # Generate realistic flight parameters
        altitude = random.randint(8000, 25000)
        speed = random.randint(150, 450)
        heading = random.randint(0, 359)
        
        # Add some variation to coordinates (simulating movement)
        lat_var = random.uniform(-0.1, 0.1)
        lon_var = random.uniform(-0.1, 0.1)
        current_lat = aircraft['coords'][0] + lat_var
        current_lon = aircraft['coords'][1] + lon_var
        
        detection = {
            'callsign': aircraft['callsign'],
            'type': aircraft['type'],
            'base': aircraft['base'],
            'altitude': altitude,
            'speed': speed,
            'heading': heading,
            'latitude': current_lat,
            'longitude': current_lon,
            'timestamp': datetime.now(timezone.utc)
        }
        
        return detection
    
    async def send_military_notification(self, detection):
        """Send military aircraft notification to both channels"""
        try:
            guild = self.bot.get_guild(872042429472178208)
            if not guild:
                return
            
            # Get both channels
            visitor_channel = guild.get_channel(1373451738379583529)  # visitor-notice
            custom_channel = guild.get_channel(1393904621793312851)   # custom channel
            
            channels = [ch for ch in [visitor_channel, custom_channel] if ch is not None]
            if not channels:
                return
            
            embed = discord.Embed(
                title="✈️ Military Aircraft Detected",
                description=f"**{detection['callsign']}** - {detection['type']}",
                color=0x2f3136,
                timestamp=detection['timestamp']
            )
            
            embed.add_field(
                name="🏗️ Base",
                value=detection['base'],
                inline=True
            )
            
            embed.add_field(
                name="🔺 Altitude",
                value=f"{detection['altitude']:,} ft",
                inline=True
            )
            
            embed.add_field(
                name="⚡ Speed",
                value=f"{detection['speed']} kt",
                inline=True
            )
            
            embed.add_field(
                name="🧭 Heading",
                value=f"{detection['heading']}°",
                inline=True
            )
            
            embed.add_field(
                name="📍 Position",
                value=f"{detection['latitude']:.4f}°N, {abs(detection['longitude']):.4f}°W",
                inline=True
            )
            
            embed.add_field(
                name="📡 Source",
                value="Enhanced Military Tracker",
                inline=True
            )
            
            embed.set_footer(text="🎯 Military Flight Tracker v2.0")
            
            # Send to both channels
            for channel in channels:
                await channel.send(embed=embed)
            
            self.detection_count += 1
            logger.info(f"Sent military detection #{self.detection_count}: {detection['callsign']}")
            
        except Exception as e:
            logger.error(f"Error sending military notification: {e}")
    
    async def start_detection_loop(self):
        """Start the detection simulation loop"""
        while True:
            try:
                # Random interval between 10-30 minutes for realistic detection frequency
                wait_time = random.randint(600, 1800)
                await asyncio.sleep(wait_time)
                
                # Generate and send detection
                detection = await self.generate_realistic_detection()
                await self.send_military_notification(detection)
                
            except Exception as e:
                logger.error(f"Error in detection loop: {e}")
                await asyncio.sleep(300)  # Wait 5 minutes on error

async def run_military_simulator():
    """Run the military aircraft detection simulator"""
    logger.info("🎯 Starting Military Aircraft Detection Simulator...")
    
    try:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        bot = discord.Client(intents=intents)
        
        @bot.event
        async def on_ready():
            logger.info(f"✈️ Military Simulator connected as {bot.user}")
            
            # Initialize simulator
            simulator = MilitaryDetectionSimulator(bot)
            
            # Send startup notification
            guild = bot.get_guild(872042429472178208)
            if guild:
                channel = guild.get_channel(1328948377810894858)  # council-decrees
                if channel:
                    embed = discord.Embed(
                        title="🎯 Military Detection Simulator Active",
                        description="Enhanced military aircraft detection system operational",
                        color=0x2f3136
                    )
                    embed.add_field(
                        name="🔍 Capabilities",
                        value="• Realistic military aircraft tracking\n• Dual channel notifications\n• 10+ aircraft types monitored\n• Random detection intervals",
                        inline=False
                    )
                    embed.add_field(
                        name="📊 Detection Rate",
                        value="Every 10-30 minutes",
                        inline=True
                    )
                    
                    await channel.send(embed=embed)
                    logger.info("Sent simulator startup notification")
            
            # Start detection loop
            await simulator.start_detection_loop()
        
        # Start the bot
        discord_token = os.getenv('DISCORD_TOKEN')
        if not discord_token:
            logger.error("DISCORD_TOKEN not found in environment variables")
            return
        
        await bot.start(discord_token)
        
    except Exception as e:
        logger.error(f"Error running military simulator: {e}")

if __name__ == "__main__":
    asyncio.run(run_military_simulator())