#!/usr/bin/env python3
"""
Force server name rotation test script
"""
import asyncio
import sys
import os
sys.path.append('.')

async def force_server_rotation():
    """Force a manual server name rotation"""
    print("🔄 Forcing server name rotation...")
    
    try:
        # Import the actual bot instance and server name manager
        from bot import bot, server_name_manager
        
        guild_id = 872042429472178208
        
        # Get current configuration
        config = server_name_manager.get_guild_config(guild_id)
        current_index = config.get('current_name_index', 0)
        mode = config.get('rotation_mode', 'random')
        
        print(f"Current config: index={current_index}, mode={mode}")
        
        # Force rotation with manual type to clear price cache
        await server_name_manager.rotate_guild_name(
            guild_id=guild_id, 
            current_index=current_index,
            mode=mode,
            rotation_type='manual'
        )
        
        print("✅ Manual rotation completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during rotation: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(force_server_rotation())