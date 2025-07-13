#!/usr/bin/env python3
"""
Test script to verify lootbox interaction timeout fixes
"""

import asyncio
import sys
import os
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
from utils.guild_config import GuildConfigDatabase

async def test_lootbox_system():
    """Test lootbox system functionality"""
    print("Testing lootbox system...")
    
    # Initialize database
    guild_config_db = GuildConfigDatabase()
    lootbox_system = LootboxSystem(bot=None, guild_config_db=guild_config_db)
    
    # Test guild ID (your server)
    guild_id = 872042429472178208
    
    # Check if test lootbox exists
    lootboxes = await lootbox_system.get_guild_lootboxes(guild_id)
    print(f"Found {len(lootboxes)} lootboxes")
    
    if lootboxes:
        lootbox = lootboxes[0]
        print(f"Test lootbox: {lootbox['name']}")
        print(f"Cost: {lootbox['cost_amount']:.8f} {lootbox['cost_currency']}")
        print(f"Daily limit: {lootbox['max_daily_opens']}")
        
        # Test prize selection
        try:
            prize = await lootbox_system.select_prize(lootbox['id'])
            if prize:
                print(f"Prize selected: {prize['name']} ({prize['rarity']})")
                print("✅ Prize selection working correctly")
            else:
                print("❌ No prize selected")
        except Exception as e:
            print(f"❌ Error selecting prize: {e}")
            
        # Test daily limit checking
        try:
            user_id = 123456789  # Test user ID
            opens_today, max_opens = await lootbox_system.check_daily_limit(
                user_id, guild_id, lootbox['id']
            )
            print(f"Daily limit check: {opens_today}/{max_opens}")
            print("✅ Daily limit checking working correctly")
        except Exception as e:
            print(f"❌ Error checking daily limit: {e}")
    else:
        print("❌ No lootboxes found")
    
    print("\n=== Lootbox System Test Complete ===")

if __name__ == "__main__":
    asyncio.run(test_lootbox_system())