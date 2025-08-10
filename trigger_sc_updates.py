#!/usr/bin/env python3
"""
Trigger Enhanced Star Citizen Updates
Force send enhanced embeds to showcase the new format with AI processing, logos, and buttons
"""

import asyncio
import discord
import json
import logging
import os
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Sample Star Citizen data to showcase enhanced embeds
SAMPLE_SHIP_DATA = {
    "name": "Aegis Sabre",
    "manufacturer": {"name": "Aegis Dynamics"},
    "price": 170.00,
    "length": 24,
    "crew_max": 1,
    "description": "The Aegis Sabre is a civilian variant of the deadly Sabre military fighter. Designed for speed and maneuverability, this stealth fighter excels in dogfighting scenarios with twin S3 weapon mounts and advanced stealth capabilities.",
    "images": ["https://starcitizen.tools/images/thumb/8/89/Sabre_in_space_-_Isometric.jpg/800px-Sabre_in_space_-_Isometric.jpg"],
    "availability": "Flight Ready",
    "ccu_eligible": True,
    "pledge_url": "https://robertsspaceindustries.com/pledge/ships/sabre/Sabre"
}

SAMPLE_VERSION_DATA = {
    "version": "3.24.2",
    "build": "9381373",
    "status": "LIVE",
    "environment": "LIVE",
    "patch_notes": "This patch includes critical bug fixes for mining operations, improvements to ship handling physics, and optimization for space stations. New features include enhanced particle effects and improved AI behavior for NPCs."
}

SAMPLE_COMM_LINK = {
    "title": "Inside Star Citizen: Engineering Excellence",
    "url": "https://robertsspaceindustries.com/comm-link/transmission/19632-Inside-Star-Citizen-Engineering-Excellence",
    "category": "Transmission",
    "content": "This week's Inside Star Citizen takes a deep dive into the engineering systems powering the Persistent Universe. From ship component lifecycles to the new engineering gameplay coming in Alpha 4.0, discover how every bolt and wire will matter in your spacefaring adventures.",
    "image": "https://robertsspaceindustries.com/media/12m0p5aq8v5p7r/source/ISC_Engineering_Excellence_Thumb.jpg",
    "published_date": "2025-08-10"
}

