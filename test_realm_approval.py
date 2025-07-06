#!/usr/bin/env python3
"""
Test Minecraft Realm Approval and API Integration
"""
import asyncio
import sys
import os
sys.path.append('.')
sys.path.append('./utils')

from utils.minecraft_realm_system import MinecraftRealmSystem

async def test_approval():
    realm_system = MinecraftRealmSystem()
    
    # Get pending invitations
    guild_id = 872042429472178208
    pending = realm_system.get_pending_invitations(guild_id)
    
    print(f"Found {len(pending)} pending invitations:")
    for inv in pending:
        print(f"  - ID: {inv['id']}, User: {inv['minecraft_username']}, Type: {inv['request_type']}")
    
    if not pending:
        print("No pending invitations to test")
        return
    
    # Test approval with API integration
    invitation_id = pending[0]['id']
    minecraft_username = pending[0]['minecraft_username']
    discord_user_id = pending[0]['discord_user_id']
    
    print(f"\nTesting approval for invitation ID: {invitation_id}")
    print(f"User: {minecraft_username} (Discord ID: {discord_user_id})")
    
    # Approve the invitation
    print("\n1. Approving invitation...")
    success, message = realm_system.approve_invitation(guild_id, invitation_id, 1361945247331913850)
    print(f"   Result: {success}, Message: {message}")
    
    if success:
        # Test API integration
        print("\n2. Testing API integration...")
        try:
            api_success, api_message = await realm_system.auto_invite_player(
                guild_id, minecraft_username, discord_user_id
            )
            print(f"   API Result: {api_success}")
            print(f"   API Message: {api_message}")
        except Exception as e:
            print(f"   API Error: {e}")
    
    # Check final status
    print("\n3. Final status check...")
    status = realm_system.get_user_realm_status(guild_id, discord_user_id)
    print(f"   User status: {status}")

if __name__ == "__main__":
    asyncio.run(test_approval())