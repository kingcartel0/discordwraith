
#!/usr/bin/env python3
"""
Manual city rotation trigger script
Run this to force an immediate city rotation
"""

import asyncio
import sys
import os
from datetime import datetime

# Add the workspace to Python path
sys.path.append('/home/runner/workspace')

async def force_rotation():
    """Force immediate city rotation"""
    try:
        print("🔄 Starting manual city rotation...")
        
        # Import the PostgreSQL city monitor
        from utils.postgresql_city_monitor import PostgreSQLCityMonitor
        
        # Create a mock bot object
        class MockBot:
            def __init__(self):
                pass
            def get_guild(self, guild_id):
                return None
            def get_channel(self, channel_id):
                return None
        
        # Initialize the monitor
        bot = MockBot()
        monitor = PostgreSQLCityMonitor(bot)
        
        # Get current city before rotation
        current_city = monitor.cities[monitor.current_city_index]['name']
        print(f"📍 Current city: {current_city} (index {monitor.current_city_index})")
        
        # Force rotation
        print("🔄 Forcing rotation now...")
        success = await monitor.force_rotate_now()
        
        if success:
            new_city = monitor.cities[monitor.current_city_index]['name']
            print(f"✅ Rotation successful!")
            print(f"📍 New city: {new_city} (index {monitor.current_city_index})")
            print(f"🕐 Rotation completed at: {datetime.now().strftime('%H:%M:%S UTC')}")
        else:
            print("❌ Rotation failed")
            
    except Exception as e:
        print(f"❌ Error during manual rotation: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🌍 Manual City Rotation Script")
    print("=" * 40)
    asyncio.run(force_rotation())
