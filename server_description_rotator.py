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
        self.base_message = "Elite global intelligence network for advanced military aircraft tracking and geospatial analysis. Real-time transponder monitoring across all airspace regions."
        
        # Translated messages in different languages
        self.translated_messages = [
            {
                "language": "English",
                "code": "EN",
                "message": "Elite global intelligence network for advanced military aircraft tracking and geospatial analysis. Real-time transponder monitoring across all airspace regions."
            },
            {
                "language": "Spanish",
                "code": "ES", 
                "message": "Red de inteligencia global élite para seguimiento avanzado de aeronaves militares y análisis geoespacial. Monitoreo de transpondedores en tiempo real en todas las regiones del espacio aéreo."
            },
            {
                "language": "French",
                "code": "FR",
                "message": "Réseau de renseignement mondial d'élite pour le suivi avancé d'aéronefs militaires et l'analyse géospatiale. Surveillance en temps réel des transpondeurs dans toutes les régions de l'espace aérien."
            },
            {
                "language": "German", 
                "code": "DE",
                "message": "Elite globales Geheimdienstnetzwerk für fortgeschrittene Militärluftfahrzeugverfolgung und Geodatenanalyse. Echtzeit-Transponder-Überwachung in allen Luftraumregionen."
            },
            {
                "language": "Italian",
                "code": "IT",
                "message": "Rete di intelligence globale d'élite per il tracciamento avanzato di aeromobili militari e analisi geospaziale. Monitoraggio transponder in tempo reale in tutte le regioni dello spazio aereo."
            },
            {
                "language": "Portuguese",
                "code": "PT",
                "message": "Rede de inteligência global de elite para rastreamento avançado de aeronaves militares e análise geoespacial. Monitoramento de transponder em tempo real em todas as regiões do espaço aéreo."
            },
            {
                "language": "Russian",
                "code": "RU", 
                "message": "Элитная глобальная разведывательная сеть для продвинутого отслеживания военных самолетов и геопространственного анализа. Мониторинг транспондеров в реальном времени во всех регионах воздушного пространства."
            },
            {
                "language": "Chinese",
                "code": "ZH",
                "message": "精英全球情报网络，用于先进军用飞机跟踪和地理空间分析。实时转发器监控覆盖所有空域区域。"
            },
            {
                "language": "Japanese",
                "code": "JP",
                "message": "高度な軍用航空機追跡と地理空間分析のためのエリートグローバルインテリジェンスネットワーク。すべての空域地域でのリアルタイムトランスポンダー監視。"
            },
            {
                "language": "Korean",
                "code": "KR",
                "message": "고급 군용 항공기 추적 및 지리공간 분석을 위한 엘리트 글로벌 인텔리전스 네트워크. 모든 공역 지역에서 실시간 트랜스폰더 모니터링."
            },
            {
                "language": "Arabic",
                "code": "AR",
                "message": "شبكة استخبارات عالمية نخبوية لتتبع الطائرات العسكرية المتقدم والتحليل الجغرافي المكاني. مراقبة أجهزة الإرسال والاستقبال في الوقت الفعلي عبر جميع مناطق المجال الجوي."
            },
            {
                "language": "Dutch",
                "code": "NL",
                "message": "Elite wereldwijd inlichtingennetwerk voor geavanceerde militaire luchtvaartuigvolging en geospatiale analyse. Real-time transpondermonitoring in alle luchtruimgebieden."
            },
            {
                "language": "Swedish",
                "code": "SE",
                "message": "Elit globalt underrättelsenätverk för avancerad militär flygplansspårning och geospatial analys. Realtidstransponderövervakning över alla luftrumsregioner."
            },
            {
                "language": "Norwegian",
                "code": "NO",
                "message": "Elite globalt etterretningsnettverk for avansert militær flysporing og geospatial analyse. Sanntids transponderovervåking på tvers av alle luftromsregioner."
            },
            {
                "language": "Turkish",
                "code": "TR",
                "message": "Gelişmiş askeri uçak takibi ve coğrafi mekansal analiz için elit küresel istihbarat ağı. Tüm hava sahası bölgelerinde gerçek zamanlı transponder izleme."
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
            if not guild.me.guild_permissions.manage_guild:
                logger.error("❌ Bot lacks 'Manage Server' permission to change description")
                return
            
            # Get current translation
            current_translation = self.translated_messages[self.current_language_index]
            
            # Update server description
            await guild.edit(description=current_translation["message"])
            
            logger.info(f"🌍 Updated server description to {current_translation['language']} ({current_translation['code']})")
            logger.info(f"📝 Description: {current_translation['message'][:100]}...")
            
            # Move to next language
            self.current_language_index = (self.current_language_index + 1) % len(self.translated_messages)
            
            # Log next language
            next_translation = self.translated_messages[self.current_language_index]
            logger.info(f"⏳ Next update in 10 minutes - {next_translation['language']} ({next_translation['code']})")
            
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
        
        # Initial description update
        try:
            guild = self.client.get_guild(self.guild_id)
            if guild and guild.me.guild_permissions.manage_guild:
                current_translation = self.translated_messages[self.current_language_index]
                await guild.edit(description=current_translation["message"])
                logger.info(f"🚀 Initial description set to {current_translation['language']}")
                
                # Move to next for the first rotation
                self.current_language_index = (self.current_language_index + 1) % len(self.translated_messages)
        except Exception as e:
            logger.error(f"Error setting initial description: {e}")
    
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
            "rotation_interval_minutes": 10,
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
    bot_token = os.getenv('DISCORD_BOT_TOKEN')
    guild_id = 872042429472178208  # Your main CARTEL guild ID
    
    if not bot_token:
        logger.error("❌ DISCORD_BOT_TOKEN environment variable not set")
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