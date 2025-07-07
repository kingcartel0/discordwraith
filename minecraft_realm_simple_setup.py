#!/usr/bin/env python3
"""
Simple Minecraft Realm Setup
Provides manual configuration options for realm automation
"""

import sqlite3
import json
import os

def setup_realm_configuration():
    """Setup realm configuration with manual options"""
    print("=== MINECRAFT REALM CONFIGURATION ===")
    print()
    
    # Create database connection
    conn = sqlite3.connect("minecraft_realm.db")
    cursor = conn.cursor()
    
    print("I'll help you set up automated Minecraft realm invitations.")
    print("We have several options depending on your preference:\n")
    
    print("OPTION 1: Realm Invite Link (Simplest)")
    print("✅ Generate a shareable link from your realm")
    print("✅ Anyone with link can join instantly")
    print("✅ No authentication needed")
    print("✅ Can be refreshed to revoke access")
    print()
    
    print("OPTION 2: Manual Instructions (Most Reliable)")
    print("✅ Provide clear step-by-step instructions")
    print("✅ Users follow manual process")
    print("✅ No technical complications")
    print("✅ Works 100% of the time")
    print()
    
    print("OPTION 3: API Integration (Advanced)")
    print("⚠️  Requires Microsoft account authentication")
    print("⚠️  More complex setup")
    print("✅ Fully automated when working")
    print()
    
    while True:
        choice = input("Which option would you like to use? (1/2/3): ").strip()
        if choice in ['1', '2', '3']:
            break
        print("Please enter 1, 2, or 3")
    
    guild_id = 872042429472178208  # CARTEL guild ID
    
    if choice == '1':
        setup_invite_link_option(cursor, guild_id)
    elif choice == '2':
        setup_manual_instructions_option(cursor, guild_id)
    elif choice == '3':
        setup_api_integration_option(cursor, guild_id)
    
    conn.commit()
    conn.close()
    
    print("\n✅ Configuration saved successfully!")
    print("Your Discord bot will now handle realm access based on your chosen method.")

def setup_invite_link_option(cursor, guild_id):
    """Setup using realm invite link"""
    print("\n--- REALM INVITE LINK SETUP ---")
    print()
    print("To get your realm invite link:")
    print("1. Open Minecraft Java Edition")
    print("2. Go to Minecraft Realms")
    print("3. Find your realm (CASA CARTEL)")
    print("4. Click the 'Configure' button (gear icon)")
    print("5. Click 'Players' tab")
    print("6. Click 'Share link' button")
    print("7. Copy the link (looks like: https://realms.gg/ABCD1234)")
    print()
    
    realm_link = input("Enter your realm invite link: ").strip()
    
    if not realm_link:
        print("❌ Link is required for this option")
        return
    
    if not realm_link.startswith(('https://realms.gg/', 'https://minecraft.net/realms/')):
        print("❌ Invalid realm link format")
        return
    
    # Extract invite code from link
    invite_code = realm_link.split('/')[-1]
    
    # Save configuration
    cursor.execute('''
        INSERT OR REPLACE INTO realm_configs 
        (guild_id, realm_name, realm_code, auto_invite, invitation_method, updated_at)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    ''', (guild_id, 'CASA CARTEL', invite_code, 1, 'invite_link'))
    
    print(f"✅ Realm invite link configured: {realm_link}")
    print("Approved users will receive this link to join your realm instantly.")

def setup_manual_instructions_option(cursor, guild_id):
    """Setup using manual instructions"""
    print("\n--- MANUAL INSTRUCTIONS SETUP ---")
    print()
    
    realm_name = input("Enter your realm name (default: CASA CARTEL): ").strip() or "CASA CARTEL"
    
    # Save configuration
    cursor.execute('''
        INSERT OR REPLACE INTO realm_configs 
        (guild_id, realm_name, auto_invite, invitation_method, updated_at)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
    ''', (guild_id, realm_name, 1, 'manual_instructions'))
    
    print(f"✅ Manual instructions configured for realm: {realm_name}")
    print("Approved users will receive detailed instructions on how to request realm access.")

def setup_api_integration_option(cursor, guild_id):
    """Setup using API integration"""
    print("\n--- API INTEGRATION SETUP ---")
    print()
    print("This option requires:")
    print("1. Microsoft account that owns the realm")
    print("2. API token/authentication")
    print("3. Technical setup")
    print()
    
    realm_name = input("Enter your realm name (default: CASA CARTEL): ").strip() or "CASA CARTEL"
    
    print("\nFor API integration, you'll need to:")
    print("1. Get a Microsoft authentication token")
    print("2. Configure prismarine-realms")
    print("3. Test the integration")
    print()
    
    api_token = input("Enter API token (leave blank to skip for now): ").strip()
    
    # Save configuration
    cursor.execute('''
        INSERT OR REPLACE INTO realm_configs 
        (guild_id, realm_name, api_token, auto_invite, invitation_method, updated_at)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    ''', (guild_id, realm_name, api_token or None, 1, 'api_integration'))
    
    print(f"✅ API integration configured for realm: {realm_name}")
    if not api_token:
        print("⚠️  API token not provided - will use fallback methods")

def show_current_configuration():
    """Show current realm configuration"""
    try:
        conn = sqlite3.connect("minecraft_realm.db")
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM realm_configs WHERE guild_id = ?', (872042429472178208,))
        config = cursor.fetchone()
        
        if config:
            print("\n=== CURRENT CONFIGURATION ===")
            print(f"Realm Name: {config[2]}")
            print(f"Invitation Method: {config[6]}")
            print(f"Auto-invite: {'Enabled' if config[4] else 'Disabled'}")
            print(f"Last Updated: {config[7]}")
        else:
            print("No configuration found")
            
        conn.close()
        
    except Exception as e:
        print(f"Error reading configuration: {e}")

if __name__ == "__main__":
    # Show current config first
    show_current_configuration()
    
    # Run setup
    setup_realm_configuration()