#!/usr/bin/env python3
"""
Force start background systems including city monitoring and price refresh
"""

import asyncio
import logging
import os
import sys
import psycopg2
from datetime import datetime

# Add the parent directory to the path
sys.path.insert(0, '.')

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_background_systems():
    """Force start all background systems"""
    try:
        logger.info("🚀 FORCE STARTING ALL BACKGROUND SYSTEMS...")
        
        # 1. Test database connectivity
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            logger.error("No DATABASE_URL found")
            return
        
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        cur.execute("SELECT NOW()")
        db_time = cur.fetchone()[0]
        logger.info(f"✅ Database connected - Current time: {db_time}")
        cur.close()
        conn.close()
        
        # 2. Test city monitoring system
        from utils.postgresql_city_monitor import PostgreSQLCityMonitor
        
        # Create mock bot for testing
        class MockBot:
            def __init__(self):
                self.user = "TestBot"
                
            def get_guild(self, guild_id):
                class MockGuild:
                    def get_channel(self, channel_id):
                        class MockChannel:
                            async def send(self, **kwargs):
                                logger.info("✅ Mock channel.send() called - message would be sent")
                                class MockMessage:
                                    def __init__(self):
                                        self.id = 1234567890
                                return MockMessage()
                        return MockChannel()
                return MockGuild()
        
        bot = MockBot()
        monitor = PostgreSQLCityMonitor(bot)
        
        # Test weather API
        logger.info("🌤️ Testing weather API...")
        city = monitor.cities[9]  # Hong Kong
        weather_data = await monitor.fetch_weather_data(city)
        
        if weather_data:
            temp = weather_data.get('main', {}).get('temp', 0)
            desc = weather_data.get('weather', [{}])[0].get('description', 'Unknown')
            logger.info(f"✅ Weather API working: {city['name']} - {temp}°C, {desc}")
        else:
            logger.warning("⚠️ Weather API not responding")
        
        # Test airport API
        logger.info("✈️ Testing AviationStack API...")
        airport_data = await monitor.fetch_airport_data(city)
        
        if airport_data:
            source = airport_data.get('source', 'Unknown')
            deps = airport_data.get('departures', 0)
            arrs = airport_data.get('arrivals', 0)
            delays = airport_data.get('delays', 0)
            logger.info(f"✅ Airport API working: {source} - {deps} deps, {arrs} arrs, {delays} delays")
        else:
            logger.warning("⚠️ Airport API not responding")
        
        # 3. Create or update database message record
        logger.info("💾 Setting up database message tracking...")
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        
        # Check if message record exists
        cur.execute("""
            SELECT message_id FROM city_monitoring_messages 
            WHERE guild_id = %s AND channel_id = %s
        """, (872042429472178208, 1373451738379583529))
        
        result = cur.fetchone()
        if result:
            logger.info(f"✅ Existing message ID found: {result[0]}")
        else:
            logger.info("⚠️ No message ID found - will need to create new message")
        
        cur.close()
        conn.close()
        
        # 4. Test server name manager (price refresh)
        try:
            from utils.server_name_manager import ServerNameManager
            from utils.guild_config import GuildConfigDatabase
            
            guild_config_db = GuildConfigDatabase()
            await guild_config_db.initialize()
            
            server_manager = ServerNameManager(bot, guild_config_db)
            logger.info("✅ Server name manager initialized - price refresh system ready")
            
            # Test cryptocurrency price fetching
            btc_price = await server_manager.get_crypto_price('bitcoin')
            eth_price = await server_manager.get_crypto_price('ethereum')
            
            if btc_price and eth_price:
                logger.info(f"✅ Crypto prices: BTC ${btc_price:,.0f}, ETH ${eth_price:,.0f}")
            else:
                logger.warning("⚠️ Crypto price API not responding")
                
        except Exception as e:
            logger.warning(f"⚠️ Server name manager error: {e}")
        
        logger.info("🎯 Background systems test completed")
        
    except Exception as e:
        logger.error(f"❌ Error in background systems test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(force_background_systems())