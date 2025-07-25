#!/usr/bin/env python3
"""
Test lifecycle notification system
"""
import asyncio
import os
import sys
import psycopg2

# Add current directory to path
sys.path.append('.')

async def fix_lifecycle_channel():
    """Fix lifecycle channel configuration"""
    print("🔧 Fixing lifecycle channel configuration...")
    
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Set lifecycle channel to dev-bots channel (not visitor-notice to avoid spam)
        # Using dev-bots channel: 1328948377810894858
        dev_bots_channel = 1328948377810894858
        
        cur.execute("""
            UPDATE guild_config 
            SET lifecycle_channel_id = %s
            WHERE guild_id = 872042429472178208
        """, (dev_bots_channel,))
        
        conn.commit()
        conn.close()
        
        print(f"✅ Lifecycle channel set to dev-bots: {dev_bots_channel}")
        print("🔔 Bot startup/shutdown notifications will now appear in dev-bots")
        print("🚨 System error alerts will be sent to dev-bots")
        print("📊 API health monitoring will notify dev-bots")
        print("⚠️ Price refresh notifications are still disabled")
        
    except Exception as e:
        print(f"❌ Fix failed: {e}")

if __name__ == "__main__":
    asyncio.run(fix_lifecycle_channel())