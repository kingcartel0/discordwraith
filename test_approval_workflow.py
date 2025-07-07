#!/usr/bin/env python3
"""
Test the approval workflow with auto-invite functionality
"""

import sys
import os
import asyncio

# Add the current directory to the path so we can import utils
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.minecraft_realm_system import MinecraftRealmSystem

async def test_approval_workflow():
    """Test the approval workflow and auto-invite functionality"""
    print("🧪 Testing approval workflow with auto-invite...")
    
    realm_system = MinecraftRealmSystem()
    guild_id = 872042429472178208  # CARTEL Discord server
    
    # First, check if we have a pending invitation
    pending_invitations = realm_system.get_pending_invitations(guild_id)
    print(f"\n📊 Found {len(pending_invitations)} pending invitation(s)")
    
    if pending_invitations:
        invitation = pending_invitations[0]
        invitation_id = invitation['id']
        minecraft_username = invitation['minecraft_username']
        discord_user_id = invitation['discord_user_id']
        
        print(f"  - Processing invitation for: {minecraft_username}")
        print(f"  - Discord User ID: {discord_user_id}")
        print(f"  - Invitation ID: {invitation_id}")
        
        # Test the approval process
        print("\n🔄 Simulating approval process...")
        
        # Get config to verify settings
        config = realm_system.get_realm_config(guild_id)
        print(f"  - Configuration found: {bool(config)}")
        
        if config:
            print(f"  - Realm Name: {config.get('realm_name')}")
            print(f"  - Realm ID: {config.get('realm_id')}")
            print(f"  - Invitation Method: {config.get('invitation_method')}")
            print(f"  - Auto-invite enabled: {bool(config.get('auto_invite'))}")
            
            # Check if auto-invite conditions are met
            auto_invite_ready = (
                config.get('auto_invite') and 
                config.get('invitation_method') == 'api_integration'
            )
            print(f"  - Auto-invite ready: {auto_invite_ready}")
        
        # Approve the invitation
        print("\n✅ Approving invitation...")
        admin_user_id = 999999999  # Simulated admin user ID
        
        success, message = realm_system.approve_invitation(
            guild_id, invitation_id, admin_user_id
        )
        
        print(f"  - Approval success: {success}")
        print(f"  - Approval message: {message}")
        
        if success and config and config.get('auto_invite') and config.get('invitation_method') == 'api_integration':
            print("\n🤖 Testing auto-invite functionality...")
            
            try:
                api_success, api_message = await realm_system.auto_invite_player(
                    guild_id, minecraft_username, discord_user_id
                )
                print(f"  - Auto-invite success: {api_success}")
                print(f"  - Auto-invite message: {api_message}")
                
                if api_success:
                    print("\n🎉 SUCCESS: Automated invitation system is working!")
                else:
                    print(f"\n⚠️ Auto-invite failed: {api_message}")
                    
            except Exception as e:
                print(f"\n❌ Auto-invite error: {e}")
                
    else:
        print("  - No pending invitations found for testing")
        print("  - This is expected if all invitations have been processed")
        
        # Let's check the current realm stats
        stats = realm_system.get_realm_stats(guild_id)
        print(f"\n📈 Realm Statistics:")
        print(f"  - Active members: {stats.get('active_members', 0)}")
        print(f"  - Pending invitations: {stats.get('pending_invitations', 0)}")
        print(f"  - Total invitations: {stats.get('total_invitations', 0)}")

if __name__ == "__main__":
    asyncio.run(test_approval_workflow())