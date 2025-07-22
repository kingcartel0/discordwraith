#!/usr/bin/env python3
"""
Test Microsoft authentication detection and realm system with proper error handling
"""

import sys
import os
import asyncio

# Add the current directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.minecraft_realm_system import MinecraftRealmSystem

async def test_auth_detection():
    """Test the authentication detection and error handling"""
    print("Testing Microsoft authentication detection...")
    
    realm_system = MinecraftRealmSystem()
    guild_id = 872042429472178208
    
    # Test with invalid player first to see auth response
    print("\n🔧 Testing authentication with TestPlayer...")
    
    try:
        success, message = await realm_system.auto_invite_player(
            guild_id, "TestPlayer", 987654321
        )
        
        print(f"✅ Result: success={success}")
        print(f"📝 Message: {message}")
        
        if not success and ("expired" in message.lower() or "authenticate" in message.lower()):
            print("\n✅ SUCCESS: Authentication error properly detected!")
            print("The system correctly identified that Microsoft authentication needs to be refreshed.")
        elif success:
            print("\n🎉 AMAZING: Auto-invite actually worked!")
            print("The Microsoft authentication is valid and realm invitation succeeded.")
        else:
            print(f"\n⚠️ Other error detected: {message}")
            
    except Exception as e:
        print(f"\n❌ Exception during auto-invite: {e}")

if __name__ == "__main__":
    asyncio.run(test_auth_detection())