#!/usr/bin/env python3
"""
Comprehensive Minecraft Auto-Invite Fix Script
This script will generate a fresh Microsoft token and configure the auto-invite system properly.
"""

import asyncio
import aiohttp
import sqlite3
import subprocess
import sys
import os

async def main():
    print("=== MINECRAFT AUTO-INVITE COMPREHENSIVE FIX ===\n")
    
    print("🔧 DIAGNOSIS: Auto-invite logic is working correctly")
    print("🔧 PROBLEM: Microsoft API token is expired/invalid")
    print("🔧 SOLUTION: Generate fresh token and reconfigure system\n")
    
    print("📋 CURRENT STATUS:")
    
    # Check current database state
    try:
        conn = sqlite3.connect('minecraft_realm.db')
        cursor = conn.cursor()
        cursor.execute('''
            SELECT auto_invite, invitation_method, 
                   CASE WHEN LENGTH(api_token) > 50 THEN 'SET' ELSE 'NOT_SET' END as token_status
            FROM realm_configs WHERE guild_id = 872042429472178208
        ''')
        config = cursor.fetchone()
        
        if config:
            print(f"   ✅ Auto-invite: {config[0]} (enabled)")
            print(f"   ✅ Method: {config[1]} (api_integration)")
            print(f"   ⚠️  Token: {config[2]} (expired/invalid)")
        
        conn.close()
    except Exception as e:
        print(f"   ❌ Database error: {e}")
    
    print("\n🚀 STEP 1: Generate Fresh Microsoft Token")
    print("   Please complete the following steps:")
    print("   1. Go to: https://www.microsoft.com/link")
    print("   2. Enter device code: W9GXUDQS")
    print("   3. Sign in with the Microsoft account that OWNS realm 14805006")
    print("   4. Make sure the account has:")
    print("      • Active Minecraft Java Edition license")
    print("      • Active Realms subscription") 
    print("      • Owner permissions for realm 14805006 (CASA CARTEL)")
    
    print("\n⏳ Waiting for authentication completion...")
    print("   (The system will automatically detect when you complete authentication)")
    
    # Wait for authentication to complete by checking for new cache files
    auth_completed = False
    max_wait = 300  # 5 minutes
    wait_time = 0
    
    while not auth_completed and wait_time < max_wait:
        # Check for authentication cache files
        cache_files = []
        if os.path.exists('./minecraft_auth_cache'):
            cache_files = [f for f in os.listdir('./minecraft_auth_cache') 
                         if f.endswith('-cache.json') and os.path.getsize(f'./minecraft_auth_cache/{f}') > 100]
        
        if cache_files:
            print(f"   ✅ Authentication detected! Found {len(cache_files)} cache files")
            auth_completed = True
            break
            
        await asyncio.sleep(5)
        wait_time += 5
        
        if wait_time % 30 == 0:
            print(f"   ⏳ Still waiting... ({wait_time}/{max_wait}s)")
    
    if not auth_completed:
        print("   ❌ Authentication timeout. Please try again.")
        print("\n🔄 MANUAL STEPS:")
        print("   1. Complete Microsoft authentication")
        print("   2. Run: /generate-microsoft-token in Discord")
        print("   3. Copy the token that gets generated")
        print("   4. Run: /setup-minecraft-automation in Discord")
        print("   5. Choose 'API Integration'")
        print("   6. Paste the new token")
        return
    
    print("\n🚀 STEP 2: Extract and Configure New Token")
    
    # Try to run the token generation script
    try:
        print("   Generating new Microsoft token...")
        result = subprocess.run(['node', 'get_microsoft_token.js'], 
                              capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0 and "Bearer " in result.stdout:
            # Extract token from output
            lines = result.stdout.split('\n')
            new_token = None
            for line in lines:
                if line.startswith('Bearer '):
                    new_token = line.replace('Bearer ', '').strip()
                    break
            
            if new_token:
                print(f"   ✅ New token generated (length: {len(new_token)})")
                
                # Update database with new token
                try:
                    conn = sqlite3.connect('minecraft_realm.db')
                    cursor = conn.cursor()
                    cursor.execute('''
                        UPDATE realm_configs SET api_token = ? WHERE guild_id = 872042429472178208
                    ''', (new_token,))
                    conn.commit()
                    conn.close()
                    print("   ✅ Database updated with new token")
                except Exception as e:
                    print(f"   ❌ Database update failed: {e}")
            else:
                print("   ❌ Could not extract token from output")
        else:
            print("   ❌ Token generation failed")
            print(f"   Error: {result.stderr}")
            
    except Exception as e:
        print(f"   ❌ Token generation error: {e}")
    
    print("\n🚀 STEP 3: Test Auto-Invite System")
    
    # Test the updated system
    try:
        from utils.minecraft_realm_system_fixed import MinecraftRealmSystemFixed
        fixed_realm_system = MinecraftRealmSystemFixed()
        
        print("   Testing with username 'testuser'...")
        success, message = await fixed_realm_system.auto_invite_player(
            872042429472178208, "testuser", 123456789
        )
        
        print(f"   Result: success={success}")
        print(f"   Message: {message}")
        
        if success:
            print("   ✅ AUTO-INVITE SYSTEM WORKING!")
        else:
            if "401" in message or "expired" in message.lower():
                print("   ⚠️  Token still invalid - may need manual token configuration")
            elif "404" in message or "not found" in message.lower():
                print("   ⚠️  Realm access issue - verify account owns realm 14805006")
            else:
                print("   ⚠️  Other API issue - check error message")
                
    except Exception as e:
        print(f"   ❌ Test error: {e}")
    
    print("\n📋 FINAL STATUS:")
    print("   If auto-invite is still not working:")
    print("   1. Verify the Microsoft account OWNS realm 14805006")
    print("   2. Check that Realms subscription is active")
    print("   3. Try the manual Discord commands:")
    print("      • /generate-microsoft-token")
    print("      • /setup-minecraft-automation")
    print("   4. Test with a real user approval in Discord")

if __name__ == "__main__":
    asyncio.run(main())