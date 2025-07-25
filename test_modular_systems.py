#!/usr/bin/env python3
"""
Test Modular Systems Status
"""

import asyncio
import logging
import psycopg2
import os
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

async def test_systems():
    """Test all modular systems"""
    
    print("🔍 Testing Modular Systems Status")
    print("=" * 50)
    
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        # Check city monitor status
        print("\n🌍 CITY MONITOR STATUS:")
        cur.execute("""
            SELECT guild_id, channel_id, message_id, current_city_index, 
                   last_rotation, last_update, is_active
            FROM city_monitor_status
        """)
        
        results = cur.fetchall()
        if results:
            for row in results:
                guild_id, channel_id, message_id, city_index, last_rotation, last_update, is_active = row
                print(f"  Guild: {guild_id}")
                print(f"  Channel: {channel_id}")
                print(f"  Message ID: {message_id}")
                print(f"  Current City Index: {city_index}")
                print(f"  Last Rotation: {last_rotation}")
                print(f"  Last Update: {last_update}")
                print(f"  Active: {is_active}")
                
                if last_update:
                    minutes_ago = (datetime.now(timezone.utc) - last_update).total_seconds() / 60
                    print(f"  Minutes Since Update: {minutes_ago:.1f}")
        else:
            print("  No city monitor entries found")
        
        # Check price refresh status
        print("\n💰 PRICE REFRESH STATUS:")
        cur.execute("""
            SELECT guild_id, enabled, template, last_refresh, 
                   refresh_interval, current_prices
            FROM price_refresh_status
        """)
        
        results = cur.fetchall()
        if results:
            for row in results:
                guild_id, enabled, template, last_refresh, interval, prices = row
                print(f"  Guild: {guild_id}")
                print(f"  Enabled: {enabled}")
                print(f"  Template: {template}")
                print(f"  Last Refresh: {last_refresh}")
                print(f"  Interval: {interval}s")
                print(f"  Current Prices: {prices}")
                
                if last_refresh:
                    minutes_ago = (datetime.now(timezone.utc) - last_refresh).total_seconds() / 60
                    print(f"  Minutes Since Refresh: {minutes_ago:.1f}")
        else:
            print("  No price refresh entries found")
        
        # Check persistent views
        print("\n🔘 PERSISTENT VIEWS:")
        cur.execute("""
            SELECT COUNT(*) as total, view_type
            FROM persistent_views
            GROUP BY view_type
        """)
        
        results = cur.fetchall()
        if results:
            for count, view_type in results:
                print(f"  {view_type}: {count} views")
        else:
            print("  No persistent views found")
        
        conn.close()
        print("\n✅ Database connectivity test completed")
        
    except Exception as e:
        print(f"❌ Error testing systems: {e}")

if __name__ == "__main__":
    asyncio.run(test_systems())