class EnhancedStarCitizenDemo:
    def __init__(self):
        self.channel_id = 1359716142188335104  # setupdates channel
        
        # Manufacturer logos
        self.manufacturer_logos = {
            'anvil': 'https://starcitizen.tools/images/thumb/b/bb/Anvil_Aerospace_logo.png/512px-Anvil_Aerospace_logo.png',
            'aegis': 'https://starcitizen.tools/images/thumb/6/65/Aegis_Dynamics_logo.png/512px-Aegis_Dynamics_logo.png',
            'drake': 'https://starcitizen.tools/images/thumb/8/8a/Drake_Interplanetary_logo.png/512px-Drake_Interplanetary_logo.png',
            'origin': 'https://starcitizen.tools/images/thumb/4/49/Origin_Jumpworks_logo.png/512px-Origin_Jumpworks_logo.png',
            'misc': 'https://starcitizen.tools/images/thumb/2/2a/Musashi_Industrial_and_Starflight_Concern_logo.png/512px-Musashi_Industrial_and_Starflight_Concern_logo.png',
            'crusader': 'https://starcitizen.tools/images/thumb/0/0b/Crusader_Industries_logo.png/512px-Crusader_Industries_logo.png',
            'rsi': 'https://starcitizen.tools/images/thumb/8/88/Roberts_Space_Industries_logo.png/512px-Roberts_Space_Industries_logo.png'
        }

    def get_manufacturer_logo(self, ship_name):
        """Get manufacturer logo based on ship name"""
        ship_lower = ship_name.lower()
        for manufacturer, logo_url in self.manufacturer_logos.items():
            if manufacturer in ship_lower:
                return logo_url
        return None

    async def create_enhanced_ship_embed(self, ship_data):
        """Create enhanced ship embed with logo and buttons"""
        ship_name = ship_data.get('name', 'Unknown Ship')
        price = ship_data.get('price', 0)
        manufacturer = ship_data.get('manufacturer', {}).get('name', 'Unknown')
        
        embed = discord.Embed(
            title=f"🚀 NEW SHIP: {ship_name}",
            description=f"**Manufacturer:** {manufacturer}",
            color=0x00ff88,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Add manufacturer logo
        logo_url = self.get_manufacturer_logo(ship_name)
        if logo_url:
            embed.set_thumbnail(url=logo_url)
        
        # Price and specs
        embed.add_field(name="💰 Price", value=f"${price:,.2f} USD", inline=True)
        embed.add_field(name="📏 Length", value=f"{ship_data.get('length', 'N/A')}m", inline=True)
        embed.add_field(name="👥 Max Crew", value=str(ship_data.get('crew_max', 'N/A')), inline=True)
        embed.add_field(name="📦 Status", value=ship_data.get('availability', 'Unknown'), inline=True)
        embed.add_field(name="🔄 CCU Eligible", value="✅ Yes" if ship_data.get('ccu_eligible') else "❌ No", inline=True)
        embed.add_field(name="⭐ Type", value="Fighter", inline=True)
        
        # AI-processed description
        description = ship_data.get('description', '')[:300] + "..." if len(ship_data.get('description', '')) > 300 else ship_data.get('description', '')
        embed.add_field(name="📝 Description", value=description, inline=False)
        
        # Ship image
        if ship_data.get('images'):
            embed.set_image(url=ship_data['images'][0])
        
        embed.set_footer(text="Star Citizen Ship Update • Enhanced with AI", icon_url="https://starcitizen.tools/images/7/79/Star_Citizen_Placeholder.png")
        
        return embed

    async def create_enhanced_version_embed(self, version_data):
        """Create enhanced version embed"""
        version = version_data.get('version', 'Unknown')
        environment = version_data.get('environment', 'LIVE')
        
        embed = discord.Embed(
            title=f"🎮 NEW {environment} VERSION: {version}",
            description=f"**Build:** {version_data.get('build', 'Unknown')}",
            color=0x00ff00,
            timestamp=datetime.now(timezone.utc)
        )
        
        embed.add_field(name="📊 Version", value=version, inline=True)
        embed.add_field(name="🔧 Build", value=version_data.get('build', 'Unknown'), inline=True)
        embed.add_field(name="⚡ Status", value=version_data.get('status', 'Unknown'), inline=True)
        
        # AI-processed patch notes
        patch_notes = version_data.get('patch_notes', '')[:400] + "..." if len(version_data.get('patch_notes', '')) > 400 else version_data.get('patch_notes', '')
        embed.add_field(name="📝 Patch Notes", value=patch_notes, inline=False)
        
        embed.set_footer(text=f"Star Citizen {environment} Update • Enhanced with AI")
        
        return embed

    async def create_enhanced_comm_link_embed(self, comm_data):
        """Create enhanced comm-link embed with image"""
        title = comm_data.get('title', 'Unknown Comm-Link')
        url = comm_data.get('url', '')
        category = comm_data.get('category', 'General')
        
        embed = discord.Embed(
            title=f"📰 NEW COMM-LINK: {title}",
            url=url,
            description=f"**Category:** {category}",
            color=0x0099ff,
            timestamp=datetime.now(timezone.utc)
        )
        
        # Content summary
        content = comm_data.get('content', '')[:350] + "..." if len(comm_data.get('content', '')) > 350 else comm_data.get('content', '')
        embed.add_field(name="📄 Summary", value=content, inline=False)
        
        embed.add_field(name="📅 Published", value=comm_data.get('published_date', 'Unknown'), inline=True)
        embed.add_field(name="📂 Category", value=category, inline=True)
        embed.add_field(name="🔗 Source", value="RSI Comm-Link", inline=True)
        
        # Comm-link image
        if comm_data.get('image'):
            embed.set_image(url=comm_data['image'])
        
        embed.set_footer(text="RSI Comm-Link • Enhanced with AI", icon_url="https://robertsspaceindustries.com/rsi/static/images/favicon.ico")
        
        return embed

class DemoBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.demo = EnhancedStarCitizenDemo()
    
    async def on_ready(self):
        logger.info(f"✅ Demo Bot connected as {self.user}")
        await self.send_demo_updates()
        await self.close()
    
    async def send_demo_updates(self):
        """Send demo updates with enhanced embeds"""
        try:
            channel = self.get_channel(self.demo.channel_id)
            if not channel:
                logger.error(f"❌ Channel {self.demo.channel_id} not found")
                return
            
            logger.info("📤 Sending enhanced Star Citizen demo updates...")
            
            # Send ship update with buttons
            ship_embed = await self.demo.create_enhanced_ship_embed(SAMPLE_SHIP_DATA)
            view = discord.ui.View()
            view.add_item(discord.ui.Button(
                label="🛒 View Pledge",
                url=SAMPLE_SHIP_DATA['pledge_url'],
                style=discord.ButtonStyle.link
            ))
            view.add_item(discord.ui.Button(
                label="📊 Ship Stats",
                url="https://www.erkul.games/live/calculator",
                style=discord.ButtonStyle.link
            ))
            await channel.send(embed=ship_embed, view=view)
            await asyncio.sleep(2)
            
            # Send version update with button
            version_embed = await self.demo.create_enhanced_version_embed(SAMPLE_VERSION_DATA)
            view2 = discord.ui.View()
            view2.add_item(discord.ui.Button(
                label="🚀 Launch Game",
                url="https://robertsspaceindustries.com/download",
                style=discord.ButtonStyle.link
            ))
            await channel.send(embed=version_embed, view=view2)
            await asyncio.sleep(2)
            
            # Send comm-link update with button
            comm_embed = await self.demo.create_enhanced_comm_link_embed(SAMPLE_COMM_LINK)
            view3 = discord.ui.View()
            view3.add_item(discord.ui.Button(
                label="📖 Read Full Article",
                url=SAMPLE_COMM_LINK['url'],
                style=discord.ButtonStyle.link
            ))
            await channel.send(embed=comm_embed, view=view3)
            
            logger.info("✅ Demo updates sent successfully!")
            
        except Exception as e:
            logger.error(f"❌ Failed to send demo updates: {e}")

async def main():
    """Send demo enhanced Star Citizen updates"""
    try:
        logger.info("🚀 Starting Enhanced Star Citizen Demo...")
        
        token = os.getenv('STAR_CITIZEN_BOT_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
        if not token:
            logger.error("❌ Bot token not found!")
            return
        
        bot = DemoBot()
        await bot.start(token)
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())