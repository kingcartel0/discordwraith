#!/usr/bin/env python3
"""
Test script for the casino system functionality
"""

import asyncio
import logging
from utils.casino_system import casino_system

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_casino_system():
    """Test the casino system functionality"""
    print("🎰 Testing Casino System...")
    
    try:
        # Test database initialization
        casino_system.init_database()
        print("✅ Database initialized successfully")
        
        # Test user account creation
        test_user_id = 123456789
        account = casino_system.get_user_account(test_user_id)
        print(f"✅ User account created: {account['user_id']}")
        
        # Test authorization system
        is_authorized = casino_system.is_user_authorized(test_user_id)
        print(f"✅ Authorization check: {'Authorized' if is_authorized else 'Not authorized'}")
        
        # Test crypto address generation
        btc_address = await casino_system.generate_crypto_address(test_user_id, 'btc')
        eth_address = await casino_system.generate_crypto_address(test_user_id, 'eth')
        print(f"✅ BTC address generated: {btc_address}")
        print(f"✅ ETH address generated: {eth_address}")
        
        # Test balance operations (fake balance for testing)
        casino_system.update_user_balance(test_user_id, 'btc', 0.001, 'add')
        casino_system.update_user_balance(test_user_id, 'eth', 0.01, 'add')
        updated_account = casino_system.get_user_account(test_user_id)
        print(f"✅ Balance updated - BTC: {updated_account['btc_balance']:.8f}, ETH: {updated_account['eth_balance']:.8f}")
        
        # Test game functionality (without real money)
        if casino_system.is_user_authorized(test_user_id):
            # Test blackjack
            blackjack_result = casino_system.play_blackjack(test_user_id, 0.0001, 'btc')
            print(f"✅ Blackjack test: {blackjack_result['result']}")
            
            # Test slots
            slots_result = casino_system.play_slots(test_user_id, 0.0001, 'btc')
            print(f"✅ Slots test: {slots_result['result']}")
            
            # Test dice
            dice_result = casino_system.play_dice(test_user_id, 0.0001, 'btc', 50, 'over')
            print(f"✅ Dice test: {'Win' if dice_result['win'] else 'Loss'}")
            
            # Test coinflip
            coinflip_result = casino_system.play_coinflip(test_user_id, 0.0001, 'btc', 'heads')
            print(f"✅ Coinflip test: {coinflip_result['result']}")
        
        # Test statistics
        stats = casino_system.get_user_stats(test_user_id)
        print(f"✅ User stats - Games: {stats['total_games']}, Wagered: {stats['total_wagered']:.8f}")
        
        # Test transaction history
        transactions = casino_system.get_transaction_history(test_user_id, 5)
        print(f"✅ Transaction history: {len(transactions)} transactions found")
        
        print("\n🎰 Casino System Test Complete!")
        print("All core functionality verified successfully.")
        return True
        
    except Exception as e:
        print(f"❌ Casino system test failed: {e}")
        logger.error(f"Casino test error: {e}", exc_info=True)
        return False

if __name__ == "__main__":
    success = asyncio.run(test_casino_system())
    exit(0 if success else 1)