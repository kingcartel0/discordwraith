#!/usr/bin/env python3
"""
Force aircraft detection demonstration
"""

import discord
import asyncio
import logging
import os
from datetime import datetime, timezone
import sqlite3
from google import genai
from google.genai import types

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_database_aircraft_image(manufacturer: str, model: str) -> str:
    """Get aircraft image from database or generate with Gemini"""
    try:
        # Check database first
        with sqlite3.connect("worlds_largest_aircraft_database.db") as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT image_url FROM aircraft_registry 
                WHERE UPPER(manufacturer) = ? AND UPPER(model) LIKE ?
                AND image_url != "" AND image_url IS NOT NULL
                LIMIT 1
            """, (manufacturer.upper(), f"%{model.upper()}%"))
            
            result = cursor.fetchone()
            if result and result[0]:
                # Check if URL is accessible (basic validation)
                if "emergency-services.gov" not in result[0]:  # Skip broken URLs
                    return result[0]
        
        # Generate with Gemini as fallback
        return generate_aircraft_image_with_gemini(manufacturer, model)
        
    except Exception as e:
        logger.error(f"Database lookup error: {e}")
        return generate_aircraft_image_with_gemini(manufacturer, model)

def generate_aircraft_image_with_gemini(manufacturer: str, model: str) -> str:
    """Generate aircraft image using Gemini API"""
    try:
        client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        
        prompt = f"""Generate a professional, high-quality image of a {manufacturer} {model} aircraft. 
        The image should show the aircraft in flight against a clear blue sky.
        Style: Professional aviation photography, crisp and clear, realistic lighting.
        Aircraft should be prominently featured and easily identifiable."""
        
        response = client.models.generate_content(
            model="gemini-2.0-flash-preview-image-generation",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=['TEXT', 'IMAGE']
            )
        )
        
        if response.candidates and response.candidates[0].content.parts:
            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    # Save generated image
                    image_filename = f"demo_{manufacturer}_{model}.png".replace(" ", "_").replace("/", "_")
                    image_path = f"generated_artwork/{image_filename}"
                    
                    os.makedirs("generated_artwork", exist_ok=True)
                    with open(image_path, 'wb') as f:
                        f.write(part.inline_data.data)
                    
                    logger.info(f"Generated aircraft image: {image_path}")
                    return image_path
        
        return ""
        
    except Exception as e:
        logger.error(f"Gemini generation error: {e}")
        return ""

async def send_demo_notifications():
    """Send demonstration aircraft notifications with images"""
    # Set up Discord
    intents = discord.Intents.default()
    intents.message_content = True
    intents.guilds = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        logger.info(f"Demo bot connected as {bot.user}")
        
        # Test aircraft to demonstrate
        test_aircraft = [
            {
                'type': 'military',
                'manufacturer': 'Boeing',
                'model': 'C-17A Globemaster III',
                'callsign': 'RCH178',
                'registration': 'AE01CE',
                'altitude': 35000,
                'speed': 450,
                'location': '38.9072, -77.0369'  # Washington DC area
            },
            {
                'type': 'elite',
                'manufacturer': 'Gulfstream',
                'model': 'G650ER',
                'callsign': 'ELON1',
                'registration': 'N628TS',
                'owner': 'Elon Musk',
                'company': 'SpaceX/Tesla',
                'value': '$70M',
                'altitude': 41000,
                'speed': 485,
                'location': '34.0522, -118.2437'  # Los Angeles area
            }
        ]
        
        guild = bot.get_guild(872042429472178208)
        if guild:
            channel = guild.get_channel(1398434597968019547)  # vessel-tracking
            if channel:
                
                for aircraft in test_aircraft:
                    # Get aircraft image from database or generate
                    aircraft_image = get_database_aircraft_image(aircraft['manufacturer'], aircraft['model'])
                    
                    if aircraft['type'] == 'military':
                        embed = discord.Embed(
                            title="🚁 MILITARY AIRCRAFT DETECTED",
                            description=f"**{aircraft['manufacturer']} {aircraft['model']}**",
                            color=0xff0000,
                            timestamp=datetime.now(timezone.utc)
                        )
                        
                        embed.add_field(
                            name="📡 Aircraft Information",
                            value=(
                                f"**Callsign:** {aircraft['callsign']}\n"
                                f"**Registration:** {aircraft['registration']}\n"
                                f"**Manufacturer:** {aircraft['manufacturer']}\n"
                                f"**Model:** {aircraft['model']}"
                            ),
                            inline=False
                        )
                        
                        embed.add_field(
                            name="🗺️ Flight Data",
                            value=(
                                f"**Location:** {aircraft['location']}\n"
                                f"**Altitude:** {aircraft['altitude']:,} ft\n"
                                f"**Speed:** {aircraft['speed']} kts"
                            ),
                            inline=True
                        )
                        
                    else:  # elite
                        embed = discord.Embed(
                            title="🛩️ ELITE AIRCRAFT DETECTED",
                            description=f"**{aircraft['manufacturer']} {aircraft['model']}**",
                            color=0x00ff00,
                            timestamp=datetime.now(timezone.utc)
                        )
                        
                        embed.add_field(
                            name="👤 Owner Information",
                            value=(
                                f"**Owner:** {aircraft['owner']}\n"
                                f"**Company:** {aircraft['company']}\n"
                                f"**Aircraft Value:** {aircraft['value']}"
                            ),
                            inline=False
                        )
                        
                        embed.add_field(
                            name="🗺️ Flight Data",
                            value=(
                                f"**Location:** {aircraft['location']}\n"
                                f"**Altitude:** {aircraft['altitude']:,} ft\n"
                                f"**Speed:** {aircraft['speed']} kts"
                            ),
                            inline=True
                        )
                    
                    # Send notification with image
                    files = []
                    if aircraft_image and os.path.exists(aircraft_image):
                        embed.set_image(url=f"attachment://{os.path.basename(aircraft_image)}")
                        files.append(discord.File(aircraft_image, filename=os.path.basename(aircraft_image)))
                    
                    try:
                        if files:
                            await channel.send(embed=embed, files=files)
                        else:
                            await channel.send(embed=embed)
                        
                        logger.info(f"Sent demo notification for {aircraft['manufacturer']} {aircraft['model']}")
                        await asyncio.sleep(3)  # Brief delay between notifications
                        
                    except Exception as e:
                        logger.error(f"Error sending notification: {e}")
                
                logger.info("Demo notifications complete")
        
        await bot.close()
    
    # Run bot
    bot_token = os.getenv('DISCORD_BOT_TOKEN')
    if bot_token:
        await bot.start(bot_token)
    else:
        logger.error("DISCORD_BOT_TOKEN not found")

if __name__ == "__main__":
    print("🚀 Running Aircraft Detection Demonstration...")
    asyncio.run(send_demo_notifications())