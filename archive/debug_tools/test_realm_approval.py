#!/usr/bin/env python3
"""
Test realm approval with auto-invite functionality
"""

import sys
import os
import asyncio

# Add the current directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.minecraft_realm_system import MinecraftRealmSystem

async def test_approval_with_autoinvite():
    """Test the approval process with automated invitation"""
    print("Testing realm approval with auto-invite...")
    
    realm_system = MinecraftRealmSystem()
    guild_id = 872042429472178208
    
    # Check pending invitations
    pending = realm_system.get_pending_invitations(guild_id)
    print(f"Found {len(pending)} pending invitations")
    
    if pending:
        invitation = pending[0]
        invitation_id = invitation['id']
        minecraft_username = invitation['minecraft_username']
        discord_user_id = invitation['discord_user_id']
        
        print(f"Processing invitation for: {minecraft_username}")
        print(f"Discord User: {discord_user_id}")
        print(f"Invitation ID: {invitation_id}")
        
        # Approve the invitation
        print("\nApproving invitation...")
        admin_user_id = 123456789  # Test admin
        
        success, message = realm_system.approve_invitation(
            guild_id, invitation_id, admin_user_id
        )
        
        print(f"Approval result: {success}")
        print(f"Message: {message}")
        
        if success:
            print("\nTesting auto-invite functionality...")
            
            # Test the auto-invite
            try:
                api_success, api_message = await realm_system.auto_invite_player(
                    guild_id, minecraft_username, discord_user_id
                )
                
                print(f"Auto-invite success: {api_success}")
                print(f"Auto-invite message: {api_message}")
                
                if api_success:
                    print("\n✅ SUCCESS: Auto-invite worked!")
                else:
                    print(f"\n❌ Auto-invite failed: {api_message}")
                    
            except Exception as e:
                print(f"\n❌ Auto-invite error: {e}")
                import traceback
                traceback.print_exc()
        
    else:
        print("No pending invitations found")

if __name__ == "__main__":
    asyncio.run(test_approval_with_autoinvite())