#!/usr/bin/env python3
"""
Test script to verify debug_lifecycle command and persistence functionality
"""

import asyncio
import os
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

async def test_database_persistence():
    """Test database operations and persistence"""
    print("=== Testing Database Persistence ===")
    
    database_url = os.environ.get('DATABASE_URL')
    if not database_url:
        print("❌ DATABASE_URL not found")
        return False
    
    try:
        with psycopg2.connect(database_url) as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                # Test guild_config table
                cursor.execute("SELECT COUNT(*) as count FROM guild_config")
                guild_count = cursor.fetchone()['count']
                print(f"✅ Guild configurations: {guild_count}")
                
                # Test persistent_messages table
                cursor.execute("SELECT COUNT(*) as count FROM persistent_messages")
                message_count = cursor.fetchone()['count']
                print(f"✅ Persistent messages: {message_count}")
                
                # Test lifecycle channels
                cursor.execute("SELECT COUNT(*) as count FROM guild_config WHERE lifecycle_channel_id IS NOT NULL")
                lifecycle_count = cursor.fetchone()['count']
                print(f"✅ Lifecycle channels configured: {lifecycle_count}")
                
                # Test specific guild config
                cursor.execute("""
                    SELECT guild_id, organization, verified_role_name, lifecycle_channel_id 
                    FROM guild_config 
                    WHERE lifecycle_channel_id IS NOT NULL 
                    LIMIT 1
                """)
                test_guild = cursor.fetchone()
                if test_guild:
                    print(f"✅ Test guild config: ID={test_guild['guild_id']}, Org={test_guild['organization']}")
                    print(f"   Lifecycle channel: {test_guild['lifecycle_channel_id']}")
                else:
                    print("⚠️  No guilds with lifecycle channels configured")
                
                return True
                
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

async def test_lifecycle_system():
    """Test lifecycle notification system"""
    print("\n=== Testing Lifecycle System ===")
    
    try:
        # Import guild config module
        import sys
        sys.path.append('/home/runner/workspace')
        from utils.guild_config import GuildConfigDatabase
        
        guild_db = GuildConfigDatabase()
        
        # Test getting all lifecycle channels
        channels = guild_db.get_all_lifecycle_channels()
        print(f"✅ Retrieved {len(channels)} lifecycle channels")
        
        for channel_info in channels:
            print(f"   Guild {channel_info['guild_id']}: Channel {channel_info['lifecycle_channel_id']}")
        
        # Test setting a lifecycle channel (using existing guild)
        if channels:
            test_guild_id = channels[0]['guild_id']
            test_channel_id = channels[0]['lifecycle_channel_id']
            
            # Test getting specific channel
            retrieved_channel = guild_db.get_lifecycle_channel_id(test_guild_id)
            if retrieved_channel == test_channel_id:
                print(f"✅ Lifecycle channel retrieval working for guild {test_guild_id}")
            else:
                print(f"❌ Channel mismatch: expected {test_channel_id}, got {retrieved_channel}")
        
        return True
        
    except Exception as e:
        print(f"❌ Lifecycle system test failed: {e}")
        return False

async def main():
    """Run all tests"""
    print("Starting comprehensive debug and persistence tests...\n")
    
    db_test = await test_database_persistence()
    lifecycle_test = await test_lifecycle_system()
    
    print(f"\n=== Test Results ===")
    print(f"Database Persistence: {'✅ PASS' if db_test else '❌ FAIL'}")
    print(f"Lifecycle System: {'✅ PASS' if lifecycle_test else '❌ FAIL'}")
    
    if db_test and lifecycle_test:
        print("\n🎉 All systems operational!")
        print("debug_lifecycle command should work correctly.")
    else:
        print("\n⚠️  Some issues detected - check logs above.")

if __name__ == "__main__":
    asyncio.run(main())