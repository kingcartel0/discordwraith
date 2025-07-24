#!/usr/bin/env python3
"""
Test reliability systems to ensure everything is working
"""
import asyncio
import logging
import sys
import os

# Add current directory to path
sys.path.append('.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_reliability_systems():
    """Test all reliability systems"""
    
    logger.info("🔍 TESTING RELIABILITY SYSTEMS...")
    
    try:
        # Test system health monitor
        logger.info("Testing SystemHealthMonitor...")
        from utils.system_health_monitor import SystemHealthMonitor
        
        # Mock bot for testing
        class MockBot:
            def __init__(self):
                self.guilds = []
                self.latency = 0.05
                
        class MockGuildConfig:
            pass
            
        bot = MockBot()
        guild_config = MockGuildConfig()
        
        health_monitor = SystemHealthMonitor(bot, guild_config)
        logger.info("✅ SystemHealthMonitor initializes successfully")
        
        # Test emergency commands
        logger.info("Testing EmergencyCommands...")
        from utils.emergency_commands import EmergencyCommands
        
        emergency_commands = EmergencyCommands(bot)
        logger.info("✅ EmergencyCommands initializes successfully")
        
        # Test server name manager
        logger.info("Testing ServerNameManager...")
        from utils.server_name_manager import ServerNameManager
        
        server_manager = ServerNameManager(bot)
        logger.info("✅ ServerNameManager initializes successfully")
        
        # Test city monitor
        logger.info("Testing PostgreSQLCityMonitor...")
        from utils.postgresql_city_monitor import PostgreSQLCityMonitor
        
        city_monitor = PostgreSQLCityMonitor(bot)
        logger.info("✅ PostgreSQLCityMonitor initializes successfully")
        
        logger.info("🎯 ALL RELIABILITY SYSTEMS TESTED SUCCESSFULLY")
        
    except Exception as e:
        logger.error(f"❌ Reliability test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_reliability_systems())