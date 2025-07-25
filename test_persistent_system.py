#!/usr/bin/env python3
"""
Test script for persistent views system
"""

import asyncio
import logging
import os

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_persistent_views():
    """Test the persistent views system"""
    
    logger.info("🧪 Testing persistent views system...")
    
    try:
        # Test database initialization
        from utils.persistent_views import PersistentViewManager
        
        class MockBot:
            def get_channel(self, channel_id):
                return None
            
            def add_view(self, view, message_id=None):
                pass
        
        bot = MockBot()
        manager = PersistentViewManager(bot)
        
        # Test database creation
        logger.info("Testing database initialization...")
        await manager.initialize_database()
        
        # Test storing a view
        logger.info("Testing view storage...")
        await manager.store_persistent_view(
            message_id=123456789,
            channel_id=987654321,
            guild_id=111222333,
            view_type="test_view",
            view_data={"test": "data", "persistent": True}
        )
        
        # Test view creation
        logger.info("Testing view creation...")
        from utils.persistent_views import (
            TicketPanelView, VerificationPanelView, 
            UpdateNotificationView, LootboxOpeningView
        )
        
        # Test ticket panel view
        ticket_view = TicketPanelView({"test": True})
        logger.info(f"✅ Ticket panel view created: {ticket_view.__class__.__name__}")
        
        # Test verification panel view
        verification_view = VerificationPanelView({"test": True})
        logger.info(f"✅ Verification panel view created: {verification_view.__class__.__name__}")
        
        # Test update notification view
        update_view = UpdateNotificationView({"update_type": "star_citizen", "test": True})
        logger.info(f"✅ Update notification view created: {update_view.__class__.__name__}")
        
        # Test lootbox opening view
        lootbox_view = LootboxOpeningView({"test": True})
        logger.info(f"✅ Lootbox opening view created: {lootbox_view.__class__.__name__}")
        
        logger.info("✅ Persistent views system test completed successfully!")
        
        # Test the persistent systems
        logger.info("Testing persistent system integrations...")
        
        from utils.persistent_ticket_system import PersistentTicketPanel
        from utils.persistent_lootbox_system import PersistentLootboxSystem
        from utils.enhanced_update_sender_persistent import PersistentEnhancedUpdateSender
        
        ticket_system = PersistentTicketPanel(bot)
        lootbox_system = PersistentLootboxSystem(bot)
        update_sender = PersistentEnhancedUpdateSender(bot)
        
        logger.info("✅ All persistent system classes imported successfully!")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_persistent_views())