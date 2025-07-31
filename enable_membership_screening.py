#!/usr/bin/env python3
"""
Enable membership screening for the specific guild
"""

import asyncio
import logging
from utils.membership_screening import get_membership_screening
from utils.database_connection import db_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def enable_screening_for_guild():
    """Enable membership screening for guild 872042429472178208"""
    try:
        # Mock bot object for initialization
        class MockBot:
            def __init__(self):
                self.guilds = []
        
        mock_bot = MockBot()
        screening_system = get_membership_screening(mock_bot)
        
        guild_id = 872042429472178208
        log_channel_id = 1373451738379583529  # The verification channel
        
        config = {
            'enabled': True,
            'require_mutual_servers': True,
            'require_mutual_friends': False,
            'minimum_mutual_servers': 1,
            'minimum_mutual_friends': 1,
            'whitelist_user_ids': [],
            'blacklist_user_ids': [],
            'log_channel_id': log_channel_id
        }
        
        success = await screening_system.enable_screening(guild_id, config)
        
        if success:
            logger.info(f"✅ Membership screening enabled for guild {guild_id}")
            logger.info(f"📋 Configuration: {config}")
            
            # Verify the configuration was saved
            saved_config = await screening_system.get_screening_config(guild_id)
            if saved_config:
                logger.info(f"✅ Configuration verified in database")
                logger.info(f"🛡️ Screening will auto-deny users without mutual servers")
                logger.info(f"📝 Logs will be sent to channel {log_channel_id}")
            else:
                logger.error("❌ Configuration not found in database after save")
        else:
            logger.error("❌ Failed to enable membership screening")
            
    except Exception as e:
        logger.error(f"❌ Error enabling membership screening: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(enable_screening_for_guild())