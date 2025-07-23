
#!/usr/bin/env python3
"""
Comprehensive lootbox system test and debug script
This will test all components and identify the NoneType error
"""

import asyncio
import sys
import os
import traceback
import psycopg2
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

class MockBot:
    def __init__(self):
        pass
    
    def get_guild(self, guild_id):
        return MockGuild(guild_id)

class MockGuild:
    def __init__(self, guild_id):
        self.id = guild_id
        self.name = "Test Guild"
        self.banner = None
        self.icon = None

async def debug_lootbox_system():
    """Comprehensive debug of the lootbox system"""
    print("🔧 COMPREHENSIVE LOOTBOX SYSTEM DEBUG")
    print("=" * 60)
    
    try:
        # Import the lootbox system
        from utils.lootbox_system import LootboxSystem
        from utils.fake_currency_system import FakeCurrencySystem
        
        print("✅ Successfully imported lootbox system modules")
        
        # Initialize mock bot
        mock_bot = MockBot()
        
        # Initialize systems
        print("\n1. Initializing systems...")
        fake_currency = FakeCurrencySystem()
        lootbox_system = LootboxSystem(mock_bot)
        
        print("✅ Systems initialized successfully")
        
        # Test database connection
        print("\n2. Testing database connection...")
        database_url = os.environ.get('DATABASE_URL')
        if not database_url:
            print("❌ DATABASE_URL not found")
            return False
            
        try:
            conn = psycopg2.connect(database_url)
            cursor = conn.cursor()
            cursor.execute('SELECT 1')
            result = cursor.fetchone()
            conn.close()
            print("✅ Database connection successful")
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            return False
        
        # Test guild and user setup
        guild_id = 872042429472178208
        user_id = 1361945247331913850
        
        print(f"\n3. Testing with guild_id: {guild_id}, user_id: {user_id}")
        
        # Add fake currency for testing
        print("\n4. Adding test currency...")
        fake_currency.add_balance(user_id, guild_id, 'currency', 1.0)
        wallet = fake_currency.get_fake_wallet(user_id, guild_id)
        print(f"✅ User wallet: {wallet}")
        
        # Get lootbox configurations
        print("\n5. Testing lootbox retrieval...")
        try:
            lootboxes = await lootbox_system.get_guild_lootboxes(guild_id)
            print(f"✅ Found {len(lootboxes)} lootboxes")
            
            if not lootboxes:
                print("❌ No lootboxes found - creating test lootbox")
                # Create a test lootbox
                lootbox_id = await lootbox_system.create_lootbox(
                    guild_id=guild_id,
                    name="Debug Test Lootbox",
                    description="Test lootbox for debugging",
                    creator_id=user_id,
                    cost_currency='currency',
                    cost_amount=0.001,
                    max_daily_opens=10
                )
                
                # Add test prizes
                await lootbox_system.add_prize(
                    lootbox_id=lootbox_id,
                    name="Test Currency Prize",
                    description="Test prize for debugging",
                    rarity='common',
                    prize_type='currency',
                    prize_value={'currency': 'currency', 'amount': 0.1},
                    weight=1.0
                )
                
                print(f"✅ Created test lootbox with ID: {lootbox_id}")
                lootboxes = await lootbox_system.get_guild_lootboxes(guild_id)
            
            # Test each lootbox
            for lootbox in lootboxes:
                print(f"\n6. Testing lootbox: {lootbox['name']} (ID: {lootbox['id']})")
                
                # Test prize retrieval
                try:
                    prizes = await lootbox_system.get_lootbox_prizes(lootbox['id'])
                    print(f"✅ Found {len(prizes)} prizes")
                    
                    if not prizes:
                        print("❌ No prizes found - skipping this lootbox")
                        continue
                    
                    # Debug each prize
                    for i, prize in enumerate(prizes):
                        print(f"   Prize {i+1}: {prize.get('name', 'NO_NAME')} - {prize.get('rarity', 'NO_RARITY')}")
                        
                        # Check for None values that could cause subscriptable errors
                        if prize is None:
                            print(f"   ❌ Prize {i+1} is None!")
                            continue
                            
                        required_fields = ['id', 'name', 'rarity', 'prize_type', 'prize_value']
                        for field in required_fields:
                            if field not in prize or prize[field] is None:
                                print(f"   ❌ Prize {i+1} missing or None field: {field}")
                    
                    # Test prize selection
                    print(f"\n7. Testing prize selection for lootbox {lootbox['id']}...")
                    selected_prize = await lootbox_system.select_prize(lootbox['id'])
                    
                    if selected_prize is None:
                        print("❌ select_prize returned None!")
                        continue
                    else:
                        print(f"✅ Selected prize: {selected_prize.get('name', 'NO_NAME')}")
                    
                    # Test daily limit check
                    print(f"\n8. Testing daily limit check...")
                    try:
                        opens_today, max_opens = await lootbox_system.check_daily_limit(user_id, guild_id, lootbox['id'])
                        print(f"✅ Daily limit: {opens_today}/{max_opens}")
                    except Exception as e:
                        print(f"❌ Daily limit check failed: {e}")
                        traceback.print_exc()
                        continue
                    
                    # Test lootbox opening (the main function that's failing)
                    print(f"\n9. Testing lootbox opening...")
                    try:
                        # Reset daily limit for testing
                        await lootbox_system.reset_daily_limit(user_id, guild_id, lootbox['id'])
                        
                        result = await lootbox_system.open_lootbox(user_id, guild_id, lootbox['id'])
                        
                        if result is None:
                            print("❌ open_lootbox returned None!")
                            continue
                        
                        print(f"✅ Lootbox opened successfully!")
                        print(f"   Prize: {result.get('prize', {}).get('name', 'NO_NAME')}")
                        print(f"   Animation GIF: {'Present' if result.get('animation_gif') else 'Missing'}")
                        
                        # Save animation if present
                        if result.get('animation_gif'):
                            with open('debug_lootbox_test.gif', 'wb') as f:
                                f.write(result['animation_gif'])
                            print(f"   ✅ Saved test animation: debug_lootbox_test.gif")
                        
                        break  # Success, no need to test more lootboxes
                        
                    except Exception as e:
                        print(f"❌ Lootbox opening failed: {e}")
                        print("Full traceback:")
                        traceback.print_exc()
                        
                        # Try to identify the specific line causing the NoneType error
                        if "'NoneType' object is not subscriptable" in str(e):
                            print("\n🔍 DEBUGGING NONETYPE ERROR:")
                            print("This error typically occurs when trying to access an index/key on a None object")
                            print("Common causes in lootbox system:")
                            print("1. Database query returned None instead of expected result")
                            print("2. Prize selection returned None")
                            print("3. Missing or invalid configuration data")
                            print("4. Animation generation failed and returned None")
                        
                        continue
                        
                except Exception as e:
                    print(f"❌ Prize retrieval failed: {e}")
                    traceback.print_exc()
                    continue
        
        except Exception as e:
            print(f"❌ Lootbox retrieval failed: {e}")
            traceback.print_exc()
            return False
    
    except Exception as e:
        print(f"❌ System initialization failed: {e}")
        traceback.print_exc()
        return False
    
    print("\n" + "=" * 60)
    print("🎉 DEBUG COMPLETED")
    return True

