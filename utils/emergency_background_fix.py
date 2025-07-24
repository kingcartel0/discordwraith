#!/usr/bin/env python3
"""
Emergency Background System Fix
Ensures all background systems start properly
"""

import asyncio
import logging

logger = logging.getLogger(__name__)

async def emergency_start_all_systems(bot):
    """Emergency function to force start all background systems"""
    
    logger.info("🚨 EMERGENCY BACKGROUND SYSTEM STARTUP...")
    
    try:
        # Import all required systems
        from utils.postgresql_city_monitor import PostgreSQLCityMonitor
        from utils.server_name_manager import ServerNameManager
        
        # Get guild config database
        guild_config_db = getattr(bot, 'guild_config_db', None)
        if not guild_config_db:
            # Try to get from globals
            import sys
            guild_config_db = getattr(sys.modules['__main__'], 'guild_config_db', None)
        
        # Force start server name manager
        logger.info("🔄 Emergency starting server name manager...")
        try:
            server_name_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
            await server_name_manager.start_rotation_system()
            logger.info("✅ Server name rotation system emergency started")
        except Exception as e:
            logger.error(f"❌ Server name manager emergency start failed: {e}")
        
        # Force start city monitoring
        logger.info("🔄 Emergency starting city monitoring...")
        try:
            city_monitor = PostgreSQLCityMonitor(bot)
            await city_monitor.start_monitoring()
            logger.info("✅ City monitoring system emergency started")
        except Exception as e:
            logger.error(f"❌ City monitoring emergency start failed: {e}")
            
        # Force start enhanced lunar tracker
        logger.info("🔄 Emergency starting Enhanced Lunar Client Tracker...")
        try:
            from utils.enhanced_lunar_tracker import EnhancedLunarTracker
            lunar_tracker = EnhancedLunarTracker(bot)
            await lunar_tracker.initialize()
            asyncio.create_task(lunar_tracker.start_monitoring())
            logger.info("✅ Enhanced Lunar Client Tracker emergency started")
        except Exception as e:
            logger.error(f"❌ Enhanced Lunar Client Tracker emergency start failed: {e}")
            
        # Force start Star Citizen update tracker
        logger.info("🔄 Emergency starting Star Citizen Update Tracker...")
        try:
            from utils.sc_update_tracker import SCUpdateTracker
            sc_tracker = SCUpdateTracker(bot)
            await sc_tracker.initialize()
            asyncio.create_task(sc_tracker.start_monitoring())
            logger.info("✅ Star Citizen Update Tracker emergency started")
        except Exception as e:
            logger.error(f"❌ Star Citizen Update Tracker emergency start failed: {e}")
            
        logger.info("🚨 EMERGENCY STARTUP COMPLETE - All systems should now be running")
        
    except Exception as e:
        logger.error(f"❌ Emergency startup failed: {e}")
        import traceback
        traceback.print_exc()

async def test_background_systems(bot):
    """Test if background systems are actually running"""
    
    logger.info("🔍 TESTING BACKGROUND SYSTEMS...")
    
    try:
        # Test server name rotation
        from utils.server_name_manager import ServerNameManager
        guild_config_db = getattr(bot, 'guild_config_db', None)
        
        if guild_config_db:
            server_manager = ServerNameManager(bot, guild_config_db=guild_config_db)
            
            # Try to force a price refresh test
            try:
                await server_manager.test_price_refresh()
                logger.info("✅ Server name manager responding to test")
            except Exception as e:
                logger.error(f"❌ Server name manager test failed: {e}")
        
        # Test city monitoring
        try:
            from utils.postgresql_city_monitor import PostgreSQLCityMonitor
            city_monitor = PostgreSQLCityMonitor(bot)
            
            # Force a rotation test
            success = await city_monitor.rotate_to_next_city()
            if success:
                logger.info("✅ City monitoring responding to rotation test")
            else:
                logger.error("❌ City monitoring rotation test failed")
                
        except Exception as e:
            logger.error(f"❌ City monitoring test failed: {e}")
            
        logger.info("🔍 BACKGROUND SYSTEM TESTING COMPLETE")
        
    except Exception as e:
        logger.error(f"❌ Background system testing failed: {e}")