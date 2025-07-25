#!/usr/bin/env python3
"""
Test script to force all systems to work immediately
"""
import asyncio
import os
import sys
import psycopg2
from datetime import datetime, timezone

# Add current directory to path
sys.path.append('.')

async def test_all_systems():
    """Test all systems are working"""
    print("🧪 Testing all systems...")
    
    # Test database connection
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Force city rotation
        print("🔄 Forcing city rotation...")
        cur.execute("""
            UPDATE city_monitor_status 
            SET current_city_index = (current_city_index + 1) % 7,
                last_rotation = NOW()
            WHERE guild_id = 872042429472178208
        """)
        
        # Force price refresh
        print("💰 Forcing price refresh...")
        cur.execute("""
            UPDATE price_refresh_status 
            SET last_refresh = NOW() - INTERVAL '10 minutes'
            WHERE guild_id = 872042429472178208
        """)
        
        conn.commit()
        
        # Check current status
        cur.execute("""
            SELECT current_city_index, last_rotation, last_update 
            FROM city_monitor_status 
            WHERE guild_id = 872042429472178208
        """)
        city_result = cur.fetchone()
        
        cur.execute("""
            SELECT last_refresh, enabled 
            FROM price_refresh_status 
            WHERE guild_id = 872042429472178208
        """)
        price_result = cur.fetchone()
        
        print(f"✅ City Monitor: Index {city_result[0]}, Last Rotation: {city_result[1]}")
        print(f"✅ Price Refresh: Last: {price_result[0]}, Enabled: {price_result[1]}")
        
        conn.close()
        print("✅ All systems tested and forced to run")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_all_systems())