#!/usr/bin/env python3
"""
Test API Invitation with Debugging
"""
import asyncio
import sys
import os
sys.path.append('.')
sys.path.append('./utils')

from utils.minecraft_realm_system import MinecraftRealmSystem

async def test_api_call():
    realm_system = MinecraftRealmSystem()
    guild_id = 872042429472178208
    
    # Test with a known Minecraft username
    test_username = "kingcartel"  # Using the same user for testing
    
    print(f"Testing API invitation for: {test_username}")
    
    # Get UUID first
    uuid = await realm_system.get_minecraft_uuid(test_username)
    print(f"UUID lookup: {uuid}")
    
    if not uuid:
        print("❌ Could not get UUID for username")
        return
    
    # Test API call
    try:
        success, message = await realm_system.auto_invite_player(
            guild_id, test_username, 1361945247331913850
        )
        print(f"API Result: {success}")
        print(f"Message: {message}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_api_call())