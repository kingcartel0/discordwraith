"""
Force start background systems independently from on_ready event
"""
import asyncio
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class BackgroundTaskForcer:
    """Force start background systems"""
    
    def __init__(self, bot, guild_config_db):
        self.bot = bot
        self.guild_config_db = guild_config_db
        self.started = False
        
    async def force_start_all_systems(self):
        """Force start all background systems"""
        if self.started:
            logger.info("Background systems already started")
            return
            
        logger.info("🚀 FORCE STARTING ALL BACKGROUND SYSTEMS...")
        
        # Start server name rotation system
        await self.start_server_name_system()
        
        # Start city monitoring system  
        await self.start_city_monitoring_system()
        
        # Start background image rotation system
        await self.start_background_rotation_system()
        
        self.started = True
        logger.info("✅ ALL BACKGROUND SYSTEMS FORCE STARTED SUCCESSFULLY")
        
    async def start_server_name_system(self):
        """Force start server name rotation and price refresh"""
        try:
            logger.info("📊 Force starting server name rotation system...")
            from utils.server_name_manager import ServerNameManager
            
            server_manager = ServerNameManager(self.bot, guild_config_db=self.guild_config_db)
            await server_manager.start_rotation_system()
            
            logger.info("✅ Server name rotation system force started successfully")
            
            # Verify tasks are running
            if hasattr(server_manager, 'rotation_task') and server_manager.rotation_task:
                logger.info(f"✓ Rotation task active: {server_manager.rotation_task}")
            if hasattr(server_manager, 'price_refresh_task') and server_manager.price_refresh_task:
                logger.info(f"✓ Price refresh task active: {server_manager.price_refresh_task}")
                
        except Exception as e:
            logger.error(f"❌ Error force starting server name system: {e}")
            import traceback
            traceback.print_exc()
            
    async def start_city_monitoring_system(self):
        """Force start city monitoring system"""
        try:
            logger.info("🌍 Force starting city monitoring system...")
            from utils.postgresql_city_monitor import PostgreSQLCityMonitor
            
            # Set the global city_monitor variable for commands to access
            import sys
            bot_module = sys.modules.get('bot')
            if bot_module:
                bot_module.city_monitor = PostgreSQLCityMonitor(self.bot)
                await bot_module.city_monitor.start_monitoring()
            else:
                city_monitor = PostgreSQLCityMonitor(self.bot)
                await city_monitor.start_monitoring()
            
            logger.info("✅ City monitoring system force started successfully")
            
        except Exception as e:
            logger.error(f"❌ Error force starting city monitoring: {e}")
            import traceback
            traceback.print_exc()
            
    async def start_background_rotation_system(self):
        """Force start server background image rotation system"""
        try:
            logger.info("🖼️ Force starting background image rotation system...")
            from utils.server_background_rotator import ServerBackgroundRotator
            
            background_rotator = ServerBackgroundRotator(self.bot, guild_config_db=self.guild_config_db)
            await background_rotator.start_rotation_system()
            
            logger.info("✅ Background image rotation system force started successfully")
            
        except Exception as e:
            logger.error(f"❌ Error force starting background rotation: {e}")
            import traceback
            traceback.print_exc()

async def force_start_background_systems(bot, guild_config_db):
    """Convenience function to force start all systems"""
    forcer = BackgroundTaskForcer(bot, guild_config_db)
    await forcer.force_start_all_systems()