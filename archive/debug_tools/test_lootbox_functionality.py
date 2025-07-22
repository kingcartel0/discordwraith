#!/usr/bin/env python3
"""
Test script to verify lootbox functionality works correctly
"""
import asyncio
import sys
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
from utils.fake_currency_system import FakeCurrencySystem
import sqlite3

async def test_lootbox_system():
    """Test basic lootbox functionality"""
    print("Testing lootbox system...")
    
    # Create a mock bot object
    class MockBot:
        def __init__(self):
            self.fake_currency_system = FakeCurrencySystem()
    
    bot = MockBot()
    lootbox_system = LootboxSystem(bot)
    
    # Test guild and user IDs
    guild_id = 872042429472178208
    user_id = 1361945247331913850
    
    # Add some fake balance
    bot.fake_currency_system.add_balance(user_id, guild_id, 0.1, 0.1)
    print(f"Added 0.1 fake_btc and 0.1 fake_eth to user {user_id}")
    
    # Check balance
    balance = bot.fake_currency_system.get_balance(user_id, guild_id)
    print(f"User balance: {balance.get('btc', 0):.8f} fake_btc, {balance.get('eth', 0):.8f} fake_eth")
    
    # Get lootbox config
    lootbox_config = await lootbox_system.get_lootbox_config(guild_id, "Test Lootbox")
    if lootbox_config:
        print(f"Found lootbox: {lootbox_config['name']}")
        print(f"Cost: {lootbox_config['cost_amount']:.8f} {lootbox_config['cost_currency']}")
        
        # Check daily limit
        opens_today, max_opens = await lootbox_system.check_daily_limit(user_id, guild_id, lootbox_config['id'])
        print(f"Daily limit: {opens_today}/{max_opens}")
        
        # Get prizes
        prizes = await lootbox_system.get_lootbox_prizes(lootbox_config['id'])
        print(f"Prizes available: {len(prizes)}")
        
        # Test prize selection
        selected_prize = await lootbox_system.select_prize(lootbox_config['id'])
        if selected_prize:
            print(f"Selected prize: {selected_prize['name']} ({selected_prize['rarity']})")
            print("✅ Lootbox system working correctly!")
        else:
            print("❌ No prize selected")
    else:
        print("❌ Test lootbox not found")

if __name__ == "__main__":
    asyncio.run(test_lootbox_system())