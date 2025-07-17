#!/usr/bin/env python3
"""
Test script to diagnose lootbox opening JSON parsing issues
"""

import os
import sys
import asyncio
import json
from datetime import datetime

# Add project root to path
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
from utils.currency_config import CurrencyConfig

# Mock Discord objects for testing
class MockBot:
    def __init__(self):
        self.user = MockUser()
        self.guilds = []
        
    def get_guild(self, guild_id):
        return MockGuild(guild_id)

class MockGuild:
    def __init__(self, guild_id=872042429472178208):
        self.id = guild_id
        self.name = "Test Guild"
        self.banner = None
        self.icon = None

class MockUser:
    def __init__(self):
        self.id = 1361945247331913850
        self.display_name = "Test User"

async def test_lootbox_opening():
    """Test lootbox opening process to identify JSON parsing issues"""
    print("🧪 Testing Premium Case Lootbox Opening Process")
    print("=" * 60)
    
    # Initialize systems
    bot = MockBot()
    lootbox_system = LootboxSystem(bot)
    currency_config = CurrencyConfig()
    
    # Test parameters
    user_id = 1361945247331913850  # Bot manager ID
    guild_id = 872042429472178208
    lootbox_id = 1  # Premium Case
    
    try:
        print("1. Testing lootbox configuration retrieval...")
        lootbox_config = await lootbox_system.get_lootbox_config_by_id(lootbox_id)
        if lootbox_config:
            print(f"✅ Lootbox config loaded: {lootbox_config['name']}")
            print(f"   Cost: {lootbox_config['cost_amount']} {lootbox_config['cost_currency']}")
            
            # Test JSON serialization of config
            try:
                serialized_config = lootbox_system._make_json_serializable(lootbox_config)
                json_string = json.dumps(serialized_config)
                print(f"✅ Config JSON serialization successful ({len(json_string)} chars)")
            except Exception as e:
                print(f"❌ Config JSON serialization failed: {e}")
                return False
        else:
            print("❌ Lootbox config not found")
            return False
            
        print("\n2. Testing prize selection...")
        selected_prize = await lootbox_system.select_prize(lootbox_id, user_id, guild_id)
        if selected_prize:
            print(f"✅ Prize selected: {selected_prize['name']} ({selected_prize['rarity']})")
            
            # Test JSON serialization of selected prize
            try:
                serialized_prize = lootbox_system._make_json_serializable(selected_prize)
                json_string = json.dumps(serialized_prize)
                print(f"✅ Prize JSON serialization successful ({len(json_string)} chars)")
            except Exception as e:
                print(f"❌ Prize JSON serialization failed: {e}")
                print(f"   Problematic prize data: {selected_prize}")
                return False
        else:
            print("❌ Prize selection failed")
            return False
            
        print("\n3. Testing result data creation...")
        result_data = {
            'prize_name': selected_prize['name'],
            'prize_id': selected_prize['id'],
            'rarity': selected_prize['rarity'],
            'lootbox_name': lootbox_config['name'],
            'animation_style': lootbox_config.get('animation_style', 'spinning'),
            'currency': lootbox_config['cost_currency'],
            'opened_at': datetime.now().isoformat()
        }
        
        try:
            serialized_result = lootbox_system._make_json_serializable(result_data)
            json_string = json.dumps(serialized_result)
            print(f"✅ Result data JSON serialization successful ({len(json_string)} chars)")
            
            # Test deserialization
            parsed_back = json.loads(json_string)
            print(f"✅ Result data JSON deserialization successful")
            
        except Exception as e:
            print(f"❌ Result data JSON serialization failed: {e}")
            print(f"   Problematic result data: {result_data}")
            return False
            
        print("\n4. Testing database record creation...")
        try:
            await lootbox_system.record_opening(
                user_id, guild_id, lootbox_id, 
                selected_prize['id'], lootbox_config['cost_amount'], 
                result_data
            )
            print("✅ Database record creation successful")
            
        except Exception as e:
            print(f"❌ Database record creation failed: {e}")
            return False
            
        print("\n5. Testing history retrieval...")
        try:
            history = await lootbox_system.get_user_history(user_id, guild_id, 1)
            if history:
                print(f"✅ History retrieval successful ({len(history)} entries)")
                latest_entry = history[0]
                print(f"   Latest entry: {latest_entry['prize_name']} ({latest_entry['prize_rarity']})")
            else:
                print("❌ No history entries found")
                
        except Exception as e:
            print(f"❌ History retrieval failed: {e}")
            return False
            
        print("\n🎉 All lootbox opening tests passed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Unexpected error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_lootbox_opening())
    if success:
        print("\n✅ Lootbox system is working correctly!")
    else:
        print("\n❌ Lootbox system has issues that need to be fixed")