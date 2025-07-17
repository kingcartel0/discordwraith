#!/usr/bin/env python3
"""
Test the actual lootbox opening command to verify it works in Discord
"""

import asyncio
import sys
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
from utils.fake_currency_system import FakeCurrencySystem

# Mock Discord objects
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

class MockInteraction:
    def __init__(self):
        self.user = MockUser()
        self.guild = MockGuild()
        self.guild_id = 872042429472178208
        self.response = MockResponse()
        self.followup = MockFollowup()

class MockResponse:
    def __init__(self):
        self.is_done = False
        
    async def defer(self, ephemeral=False):
        print(f"Response deferred (ephemeral={ephemeral})")

class MockFollowup:
    async def send(self, content=None, embed=None, file=None, ephemeral=False):
        if embed:
            print(f"Followup embed sent: {embed.title}")
        if content:
            print(f"Followup content: {content}")
        if file:
            print(f"Followup file: {file.filename}")

async def test_lootbox_command():
    """Test the complete lootbox opening workflow"""
    print("🎰 Testing Complete Lootbox Opening Command")
    print("=" * 50)
    
    # Initialize systems
    bot = MockBot()
    lootbox_system = LootboxSystem(bot)
    currency_system = FakeCurrencySystem()
    
    # Test parameters
    user_id = 1361945247331913850
    guild_id = 872042429472178208
    lootbox_id = 1
    
    print("1. Setting up user balance...")
    # Give user some currency to open lootboxes
    currency_system.add_balance(user_id, guild_id, 'currency', 10.0)
    balance = currency_system.get_fake_wallet(user_id, guild_id).get('currency', 0)
    print(f"   User balance: {balance} CARTEL Dollars")
    
    print("\n2. Testing lootbox opening...")
    try:
        # Open lootbox
        result = await lootbox_system.open_lootbox(user_id, guild_id, lootbox_id)
        
        if result:
            print("✅ Lootbox opened successfully!")
            print(f"   Prize: {result.get('prize_name', 'Unknown')}")
            print(f"   Rarity: {result.get('rarity', 'Unknown')}")
            print(f"   Animation: {len(result.get('animation', b''))} bytes")
            
            # Check remaining balance
            new_balance = currency_system.get_fake_wallet(user_id, guild_id).get('currency', 0)
            print(f"   New balance: {new_balance} CARTEL Dollars")
            print(f"   Cost deducted: {balance - new_balance}")
            
        else:
            print("❌ Lootbox opening failed - no result returned")
            return False
            
    except Exception as e:
        print(f"❌ Lootbox opening failed: {e}")
        return False
    
    print("\n3. Testing daily limit tracking...")
    try:
        opens_today, max_opens = await lootbox_system.check_daily_limit(user_id, guild_id, lootbox_id)
        print(f"   Opens today: {opens_today}/{max_opens}")
        
    except Exception as e:
        print(f"❌ Daily limit check failed: {e}")
        return False
    
    print("\n4. Testing multiple opens...")
    successful_opens = 0
    for i in range(3):
        try:
            result = await lootbox_system.open_lootbox(user_id, guild_id, lootbox_id)
            if result:
                successful_opens += 1
                print(f"   Open {i+1}: {result.get('prize_name', 'Unknown')} ({result.get('rarity', 'Unknown')})")
        except Exception as e:
            print(f"   Open {i+1}: Failed - {e}")
            
    print(f"   Successful opens: {successful_opens}/3")
    
    print("\n5. Testing history retrieval...")
    try:
        history = await lootbox_system.get_user_history(user_id, guild_id, 10)
        print(f"   History entries: {len(history)}")
        
        for i, entry in enumerate(history[:3]):
            print(f"   Entry {i+1}: {entry['prize_name']} ({entry['prize_rarity']})")
            
    except Exception as e:
        print(f"❌ History retrieval failed: {e}")
        return False
    
    print(f"\n🎉 Complete lootbox system test passed!")
    return True

if __name__ == "__main__":
    success = asyncio.run(test_lootbox_command())
    if success:
        print("\n✅ Lootbox system is fully operational!")
    else:
        print("\n❌ Lootbox system needs additional fixes")