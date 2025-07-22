#!/usr/bin/env python3
"""
Star Citizen Commands Integration
Comprehensive command system for Star Citizen database
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging
from typing import Optional, Dict, Any
from utils.comprehensive_sc_database import comprehensive_sc_db
from utils.sc_ship_tracker_enhanced import enhanced_ship_tracker

logger = logging.getLogger(__name__)

class SCCommands:
    """Star Citizen command integration class"""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = comprehensive_sc_db(bot)
        self.tracker = enhanced_ship_tracker(bot)
        
    def setup_commands(self):
        """Setup all Star Citizen commands"""
        
        @self.bot.tree.command(name="sc-ship", description="Get comprehensive Star Citizen ship information with authentic imagery")
        @app_commands.describe(ship_name="Name of the Star Citizen ship to look up")
        async def sc_ship_command(interaction: discord.Interaction, ship_name: str):
            """Get comprehensive ship information with authentic imagery"""
            await interaction.response.defer()
            
            try:
                # Get comprehensive ship data from database
                ship_data = await self.db.get_ship_with_images(ship_name)
                
                if not ship_data:
                    embed = discord.Embed(
                        title="🔍 Ship Not Found",
                        description=f"No ship found matching '{ship_name}'. Try checking the spelling or using a different name.",
                        color=0xff0000
                    )
                    await interaction.followup.send(embed=embed)
                    return
                
                # Create comprehensive ship embed with authentic data
                embed = await self.tracker.get_ship_update_embed(ship_data['name'], "ship_info")
                
                if embed:
                    await interaction.followup.send(embed=embed)
                else:
                    await interaction.followup.send("❌ Error creating ship information display")
                
                logger.info(f"Ship lookup for '{ship_name}' by {interaction.user}")
                
            except Exception as e:
                logger.error(f"Error in sc-ship command: {e}")
                await interaction.followup.send("❌ An error occurred while looking up ship information")
        
        @self.bot.tree.command(name="sc-database-status", description="Check Star Citizen database status and statistics")
        async def sc_database_status_command(interaction: discord.Interaction):
            """Check comprehensive SC database status"""
            await interaction.response.defer(ephemeral=True)
            
            try:
                import psycopg2
                from psycopg2.extras import RealDictCursor
                import os
                
                conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
                cur = conn.cursor(cursor_factory=RealDictCursor)
                
                # Get database statistics
                stats = {}
                
                # Ship count
                cur.execute("SELECT COUNT(*) as count FROM sc_ships_comprehensive")
                ship_result = cur.fetchone()
                stats['ships'] = ship_result['count'] if ship_result else 0
                
                # Manufacturer count
                cur.execute("SELECT COUNT(*) as count FROM sc_manufacturers_comprehensive")
                mfg_result = cur.fetchone()
                stats['manufacturers'] = mfg_result['count'] if mfg_result else 0
                
                # Image count
                cur.execute("SELECT COUNT(*) as count FROM sc_image_library")
                img_result = cur.fetchone()
                stats['images'] = img_result['count'] if img_result else 0
                
                # News count
                cur.execute("SELECT COUNT(*) as count FROM sc_news_comprehensive")
                news_result = cur.fetchone()
                stats['news'] = news_result['count'] if news_result else 0
                
                # Recent updates
                cur.execute("""
                    SELECT COUNT(*) as count FROM sc_ships_comprehensive 
                    WHERE last_updated > NOW() - INTERVAL '24 hours'
                """)
                recent_result = cur.fetchone()
                stats['recent_updates'] = recent_result['count'] if recent_result else 0
                
                cur.close()
                conn.close()
                
                embed = discord.Embed(
                    title="🚀 Star Citizen Database Status",
                    color=0x00d4ff,
                    timestamp=discord.utils.utcnow()
                )
                
                embed.add_field(
                    name="📊 Database Statistics",
                    value=f"🚢 **Ships:** {stats['ships']:,}\n"
                          f"🏭 **Manufacturers:** {stats['manufacturers']:,}\n"
                          f"🖼️ **Images:** {stats['images']:,}\n"
                          f"📰 **News Articles:** {stats['news']:,}",
                    inline=True
                )
                
                embed.add_field(
                    name="📈 Recent Activity",
                    value=f"🔄 **Updates (24h):** {stats['recent_updates']:,}\n"
                          f"🟢 **Database Status:** Online\n"
                          f"⚡ **Monitoring:** Active\n"
                          f"🔍 **Data Quality:** Authentic",
                    inline=True
                )
                
                embed.add_field(
                    name="🔧 System Features",
                    value="✅ Authentic RSI imagery\n"
                          "✅ Real-time price monitoring\n"
                          "✅ CCU tracking\n"
                          "✅ Warbond notifications\n"
                          "✅ Manufacturer logos\n"
                          "✅ Comprehensive specifications",
                    inline=False
                )
                
                embed.set_footer(
                    text="Enterprise-level Star Citizen database • Authentic RSI data",
                    icon_url="https://cdn.cloudflare.steamstatic.com/steamcommunity/public/images/apps/71240/69ee8c96b4393004bac16ace63b22eef4b2bb15b.jpg"
                )
                
                await interaction.followup.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error in sc-database-status command: {e}")
                await interaction.followup.send("❌ Error accessing database status")
        
        @self.bot.tree.command(name="sc-manufacturer", description="Get Star Citizen manufacturer information with authentic branding")
        @app_commands.describe(manufacturer="Name of the Star Citizen manufacturer")
        async def sc_manufacturer_command(interaction: discord.Interaction, manufacturer: str):
            """Get comprehensive manufacturer information"""
            await interaction.response.defer()
            
            try:
                import psycopg2
                from psycopg2.extras import RealDictCursor
                import os
                
                conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
                cur = conn.cursor(cursor_factory=RealDictCursor)
                
                # Get manufacturer data
                cur.execute("""
                    SELECT * FROM sc_manufacturers_comprehensive 
                    WHERE name ILIKE %s OR code ILIKE %s
                    LIMIT 1
                """, (f"%{manufacturer}%", f"%{manufacturer}%"))
                
                manufacturer_data = cur.fetchone()
                
                if not manufacturer_data:
                    embed = discord.Embed(
                        title="🔍 Manufacturer Not Found",
                        description=f"No manufacturer found matching '{manufacturer}'.",
                        color=0xff0000
                    )
                    await interaction.followup.send(embed=embed)
                    return
                
                # Get ships by this manufacturer
                cur.execute("""
                    SELECT name, price_usd, availability_status FROM sc_ships_comprehensive 
                    WHERE manufacturer ILIKE %s 
                    ORDER BY price_usd DESC NULLS LAST 
                    LIMIT 5
                """, (f"%{manufacturer_data['name']}%",))
                
                ships = cur.fetchall()
                cur.close()
                conn.close()
                
                # Create manufacturer embed
                embed = discord.Embed(
                    title=f"🏭 {manufacturer_data['name']}",
                    description=manufacturer_data.get('description', 'Premier spacecraft manufacturer'),
                    color=0x00d4ff,
                    timestamp=discord.utils.utcnow()
                )
                
                # Company info
                company_info = []
                if manufacturer_data.get('code'):
                    company_info.append(f"**Code:** {manufacturer_data['code']}")
                if manufacturer_data.get('headquarters'):
                    company_info.append(f"**HQ:** {manufacturer_data['headquarters']}")
                if manufacturer_data.get('founded'):
                    company_info.append(f"**Founded:** {manufacturer_data['founded']}")
                if manufacturer_data.get('ceo'):
                    company_info.append(f"**CEO:** {manufacturer_data['ceo']}")
                
                if company_info:
                    embed.add_field(
                        name="🏢 Company Information",
                        value="\n".join(company_info),
                        inline=True
                    )
                
                # Featured ships
                if ships:
                    ship_list = []
                    for ship in ships:
                        price_str = f" (${ship['price_usd']:,.0f})" if ship['price_usd'] else ""
                        status_emoji = {
                            'Available': '✅',
                            'Limited': '⚠️',
                            'CCU Only': '🔄',
                            'Unavailable': '❌'
                        }.get(ship['availability_status'], '📊')
                        ship_list.append(f"{status_emoji} **{ship['name']}**{price_str}")
                    
                    embed.add_field(
                        name="🚢 Featured Ships",
                        value="\n".join(ship_list),
                        inline=True
                    )
                
                # Set manufacturer logo if available
                if manufacturer_data.get('logo_url'):
                    embed.set_thumbnail(url=manufacturer_data['logo_url'])
                
                # Set banner if available
                if manufacturer_data.get('banner_image_url'):
                    embed.set_image(url=manufacturer_data['banner_image_url'])
                
                embed.set_footer(
                    text="Star Citizen Manufacturer Database • Authentic RSI data"
                )
                
                await interaction.followup.send(embed=embed)
                
                logger.info(f"Manufacturer lookup for '{manufacturer}' by {interaction.user}")
                
            except Exception as e:
                logger.error(f"Error in sc-manufacturer command: {e}")
                await interaction.followup.send("❌ Error looking up manufacturer information")
        
        logger.info("✅ Star Citizen commands registered successfully")

# Global setup function
def setup_sc_commands(bot):
    """Setup Star Citizen commands on the bot"""
    sc_commands = SCCommands(bot)
    sc_commands.setup_commands()
    return sc_commands