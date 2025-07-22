#!/usr/bin/env python3
"""
Quick test to reset daily lootbox limit for testing
"""
import os
import sys
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
import asyncio

async def main():
    # Create lootbox system
    lootbox_system = LootboxSystem(None)
    
    # Reset daily limit for user 1361945247331913850
    user_id = 1361945247331913850
    guild_id = 872042429472178208
    
    try:
        result = await lootbox_system.reset_daily_limit(user_id, guild_id)
        print(f"Reset result: {result}")
        
        # Check new limit
        opens_today, max_opens = await lootbox_system.check_daily_limit(user_id, guild_id, 16)
        print(f"Daily limit after reset: {opens_today}/{max_opens}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())