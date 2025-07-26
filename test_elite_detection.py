#!/usr/bin/env python3
"""
Test Elite Aircraft Detection
Send a test notification with real elite aircraft information
"""

import discord
import asyncio
import logging
import os
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Real elite aircraft data for testing
ELITE_TEST_AIRCRAFT = {
    # Jeff Bezos - Gulfstream G650ER
    'N758PB': {
        'owner': 'Jeff Bezos (Amazon Founder)',
        'aircraft_type': 'Gulfstream G650ER',
        'manufacturer': 'Gulfstream',
        'tail_number': 'N758PB',
        'estimated_value': '$65,000,000',
        'typical_routes': ['Seattle (BFI)', 'Van Horn, TX (E60)', 'Los Angeles (LAX)'],
        'description': 'Ultra-long-range business jet used by Amazon founder'
    },
    
    # Elon Musk - Gulfstream G650ER
    'N628TS': {
        'owner': 'Elon Musk (Tesla/SpaceX CEO)',
        'aircraft_type': 'Gulfstream G650ER', 
        'manufacturer': 'Gulfstream',
        'tail_number': 'N628TS',
        'estimated_value': '$70,000,000',
        'typical_routes': ['Austin (AUS)', 'Los Angeles (LAX)', 'Hawthorne (HHR)'],
        'description': 'Primary aircraft for Tesla and SpaceX CEO'
    },
    
    # Bill Gates - Bombardier BD-700
    'N887WM': {
        'owner': 'Bill Gates (Microsoft Founder)',
        'aircraft_type': 'Bombardier BD-700 Global Express',
        'manufacturer': 'Bombardier',
        'tail_number': 'N887WM',
        'estimated_value': '$40,000,000',
        'typical_routes': ['Seattle (BFI)', 'New York (TEB)', 'San Francisco (SFO)'],
        'description': 'Microsoft founder\'s long-range business jet'
    },
    
    # Mark Cuban - Boeing 767-277
    'N767MC': {
        'owner': 'Mark Cuban (Dallas Mavericks Owner)',
        'aircraft_type': 'Boeing 767-277',
        'manufacturer': 'Boeing',
        'tail_number': 'N767MC',
        'estimated_value': '$144,000,000',
        'typical_routes': ['Dallas (DFW)', 'Los Angeles (LAX)', 'New York (JFK)'],
        'description': 'Converted airliner used as private jet by Mavericks owner'
    }
}

async def send_test_elite_notification():
    """Send a test elite aircraft notification with real data"""
    
    # Discord bot setup
    TOKEN = os.getenv('DISCORD_BOT_TOKEN')
    if not TOKEN:
        logger.error("Discord bot token not found")
        return
    
    # Target channel for notifications
    CHANNEL_ID = 1398434597968019547  # vessel-tracking channel
    
    # Select test aircraft (Elon Musk's jet)
    test_aircraft = ELITE_TEST_AIRCRAFT['N628TS']
    
    # Create Discord client
    intents = discord.Intents.default()
    client = discord.Client(intents=intents)
    
    @client.event
    async def on_ready():
        logger.info(f"Connected as {client.user}")
        
        try:
            channel = client.get_channel(CHANNEL_ID)
            if not channel:
                logger.error(f"Channel {CHANNEL_ID} not found")
                await client.close()
                return
            
            # Create elite aircraft embed
            embed = discord.Embed(
                title="🛩️ ELITE AIRCRAFT DETECTED",
                description=f"**{test_aircraft['owner']}** aircraft detected in flight",
                color=0xFFD700,  # Gold color for elite
                timestamp=datetime.utcnow()
            )
            
            # Aircraft details
            embed.add_field(
                name="✈️ Aircraft Information",
                value=f"""
**Aircraft:** {test_aircraft['aircraft_type']}
**Registration:** {test_aircraft['tail_number']}
**Manufacturer:** {test_aircraft['manufacturer']}
**Estimated Value:** {test_aircraft['estimated_value']}
                """.strip(),
                inline=False
            )
            
            # Owner information
            embed.add_field(
                name="👤 Owner Details",
                value=f"""
**Owner:** {test_aircraft['owner']}
**Description:** {test_aircraft['description']}
                """.strip(),
                inline=False
            )
            
            # Flight information (simulated)
            embed.add_field(
                name="🗺️ Flight Details",
                value=f"""
**Altitude:** 41,000 ft
**Speed:** 485 kts
**Heading:** 090° (East)
**Location:** Over Texas, USA
**Typical Routes:** {', '.join(test_aircraft['typical_routes'])}
                """.strip(),
                inline=False
            )
            
            # Set aircraft image (Gulfstream G650ER)
            embed.set_image(url="https://www.gulfstream.com/sites/default/files/2023-02/G650ER-in-flight-over-water.jpg")
            
            # Set manufacturer logo
            embed.set_thumbnail(url="https://logos-world.net/wp-content/uploads/2023/01/Gulfstream-Logo.png")
            
            # Footer with detection info
            embed.set_footer(
                text="Elite Aircraft Tracker • Test Detection • Multi-Source Validation",
                icon_url="https://cdn.discordapp.com/emojis/✈️.png"
            )
            
            # Send the notification
            message = await channel.send(embed=embed)
            logger.info(f"✅ Sent elite aircraft test notification - Message ID: {message.id}")
            logger.info(f"Aircraft: {test_aircraft['aircraft_type']} ({test_aircraft['tail_number']})")
            logger.info(f"Owner: {test_aircraft['owner']}")
            
        except Exception as e:
            logger.error(f"Error sending test notification: {e}")
        
        finally:
            await client.close()
    
    # Connect and send
    await client.start(TOKEN)

if __name__ == "__main__":
    asyncio.run(send_test_elite_notification())