async def fix_common_issues():
    """Fix common issues that cause NoneType errors"""
    print("\n🔧 FIXING COMMON ISSUES...")
    
    try:
        # Run database repair
        from utils.database_repair import repair_lootbox_database
        success = repair_lootbox_database()
        if success:
            print("✅ Database repair completed")
        else:
            print("❌ Database repair failed")
    except Exception as e:
        print(f"❌ Database repair error: {e}")
    
    # Check for missing artwork directories
    artwork_dirs = [
        'generated_artwork',
        'generated_artwork/872042429472178208',
        'generated_artwork/872042429472178208/1',
        'generated_artwork/872042429472178208/3'
    ]
    
    for dir_path in artwork_dirs:
        if not os.path.exists(dir_path):
            os.makedirs(dir_path, exist_ok=True)
            print(f"✅ Created missing directory: {dir_path}")

if __name__ == "__main__":
    try:
        print("Starting comprehensive lootbox debug...")
        asyncio.run(fix_common_issues())
        success = asyncio.run(debug_lootbox_system())
        print(f"\nDEBUG RESULT: {'✅ SUCCESS' if success else '❌ FAILED'}")
    except KeyboardInterrupt:
        print("\n⚠️ Debug interrupted by user")
    except Exception as e:
        print(f"\n💥 FATAL ERROR: {e}")
        traceback.print_exc()
