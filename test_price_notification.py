#!/usr/bin/env python3
"""
Test script to force price refresh and verify lifecycle notifications
"""
import asyncio
import os
import sys
import psycopg2
from datetime import datetime, timezone

# Add current directory to path
sys.path.append('.')

async def force_price_refresh():
    """Force price refresh to test lifecycle notifications"""
    print("💰 Testing price refresh notifications...")
    
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Force price refresh by setting last refresh to old time
        print("🔄 Forcing price refresh...")
        cur.execute("""
            UPDATE price_refresh_status 
            SET last_refresh = NOW() - INTERVAL '10 minutes'
            WHERE guild_id = 872042429472178208
        """)
        
        # Check if lifecycle channel is configured
        cur.execute("""
            SELECT lifecycle_channel_id 
            FROM guild_config 
            WHERE guild_id = 872042429472178208
        """)
        
        lifecycle_result = cur.fetchone()
        
        if lifecycle_result and lifecycle_result[0]:
            print(f"✅ Lifecycle channel configured: {lifecycle_result[0]}")
        else:
            print("❌ No lifecycle channel configured - setting one up...")
            # Set default lifecycle channel
            cur.execute("""
                UPDATE guild_config 
                SET lifecycle_channel_id = 1391481113037189273
                WHERE guild_id = 872042429472178208
            """)
        
        conn.commit()
        conn.close()
        
        print("✅ Price refresh forced - notifications should appear in lifecycle channel")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(force_price_refresh())