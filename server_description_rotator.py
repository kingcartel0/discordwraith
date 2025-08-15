#!/usr/bin/env python3
"""
Server Description Rotator
Automatically changes Discord server description every 10 minutes
cycling through different languages with the same message.
"""

import discord
from discord.ext import commands, tasks
import asyncio
import logging
import os
from datetime import datetime, timezone
from typing import List, Dict
import random
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Sentry monitoring
from utils.sentry_config import init_sentry, capture_workflow_exception, add_breadcrumb
init_sentry("Server Description Rotator")

# Initialize DataDog monitoring
from utils.datadog_config import init_datadog, track_server_rotation
datadog_monitor = init_datadog("Server Description Rotator")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ServerDescriptionRotator:
    """Manages automatic server description rotation in multiple languages"""
    
    def __init__(self, bot_token: str, guild_id: int):
        self.bot_token = bot_token
        self.guild_id = guild_id
        self.client = None
        self.current_language_index = 0
        
        # Base message to translate
        self.base_message = "Exclusive Community — All new members receive 1 month of Nitro."
        
        # Translated messages in different languages
        self.translated_messages = [
            {
                "language": "English",
                "code": "EN",
                "message": "Exclusive Community — All new members receive 1 month of Nitro."
            },
            {
                "language": "Spanish",
                "code": "ES", 
                "message": "Comunidad Exclusiva — Todos los nuevos miembros reciben 1 mes de Nitro."
            },
            {
                "language": "French",
                "code": "FR",
                "message": "Communauté Exclusive — Tous les nouveaux membres reçoivent 1 mois de Nitro."
            },
            {
                "language": "German", 
                "code": "DE",
                "message": "Exklusive Gemeinschaft — Alle neuen Mitglieder erhalten 1 Monat Nitro."
            },
            {
                "language": "Italian",
                "code": "IT",
                "message": "Comunità Esclusiva — Tutti i nuovi membri ricevono 1 mese di Nitro."
            },
            {
                "language": "Portuguese",
                "code": "PT",
                "message": "Comunidade Exclusiva — Todos os novos membros recebem 1 mês de Nitro."
            },
            {
                "language": "Russian",
                "code": "RU", 
                "message": "Эксклюзивное Сообщество — Все новые участники получают 1 месяц Nitro."
            },
            {
                "language": "Chinese",
                "code": "ZH",
                "message": "专属社区 — 所有新成员都可获得1个月的Nitro。"
            },
            {
                "language": "Japanese",
                "code": "JP",
                "message": "エクスクルーシブコミュニティ — 新メンバー全員に1ヶ月のNitroをプレゼント。"
            },
            {
                "language": "Korean",
                "code": "KR",
                "message": "독점 커뮤니티 — 모든 신규 회원은 1개월 Nitro를 받습니다."
            },
            {
                "language": "Arabic",
                "code": "AR",
                "message": "مجتمع حصري — جميع الأعضاء الجدد يحصلون على شهر من Nitro."
            },
            {
                "language": "Dutch",
                "code": "NL",
                "message": "Exclusieve Gemeenschap — Alle nieuwe leden krijgen 1 maand Nitro."
            },
            {
                "language": "Swedish",
                "code": "SE",
                "message": "Exklusiv Gemenskap — Alla nya medlemmar får 1 månads Nitro."
            },
            {
                "language": "Norwegian",
                "code": "NO",
                "message": "Eksklusivt Fellesskap — Alle nye medlemmer får 1 måned med Nitro."
            },
            {
                "language": "Turkish",
                "code": "TR",
                "message": "Özel Topluluk — Tüm yeni üyeler 1 ay Nitro alır."
            }
        ]
        
    async def initialize(self):
        """Initialize the Discord client and start description rotation"""
        intents = discord.Intents.default()
        intents.guilds = True
        
        self.client = discord.Client(intents=intents)
        
        @self.client.event
        async def on_ready():
            logger.info(f"✅ Description Rotator connected as {self.client.user}")
            
            # Get the target guild
            guild = self.client.get_guild(self.guild_id)
            if guild:
                logger.info(f"🎯 Managing description for: {guild.name}")
                
                # Start the rotation task
                if not self.description_rotator.is_running():
                    self.description_rotator.start()
                    logger.info("🔄 Description rotation started - changing every 10 minutes")
            else:
                logger.error(f"❌ Could not find guild with ID: {self.guild_id}")
        
        # Connect to Discord
        await self.client.start(self.bot_token)
    
    @tasks.loop(minutes=10)
    async def description_rotator(self):
        """Rotate server description every 10 minutes"""
        try:
            guild = self.client.get_guild(self.guild_id)
            if not guild:
                logger.error(f"Guild {self.guild_id} not found")
                return
            
            # Check if bot has permissions to modify server
            bot_perms = guild.me.guild_permissions
            logger.info(f"🔍 Bot permissions: manage_guild={bot_perms.manage_guild}, administrator={bot_perms.administrator}")
            
            if not bot_perms.manage_guild and not bot_perms.administrator:
                logger.error("❌ Bot lacks 'Manage Server' permission to change description")
                logger.error(f"❌ Current permissions: {bot_perms}")
                return
            
            # Get current translation
            current_translation = self.translated_messages[self.current_language_index]
            
            # Log before attempting update
            logger.info(f"🔄 Attempting to update description to: {current_translation['message']}")
            
            # Update server description with enhanced error handling
            try:
                await guild.edit(description=current_translation["message"])
                logger.info("✅ Description update successful")
                
                # Track description rotation in DataDog
                track_server_rotation(datadog_monitor, "description")
            except discord.Forbidden as e:
                logger.error(f"❌ Forbidden error: {e} - Bot may lack permission despite having manage_guild")
                return
            except discord.HTTPException as e:
                logger.error(f"❌ HTTP error during description update: {e}")
                return
            
            logger.info(f"🌍 Updated server description to {current_translation['language']} ({current_translation['code']})")
            logger.info(f"📝 Description: {current_translation['message'][:100]}...")
            
            # Send lifecycle notification
            await self.send_description_change_notification(guild, current_translation)
            
            # Move to next language
            self.current_language_index = (self.current_language_index + 1) % len(self.translated_messages)
            self.save_state()
            
            # Log next language
            next_translation = self.translated_messages[self.current_language_index]
            logger.info(f"⏳ Next update in 10 minutes - {next_translation['language']} ({next_translation['code']})")
            logger.info(f"🔢 Current index: {self.current_language_index}/{len(self.translated_messages)-1}")
            
        except discord.Forbidden:
            logger.error("❌ Bot lacks permission to edit server description")
        except discord.HTTPException as e:
            logger.error(f"❌ HTTP error updating description: {e}")
        except Exception as e:
            logger.error(f"❌ Error rotating description: {e}")
    
    @description_rotator.before_loop
    async def before_description_rotator(self):
        """Wait until the bot is ready before starting the loop"""
        await self.client.wait_until_ready()
        
        # Load saved state if exists
        try:
            with open('description_state.txt', 'r') as f:
                saved_index = int(f.read().strip())
                if 0 <= saved_index < len(self.translated_messages):
                    self.current_language_index = saved_index
                    logger.info(f"📁 Loaded saved language index: {saved_index}")
        except (FileNotFoundError, ValueError):
            logger.info("📁 No saved state found, starting with English")
            self.current_language_index = 0
        
        # Initial description update with enhanced logging
        try:
            guild = self.client.get_guild(self.guild_id)
            if guild:
                bot_perms = guild.me.guild_permissions
                logger.info(f"🔍 Initial check - manage_guild={bot_perms.manage_guild}, administrator={bot_perms.administrator}")
                
                if bot_perms.manage_guild or bot_perms.administrator:
                    current_translation = self.translated_messages[self.current_language_index]
                    logger.info(f"🔄 Setting initial description to: {current_translation['message']}")
                    await guild.edit(description=current_translation["message"])
                    logger.info(f"🚀 Initial description set to {current_translation['language']}")
                    
                    # Move to next for the first rotation and save state
                    self.current_language_index = (self.current_language_index + 1) % len(self.translated_messages)
                    self.save_state()
                else:
                    logger.error("❌ Bot lacks permission for initial description update")
            else:
                logger.error("❌ Guild not found for initial description update")
        except Exception as e:
            logger.error(f"❌ Error setting initial description: {e}")
            logger.error(f"❌ Exception type: {type(e).__name__}")
    
    def save_state(self):
        """Save current rotation state to file"""
        try:
            with open('description_state.txt', 'w') as f:
                f.write(str(self.current_language_index))
            logger.info(f"💾 Saved state: index {self.current_language_index}")
        except Exception as e:
            logger.error(f"Error saving state: {e}")
    
    async def send_description_change_notification(self, guild, translation_info):
        """Send server description change notification to lifecycle channel"""
        try:
            import psycopg2
            import os
            
            # Get lifecycle channel for this guild
            conn = psycopg2.connect(os.getenv('DATABASE_URL'))
            cur = conn.cursor()
            
            cur.execute("""
                SELECT lifecycle_channel_id 
                FROM guild_config 
                WHERE guild_id = %s AND lifecycle_channel_id IS NOT NULL
            """, (guild.id,))
            
            result = cur.fetchone()
            conn.close()
            
            if not result:
                return
                
            lifecycle_channel_id = result[0]
            channel = guild.get_channel(lifecycle_channel_id)
            
            if not channel:
                return
            
            # Create description change notification embed
            embed = discord.Embed(
                title="🌐 Server Description Rotation",
                description="Server description has been automatically translated",
                color=0x9b59b6,
                timestamp=datetime.now()
            )
            
            embed.add_field(
                name="🗣️ Language Change",
                value=f"**Language:** {translation_info['language']} ({translation_info['code']})\n**Description:** `{translation_info['message']}`",
                inline=False
            )
            
            # Calculate next language
            next_index = (self.current_language_index + 1) % len(self.translated_messages)
            next_translation = self.translated_messages[next_index]
            
            embed.add_field(
                name="🔄 Rotation Details",
                value=f"**Interval:** Every 10 minutes\n**Next Language:** {next_translation['language']} ({next_translation['code']})",
                inline=True
            )
            
            embed.add_field(
                name="🌍 Progress",
                value=f"**Current:** {self.current_language_index + 1}/{len(self.translated_messages)}\n**Languages:** {len(self.translated_messages)} total",
                inline=True
            )
            
            embed.set_footer(text="🌐 Multilingual Server Description System")
            
            await channel.send(embed=embed)
            logger.info(f"Sent description change notification to {guild.name}")
            
        except Exception as e:
            logger.error(f"Error sending description change notification: {e}")
    
    def get_status_report(self) -> Dict:
        """Get current status of description rotation"""
        current_translation = self.translated_messages[self.current_language_index]
        next_translation = self.translated_messages[(self.current_language_index + 1) % len(self.translated_messages)]
        
        return {
            "total_languages": len(self.translated_messages),
            "current_language": current_translation["language"],
            "current_code": current_translation["code"],
            "next_language": next_translation["language"],
            "next_code": next_translation["code"],
            "rotation_interval_seconds": 600,
            "languages_available": [t["language"] for t in self.translated_messages]
        }
    
    def set_language(self, language_code: str):
        """Manually set the current language"""
        for i, translation in enumerate(self.translated_messages):
            if translation["code"].lower() == language_code.lower():
                self.current_language_index = i
                logger.info(f"🔧 Manually set language to {translation['language']}")
                return True
        return False
    
    def add_translation(self, language: str, code: str, message: str):
        """Add a new translation to the rotation"""
        self.translated_messages.append({
            "language": language,
            "code": code,
            "message": message
        })
        logger.info(f"➕ Added {language} translation to rotation")

async def main():
    """Main function to run the Description Rotator"""
    bot_token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    guild_id = 872042429472178208  # Your main CARTEL guild ID
    
    if not bot_token:
        logger.error("❌ No Discord token found")
        return
    
    logger.info("🚀 Starting Server Description Rotator")
    logger.info(f"🎯 Target Guild ID: {guild_id}")
    logger.info(f"🌍 Languages in rotation: 15")
    logger.info(f"⏰ Rotation interval: 10 minutes")
    
    # Create and initialize description rotator
    rotator = ServerDescriptionRotator(bot_token, guild_id)
    
    try:
        await rotator.initialize()
    except KeyboardInterrupt:
        logger.info("🛑 Description Rotator stopped by user")
    except Exception as e:
        logger.error(f"Description Rotator error: {e}")
    finally:
        if rotator.client:
            await rotator.client.close()

if __name__ == "__main__":
    # Run the description rotator
    asyncio.run(main())