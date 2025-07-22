#!/usr/bin/env python3
"""
Simple Minecraft Realm Setup Guide
For users who want to set up Minecraft realm integration without complex API authentication
"""

import os
import sqlite3
from datetime import datetime

def create_simple_realm_config(guild_id, realm_name, realm_code):
    """Create a simple realm configuration using realm invitation code"""
    
    db_path = "minecraft_realm.db"
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if config exists
        cursor.execute('SELECT * FROM realm_configs WHERE guild_id = ?', (guild_id,))
        existing = cursor.fetchone()
        
        if existing:
            print(f"⚠️  Realm configuration already exists for guild {guild_id}")
            print(f"Current realm: {existing[1]}")
            print(f"Current code: {existing[3]}")
            
            update = input("Do you want to update it? (y/n): ").strip().lower()
            if update != 'y':
                print("❌ Setup cancelled")
                return False
        
        # Insert or update configuration
        cursor.execute('''
            INSERT OR REPLACE INTO realm_configs 
            (guild_id, realm_name, realm_code, max_players, whitelist_enabled, 
             auto_approve, verification_required, auto_invite, updated_at)
            VALUES (?, ?, ?, 10, 1, 0, 1, 0, ?)
        ''', (guild_id, realm_name, realm_code, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        
        print("✅ Realm configuration created successfully!")
        print(f"Guild ID: {guild_id}")
        print(f"Realm Name: {realm_name}")
        print(f"Realm Code: {realm_code}")
        print(f"Method: Realm Invitation Link")
        print(f"Auto-approve: Disabled (requires manual approval)")
        print(f"Verification required: Yes")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating realm configuration: {e}")
        return False

def show_setup_instructions():
    """Show instructions for setting up realm integration"""
    
    print("=" * 60)
    print("🎮 MINECRAFT REALM SETUP INSTRUCTIONS")
    print("=" * 60)
    
    print("\n📋 STEP 1: Get Your Realm Information")
    print("   1. Open Minecraft Java Edition")
    print("   2. Go to 'Play' > 'Realms'")
    print("   3. Select your realm and click 'Configure'")
    print("   4. Click 'Players' tab")
    print("   5. Copy the 'Realm Invite Link' or 'Realm Code'")
    print("   6. The code looks like: 'Ab1Cd2Ef3Gh4' (11 characters)")
    
    print("\n🤖 STEP 2: Configure in Discord")
    print("   1. Use the /setup-minecraft-automation command")
    print("   2. Choose 'Realm Invite Link' method")
    print("   3. Enter your realm name and code")
    print("   4. The bot will handle user approvals manually")
    
    print("\n⚙️  STEP 3: Test the System")
    print("   1. Use /minecraft-realm panel to see the interface")
    print("   2. Test requesting access to your realm")
    print("   3. Approve requests using the admin panel")
    
    print("\n" + "=" * 60)
    print("💡 RECOMMENDATION: Use Realm Invite Link Method")
    print("   - Simple and reliable")
    print("   - No complex API authentication needed")
    print("   - Manual approval ensures control over access")
    print("   - Works with any Minecraft realm")
    print("=" * 60)

if __name__ == "__main__":
    show_setup_instructions()
    
    print("\n🔧 QUICK SETUP TOOL")
    print("Do you want to create a realm configuration now? (y/n): ", end="")
    
    choice = input().strip().lower()
    if choice == 'y':
        print("\nEnter your Discord server (guild) ID: ", end="")
        guild_id = input().strip()
        
        print("Enter your realm name: ", end="")
        realm_name = input().strip()
        
        print("Enter your realm invitation code: ", end="")
        realm_code = input().strip()
        
        try:
            guild_id = int(guild_id)
            if len(realm_code) == 11 and realm_code.isalnum():
                create_simple_realm_config(guild_id, realm_name, realm_code)
            else:
                print("❌ Invalid realm code format. Should be 11 alphanumeric characters.")
        except ValueError:
            print("❌ Invalid guild ID. Must be a number.")
    else:
        print("✅ Setup instructions displayed. Use /setup-minecraft-automation in Discord when ready.")