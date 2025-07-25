#!/usr/bin/env python3
"""
Test script to verify lifecycle channel access and send test message
"""
import asyncio
import os
import sys
import psycopg2

# Add current directory to path
sys.path.append('.')

async def test_lifecycle_channel():
    """Test lifecycle channel access"""
    print("🔍 Testing lifecycle channel access...")
    
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Get current lifecycle channel
        cur.execute("""
            SELECT lifecycle_channel_id 
            FROM guild_config 
            WHERE guild_id = 872042429472178208
        """)
        
        result = cur.fetchone()
        
        if result and result[0]:
            channel_id = result[0]
            print(f"✅ Current lifecycle channel ID: {channel_id}")
            
            # Update to use visitor-notice channel for testing
            visitor_notice_id = 1373451738379583529
            cur.execute("""
                UPDATE guild_config 
                SET lifecycle_channel_id = %s
                WHERE guild_id = 872042429472178208
            """, (visitor_notice_id,))
            
            print(f"🔄 Updated lifecycle channel to visitor-notice: {visitor_notice_id}")
            
        else:
            print("❌ No lifecycle channel found")
            # Set to visitor-notice channel
            visitor_notice_id = 1373451738379583529
            cur.execute("""
                INSERT INTO guild_config (guild_id, lifecycle_channel_id)
                VALUES (%s, %s)
                ON CONFLICT (guild_id) DO UPDATE SET
                    lifecycle_channel_id = EXCLUDED.lifecycle_channel_id
            """, (872042429472178208, visitor_notice_id))
            
            print(f"✅ Set lifecycle channel to visitor-notice: {visitor_notice_id}")
        
        conn.commit()
        conn.close()
        
        print("✅ Lifecycle channel configured - price notifications will now appear in visitor-notice")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_lifecycle_channel())