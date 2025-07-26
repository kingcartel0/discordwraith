#!/usr/bin/env python3

import asyncio
import discord
import os
import logging
import random
from datetime import datetime, timezone
from typing import Dict, List

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VesselMissileTestTracker:
    """Test vessel and missile tracking functionality"""
    
    def __init__(self):
        self.vessel_channel = 1398434597968019547  # vessel-tracking channel
        self.guild_id = 872042429472178208  # CARTEL guild
    
    async def generate_test_vessel(self) -> Dict:
        """Generate test vessel data"""
        vessels = [
            {
                'mmsi': '368123456',
                'vessel_name': 'USS ARLEIGH BURKE',
                'vessel_type': 'DESTROYER',
                'flag': 'US',
                'latitude': 36.1300 + random.uniform(-2, 2),
                'longitude': 5.3500 + random.uniform(-2, 2),
                'speed': random.uniform(12, 20),
                'course': random.randint(0, 359),
                'destination': 'NAPLES IT',
                'nearby_naval_base': 'Naval Station Naples',
                'threat_level': 'HIGH',
                'military_classification': 'Guided Missile Destroyer',
                'operational_status': 'Active Patrol',
                'source': 'Demo Maritime Intelligence'
            },
            {
                'mmsi': '232654321',
                'vessel_name': 'HMS DIAMOND',
                'vessel_type': 'FRIGATE',
                'flag': 'UK',
                'latitude': 35.8500 + random.uniform(-1, 1),
                'longitude': 14.5000 + random.uniform(-1, 1),
                'speed': random.uniform(15, 25),
                'course': random.randint(0, 359),
                'destination': 'GIBRALTAR',
                'nearby_naval_base': 'Naval Base Gibraltar',
                'threat_level': 'MEDIUM',
                'military_classification': 'Type 45 Destroyer',
                'operational_status': 'Transit',
                'source': 'Demo Maritime Intelligence'
            }
        ]
        return random.choice(vessels)
    
    async def generate_test_missile(self) -> Dict:
        """Generate test missile data"""
        missiles = [
            {
                'detection_type': 'BALLISTIC MISSILE TEST',
                'vehicle_type': 'Minuteman III ICBM',
                'launch_site': 'Vandenberg Space Force Base',
                'mission_type': 'Strategic Readiness Test',
                'threat_level': 'HIGH',
                'latitude': 34.7420,
                'longitude': -120.5724,
                'country': 'US',
                'detection_time': datetime.now(timezone.utc),
                'source': 'Military Intelligence Network',
                'status': 'ACTIVE TRACKING'
            },
            {
                'detection_type': 'SPACE LAUNCH',
                'vehicle_type': 'Falcon 9',
                'launch_site': 'Cape Canaveral',
                'mission_type': 'Starlink Deployment',
                'threat_level': 'CIVILIAN',
                'latitude': 28.3922,
                'longitude': -80.6077,
                'country': 'US',
                'detection_time': datetime.now(timezone.utc),
                'source': 'Military Intelligence Network',
                'status': 'ACTIVE TRACKING'
            }
        ]
        return random.choice(missiles)
    
    def get_vessel_emoji(self, vessel: Dict) -> str:
        """Get vessel emoji based on type"""
        vessel_type = vessel.get('vessel_type', '').upper()
        if 'DESTROYER' in vessel_type:
            return '⚔️'
        elif 'FRIGATE' in vessel_type:
            return '🛡️'
        elif 'CARRIER' in vessel_type:
            return '✈️'
        elif 'SUBMARINE' in vessel_type:
            return '🚤'
        else:
            return '🚢'
    
    def get_missile_emoji(self, detection: Dict) -> str:
        """Get missile emoji based on type"""
        detection_type = detection.get('detection_type', '').upper()
        if 'SPACE' in detection_type:
            return '🚀'
        elif 'ICBM' in detection_type or 'BALLISTIC' in detection_type:
            return '🚀'
        else:
            return '📡'
    
    async def send_vessel_notification(self, bot, vessel: Dict):
        """Send vessel notification"""
        try:
            guild = bot.get_guild(self.guild_id)
            if not guild:
                logger.error("Guild not found")
                return
            
            channel = guild.get_channel(self.vessel_channel)
            if not channel:
                logger.error("Vessel tracking channel not found")
                return
            
            vessel_emoji = self.get_vessel_emoji(vessel)
            threat_level = vessel.get('threat_level', 'MEDIUM')
            
            # Set color based on threat level
            if threat_level == 'HIGH':
                color = 0xff0000  # Red
            elif threat_level == 'MEDIUM':
                color = 0xff8c00  # Orange
            else:
                color = 0xffff00  # Yellow
            
            embed = discord.Embed(
                title=f"{vessel_emoji} MILITARY VESSEL DETECTED",
                description=f"**{vessel.get('vessel_name', 'Unknown Vessel')}**",
                color=color
            )
            
            # Vessel details
            embed.add_field(
                name="🚢 Vessel Information",
                value=f"**Type:** {vessel.get('vessel_type', 'Unknown')}\n"
                      f"**Flag:** {vessel.get('flag', 'Unknown')}\n"
                      f"**MMSI:** {vessel.get('mmsi', 'N/A')}",
                inline=True
            )
            
            # Location and movement
            if vessel.get('latitude') and vessel.get('longitude'):
                embed.add_field(
                    name="📍 Position & Movement",
                    value=f"**Coordinates:** {vessel['latitude']:.3f}°, {vessel['longitude']:.3f}°\n"
                          f"**Speed:** {vessel.get('speed', 0):.1f} knots\n"
                          f"**Course:** {vessel.get('course', 0)}°",
                    inline=True
                )
            
            # Threat assessment
            embed.add_field(
                name="⚠️ Assessment",
                value=f"**Threat Level:** {threat_level}\n"
                      f"**Classification:** {vessel.get('military_classification', 'Military Vessel')}\n"
                      f"**Status:** {vessel.get('operational_status', 'Active')}",
                inline=True
            )
            
            # Additional details
            if vessel.get('destination'):
                embed.add_field(
                    name="🎯 Destination",
                    value=f"**Port:** {vessel['destination']}",
                    inline=True
                )
            
            # Nearby naval base
            if vessel.get('nearby_naval_base'):
                embed.add_field(
                    name="🏛️ Nearby Naval Base",
                    value=f"**Base:** {vessel['nearby_naval_base']}",
                    inline=True
                )
            
            embed.set_footer(
                text=f"CARTEL Maritime Intelligence • {vessel.get('source', 'AIS Network')}",
                icon_url=guild.icon.url if guild.icon else None
            )
            
            await channel.send(embed=embed)
            logger.info(f"✅ Sent vessel notification for {vessel.get('vessel_name')} to channel {channel.id}")
            
        except Exception as e:
            logger.error(f"Error sending vessel notification: {e}")
    
    async def send_missile_notification(self, bot, detection: Dict):
        """Send missile notification"""
        try:
            guild = bot.get_guild(self.guild_id)
            if not guild:
                logger.error("Guild not found")
                return
            
            channel = guild.get_channel(self.vessel_channel)
            if not channel:
                logger.error("Missile tracking channel not found")
                return
            
            missile_emoji = self.get_missile_emoji(detection)
            threat_level = detection.get('threat_level', 'UNKNOWN')
            
            # Set color based on threat level
            if threat_level == 'HIGH':
                color = 0xff0000  # Red
            elif threat_level == 'MILITARY':
                color = 0xff8c00  # Orange
            else:
                color = 0x00ff00  # Green
            
            embed = discord.Embed(
                title=f"{missile_emoji} MISSILE/ROCKET DETECTION",
                description=f"**{detection.get('detection_type', 'Unknown Launch')}**",
                color=color
            )
            
            # Launch details
            embed.add_field(
                name="🚀 Launch Information",
                value=f"**Vehicle:** {detection.get('vehicle_type', 'Unknown')}\n"
                      f"**Site:** {detection.get('launch_site', 'Unknown Location')}\n"
                      f"**Mission:** {detection.get('mission_type', 'Classified')}",
                inline=True
            )
            
            # Location
            if detection.get('latitude') and detection.get('longitude'):
                embed.add_field(
                    name="📍 Location",
                    value=f"**Coordinates:** {detection['latitude']:.3f}°, {detection['longitude']:.3f}°\n"
                          f"**Country:** {detection.get('country', 'Unknown')}\n"
                          f"**Status:** {detection.get('status', 'Active')}",
                    inline=True
                )
            
            # Threat assessment
            embed.add_field(
                name="⚠️ Threat Assessment",
                value=f"**Level:** {threat_level}\n"
                      f"**Type:** {detection.get('detection_type', 'Unknown')}\n"
                      f"**Source:** {detection.get('source', 'Intelligence Network')}",
                inline=True
            )
            
            # Detection time
            detection_time = detection.get('detection_time')
            if detection_time:
                embed.add_field(
                    name="🕐 Detection Time",
                    value=f"**UTC:** {detection_time.strftime('%H:%M:%S')}\n"
                          f"**Date:** {detection_time.strftime('%Y-%m-%d')}",
                    inline=True
                )
            
            embed.set_footer(
                text=f"CARTEL Military Intelligence • {detection.get('source', 'Military Intelligence Network')}",
                icon_url=guild.icon.url if guild.icon else None
            )
            
            await channel.send(embed=embed)
            logger.info(f"✅ Sent missile notification for {detection.get('detection_type')} to channel {channel.id}")
            
        except Exception as e:
            logger.error(f"Error sending missile notification: {e}")

async def test_notifications():
    """Test vessel and missile notifications"""
    intents = discord.Intents.default()
    intents.message_content = True
    
    bot = discord.Client(intents=intents)
    tracker = VesselMissileTestTracker()
    
    @bot.event
    async def on_ready():
        logger.info(f"Test tracker connected as {bot.user}")
        
        try:
            # Test vessel notification
            vessel = await tracker.generate_test_vessel()
            await tracker.send_vessel_notification(bot, vessel)
            
            # Wait a moment
            await asyncio.sleep(3)
            
            # Test missile notification
            missile = await tracker.generate_test_missile()
            await tracker.send_missile_notification(bot, missile)
            
            logger.info("✅ Test notifications sent successfully")
            
        except Exception as e:
            logger.error(f"Error in test: {e}")
        finally:
            await bot.close()
    
    await bot.start(os.getenv('DISCORD_BOT_TOKEN'))

if __name__ == "__main__":
    asyncio.run(test_notifications())