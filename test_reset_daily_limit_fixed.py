
#!/usr/bin/env python3
"""
Enhanced test script to reset daily lootbox limit with improved error handling
"""
import os
import sys
import asyncio
import psycopg2
from datetime import datetime

sys.path.append('.')

async def test_database_connection():
    """Test database connection and wake up the database if needed"""
    database_url = os.environ.get('DATABASE_URL')
    if not database_url:
        print("❌ DATABASE_URL not set")
        return False
    
    max_retries = 5
    retry_delay = 2
    
    for attempt in range(max_retries):
        try:
            print(f"🔌 Testing database connection (attempt {attempt + 1}/{max_retries})...")
            conn = psycopg2.connect(database_url)
            cursor = conn.cursor()
            
            # Simple test query
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            
            cursor.close()
            conn.close()
            
            if result and result[0] == 1:
                print(f"✅ Database connection successful!")
                return True
            else:
                print(f"⚠️ Unexpected query result: {result}")
                return False
                
        except psycopg2.OperationalError as e:
            if "endpoint is disabled" in str(e):
                print(f"⚠️ Database endpoint is disabled (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    print(f"⏱️ Waiting {retry_delay} seconds for database to wake up...")
                    await asyncio.sleep(retry_delay)
                    retry_delay *= 1.5  # Gradual backoff
                    continue
                else:
                    print(f"❌ Database failed to wake up after {max_retries} attempts")
                    return False
            else:
                print(f"❌ Database connection error: {e}")
                return False
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return False
    
    return False

async def main():
    print("🎰 Enhanced Lootbox Daily Limit Reset Test")
    print("=" * 50)
    
    # Test database connection first
    if not await test_database_connection():
        print("\n❌ Database connection failed. Please:")
        print("1. Check the Replit Database tab")
        print("2. Ensure PostgreSQL database is active")
        print("3. Verify DATABASE_URL environment variable")
        return
    
    # Import lootbox system after confirming database is available
    try:
        from utils.lootbox_system import LootboxSystem
        print("✅ LootboxSystem imported successfully")
    except Exception as e:
        print(f"❌ Error importing LootboxSystem: {e}")
        return
    
    # Create lootbox system
    lootbox_system = LootboxSystem(None)
    
    # Test parameters
    user_id = 1361945247331913850
    guild_id = 872042429472178208
    
    print(f"\n🔄 Testing daily limit reset...")
    print(f"👤 User ID: {user_id}")
    print(f"🏠 Guild ID: {guild_id}")
    
    try:
        # Check current limits before reset
        print(f"\n📊 Checking current limits...")
        
        # Try to get a lootbox to test with
        lootboxes = await lootbox_system.get_guild_lootboxes(guild_id)
        if lootboxes:
            test_lootbox_id = lootboxes[0]['id']
            print(f"🎁 Using lootbox: {lootboxes[0]['name']} (ID: {test_lootbox_id})")
            
            opens_today, max_opens = await lootbox_system.check_daily_limit(user_id, guild_id, test_lootbox_id)
            print(f"📈 Current limit: {opens_today}/{max_opens}")
        else:
            print("⚠️ No lootboxes found in guild")
            test_lootbox_id = None
        
        # Reset daily limit
        print(f"\n🔄 Performing reset...")
        result = await lootbox_system.reset_daily_limit(user_id, guild_id)
        
        if result:
            print(f"✅ Reset successful!")
            
            # Check limits after reset
            if test_lootbox_id:
                opens_today, max_opens = await lootbox_system.check_daily_limit(user_id, guild_id, test_lootbox_id)
                print(f"📊 New limit: {opens_today}/{max_opens}")
        else:
            print(f"❌ Reset failed!")
        
    except Exception as e:
        print(f"❌ Error during reset test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
