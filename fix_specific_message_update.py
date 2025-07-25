#!/usr/bin/env python3
"""
Fix Specific Message Update
Ensure only message 1397917959112101899 gets updated with dropdown and buttons
"""

import discord
from discord.ext import commands
import asyncio
import logging
import os
import json
import psycopg2
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MessageFixer(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        super().__init__(command_prefix='!', intents=intents)

    async def on_ready(self):
        logger.info(f"✅ Connected as {self.user}")
        
        # Target the specific message
        guild = self.get_guild(872042429472178208)
        if not guild:
            logger.error("❌ CARTEL guild not found")
            await self.close()
            return
        
        channel = guild.get_channel(1373451738379583529)
        if not channel:
            logger.error("❌ Target channel not found")
            await self.close()
            return
        
        try:
            # Fetch the specific message
            message = await channel.fetch_message(1397917959112101899)
            logger.info(f"✅ Found target message: {message.id}")
            
            # Create enhanced embed with dropdown and buttons
            embed = discord.Embed(
                title="🌍 CARTEL Global Presence",
                description="**Currently Monitoring:** Toronto, CA 🇨🇦\n\nWelcome to our exclusive Star Citizen organization with global operations.",
                color=0x00d4ff
            )
            
            # Add server thumbnail and banner
            embed.set_thumbnail(url=guild.icon.url if guild.icon else None)
            
            embed.add_field(
                name="🇨🇦 Toronto, CA",
                value="☀️ **Local Time**\n12:06 PM\nSaturday, July 25, 2025",
                inline=True
            )
            
            embed.add_field(
                name="🌤️ **Weather**",
                value="24°C • Clouds\n💧 65%",
                inline=True
            )
            
            embed.add_field(
                name="🔗 **Quick Links**",
                value="[Official Website](https://joincartel.org/) • [Contact Us](mailto:wealth@joincartel.org)",
                inline=False
            )
            
            embed.set_footer(text="🇨🇦 City 14 of 21 • Last updated: 12:06 UTC")
            
            # Create persistent view with dropdown and button
            from utils.persistent_views import PersistentCityMonitoringView
            view = PersistentCityMonitoringView()
            
            # Update the specific message
            await message.edit(embed=embed, view=view)
            logger.info(f"✅ UPDATED SPECIFIC MESSAGE {message.id} with dropdown and buttons")
            
            # Store persistent view in database
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()
            
            view_data = {
                "type": "city_monitoring",
                "components": [
                    {
                        "type": "select",
                        "custom_id": "persistent_interest_select",
                        "placeholder": "Are you interested in joining CARTEL?",
                        "options": [
                            {"emoji": "✅", "label": "Yes, I'm interested in joining!", "value": "interested"},
                            {"emoji": "👀", "label": "Just browsing for now", "value": "browsing"},
                            {"emoji": "🏆", "label": "Already a member", "value": "member"}
                        ]
                    },
                    {
                        "type": "button",
                        "label": "🎫 Open Ticket",
                        "style": "green", 
                        "custom_id": "persistent_open_ticket"
                    }
                ]
            }
            
            cur.execute("""
                INSERT INTO persistent_views (message_id, channel_id, guild_id, view_type, view_data)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (message_id) DO UPDATE SET
                view_type = EXCLUDED.view_type,
                view_data = EXCLUDED.view_data,
                updated_at = NOW()
            """, (message.id, channel.id, guild.id, "city_monitoring", json.dumps(view_data)))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Stored persistent view for message {message.id}")
            logger.info("🎯 SPECIFIC MESSAGE UPDATE COMPLETE!")
            
        except discord.NotFound:
            logger.error("❌ Target message not found")
        except Exception as e:
            logger.error(f"❌ Error updating message: {e}")
        
        await self.close()

async def main():
    """Fix the specific message"""
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        logger.error("❌ DISCORD_TOKEN not found")
        return
    
    bot = MessageFixer()
    
    try:
        logger.info("🎯 Fixing specific message 1397917959112101899...")
        await bot.start(token)
    except Exception as e:
        logger.error(f"❌ Message fix failed: {e}")
    finally:
        if not bot.is_closed():
            await bot.close()

if __name__ == "__main__":
    asyncio.run(main())