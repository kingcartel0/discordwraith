
#!/usr/bin/env python3
"""
Star Citizen Monitor Status Checker
Verifies all monitoring components are working correctly
"""

import asyncio
import logging
import os
import sys
from datetime import datetime, timezone

# Add utils to path
sys.path.append('utils')

from comprehensive_sc_monitor import ComprehensiveSCMonitor

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MockBot:
    """Mock bot for testing"""
    def get_channel(self, channel_id):
        logger.info(f"Mock: Getting channel {channel_id}")
        return None

async def test_monitor():
    """Test the comprehensive SC monitor"""
    logger.info("🚀 Testing Comprehensive Star Citizen Monitor")
    
    # Create mock bot
    mock_bot = MockBot()
    
    # Initialize monitor
    monitor = ComprehensiveSCMonitor(mock_bot)
    
    try:
        # Test database connection
        logger.info("📊 Testing database connection...")
        db_conn = monitor.get_db_connection()
        if db_conn:
            logger.info("✅ Database connection successful")
        else:
            logger.error("❌ Database connection failed")
        
        # Test API endpoints
        logger.info("🔗 Testing API endpoints...")
        await monitor.create_session()
        
        # Test a few key endpoints
        test_endpoints = [
            'https://api.github.com/repos/ShinyHobo/shinyhobo.github.io/releases',
            'https://status.robertsspaceindustries.com/api/v2/status.json'
        ]
        
        for endpoint in test_endpoints:
            data = await monitor.fetch_data(endpoint)
            if data:
                logger.info(f"✅ {endpoint} - OK")
            else:
                logger.warning(f"⚠️ {endpoint} - Failed")
        
        # Test monitoring cycle (without sending notifications)
        logger.info("🔄 Testing monitoring cycle...")
        monitor.updates_channel_id = None  # Disable notifications for test
        
        # Test GitHub monitoring
        for repo_key, repo_info in monitor.github_repos.items():
            updates = await monitor.monitor_github_repository(repo_key, repo_info)
            logger.info(f"📊 {repo_info['name']}: {len(updates)} updates found")
        
        # Test API monitoring
        api_updates = await monitor.monitor_api_endpoints()
        logger.info(f"📊 API endpoints: {len(api_updates)} updates found")
        
        await monitor.close_session()
        
        logger.info("✅ Monitor test completed successfully")
        
    except Exception as e:
        logger.error(f"❌ Monitor test failed: {e}")
        await monitor.close_session()

if __name__ == "__main__":
    asyncio.run(test_monitor())
