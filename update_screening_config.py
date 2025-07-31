#!/usr/bin/env python3
"""
Update membership screening configuration to include mutual friends checking
"""

import asyncio
import logging
from utils.membership_screening import get_membership_screening
from utils.database_connection import db_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def update_screening_config():
    """Update screening configuration to include mutual friends checking"""
    try:
        # Mock bot object for initialization
        class MockBot:
            def __init__(self):
                self.guilds = []
        
        mock_bot = MockBot()
        screening_system = get_membership_screening(mock_bot)
        
        guild_id = 872042429472178208
        log_channel_id = 1373451738379583529  # The verification channel
        
        # Enhanced configuration with mutual friends checking
        config = {
            'enabled': True,
            'require_mutual_servers': True,
            'require_mutual_friends': True,  # Enable mutual friends checking
            'minimum_mutual_servers': 1,
            'minimum_mutual_friends': 1,
            'minimum_member_connections': 1,  # Minimum total connections (servers + friends)
            'minimum_connected_members': 1,   # Minimum unique members to be connected with
            'minimum_friend_connections': 0,  # Minimum friend connections specifically
            'whitelist_user_ids': [],
            'blacklist_user_ids': [],
            'log_channel_id': log_channel_id
        }
        
        success = await screening_system.enable_screening(guild_id, config)
        
        if success:
            logger.info(f"✅ Enhanced membership screening updated for guild {guild_id}")
            logger.info(f"📋 New configuration: {config}")
            
            # Verify the configuration was saved
            saved_config = await screening_system.get_screening_config(guild_id)
            if saved_config:
                logger.info(f"✅ Enhanced configuration verified in database")
                logger.info(f"🛡️ Screening now checks both mutual servers AND mutual friends with guild members")
                logger.info(f"🔍 Applicants need connections with existing guild members to be approved")
                logger.info(f"📝 All decisions logged to channel {log_channel_id}")
            else:
                logger.error("❌ Configuration not found in database after update")
        else:
            logger.error("❌ Failed to update membership screening configuration")
            
    except Exception as e:
        logger.error(f"❌ Error updating membership screening configuration: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(update_screening_config())