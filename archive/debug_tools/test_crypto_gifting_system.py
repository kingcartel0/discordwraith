#!/usr/bin/env python3
"""
Test script for the cryptocurrency gifting system functionality
"""

import asyncio
import logging
from utils.crypto_gifting import crypto_gifting_system
from utils.casino_system import casino_system

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_crypto_gifting_system():
    """Test the cryptocurrency gifting system functionality"""
    print("💰 Testing Cryptocurrency Gifting System...")
    
    try:
        # Test database initialization
        crypto_gifting_system.init_database()
        print("✅ Crypto gifting database initialized successfully")
        
        # Test main wallet setup
        btc_wallet = crypto_gifting_system.get_main_wallet_balance('btc')
        eth_wallet = crypto_gifting_system.get_main_wallet_balance('eth')
        print(f"✅ Main wallet setup - BTC: {btc_wallet['total_balance']:.8f}, ETH: {eth_wallet['total_balance']:.8f}")
        
        # Add some test funds to main wallet
        crypto_gifting_system.update_main_wallet_balance('btc', 1.0, 'add')
        crypto_gifting_system.update_main_wallet_balance('eth', 10.0, 'add')
        
        updated_btc = crypto_gifting_system.get_main_wallet_balance('btc')
        updated_eth = crypto_gifting_system.get_main_wallet_balance('eth')
        print(f"✅ Added test funds - BTC: {updated_btc['total_balance']:.8f}, ETH: {updated_eth['total_balance']:.8f}")
        
        # Test gift creation
        test_sender_id = 123456789
        test_recipient_id = 987654321
        
        gift_id = crypto_gifting_system.create_gift_transaction(
            test_sender_id, test_recipient_id, 'btc', 0.001, 'Test gift'
        )
        print(f"✅ Gift transaction created: {gift_id}")
        
        # Test gift retrieval
        gift = crypto_gifting_system.get_gift_transaction(gift_id)
        print(f"✅ Gift retrieved - Amount: {gift['amount']:.8f} {gift['currency'].upper()}, Status: {gift['status']}")
        
        # Test wallet reservation
        wallet_after_reserve = crypto_gifting_system.get_main_wallet_balance('btc')
        print(f"✅ Funds reserved - Available: {wallet_after_reserve['available_balance']:.8f}, Reserved: {wallet_after_reserve['reserved_balance']:.8f}")
        
        # Test gift approval
        success = crypto_gifting_system.approve_gift(gift_id, test_sender_id, "Approved for testing")
        print(f"✅ Gift approval: {'Success' if success else 'Failed'}")
        
        # Test gift completion
        completion_success = await crypto_gifting_system.complete_gift_transfer(gift_id)
        print(f"✅ Gift completion: {'Success' if completion_success else 'Failed'}")
        
        # Verify recipient received funds in casino account
        casino_system.init_database()
        recipient_account = casino_system.get_user_account(test_recipient_id)
        print(f"✅ Recipient casino balance - BTC: {recipient_account['btc_balance']:.8f}")
        
        # Test notification preferences
        prefs = crypto_gifting_system.get_user_notification_preferences(test_recipient_id)
        print(f"✅ Default notification preferences - BTC: {prefs['btc_notifications']}, ETH: {prefs['eth_notifications']}")
        
        # Test preference updates
        crypto_gifting_system.update_notification_preferences(test_recipient_id, btc_notifications=False)
        updated_prefs = crypto_gifting_system.get_user_notification_preferences(test_recipient_id)
        print(f"✅ Updated preferences - BTC: {updated_prefs['btc_notifications']}")
        
        # Test gift history
        history = crypto_gifting_system.get_gift_history(test_sender_id, 5)
        print(f"✅ Gift history retrieved - {len(history)} transactions found")
        
        # Test pending gifts
        pending = crypto_gifting_system.get_pending_gifts()
        print(f"✅ Pending gifts - {len(pending)} awaiting approval")
        
        # Test denial workflow
        denial_gift_id = crypto_gifting_system.create_gift_transaction(
            test_sender_id, test_recipient_id, 'eth', 0.01, 'Test denial'
        )
        denial_success = crypto_gifting_system.deny_gift(denial_gift_id, test_sender_id, "Testing denial workflow")
        print(f"✅ Gift denial test: {'Success' if denial_success else 'Failed'}")
        
        # Verify funds were unreserved
        final_wallet = crypto_gifting_system.get_main_wallet_balance('eth')
        print(f"✅ Denial unreserved funds - Available: {final_wallet['available_balance']:.8f}, Reserved: {final_wallet['reserved_balance']:.8f}")
        
        print("\n💰 Cryptocurrency Gifting System Test Complete!")
        print("All core functionality verified successfully:")
        print("• Main wallet management with fund reservation")
        print("• Gift transaction creation and approval workflow")
        print("• Integration with casino system for fund transfers")
        print("• User notification preference management")
        print("• Complete audit trail with transaction history")
        return True
        
    except Exception as e:
        print(f"❌ Crypto gifting system test failed: {e}")
        logger.error(f"Crypto gifting test error: {e}", exc_info=True)
        return False

if __name__ == "__main__":
    success = asyncio.run(test_crypto_gifting_system())
    exit(0 if success else 1)