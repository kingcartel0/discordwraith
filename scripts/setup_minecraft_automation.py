#!/usr/bin/env python3
"""
Setup script for Minecraft Realm Automation
Configures the prismarine-realms automation system
"""

import os
import subprocess
import sqlite3
from getpass import getpass

def setup_automation():
    """Setup the Minecraft realm automation system"""
    print("=== MINECRAFT REALM AUTOMATION SETUP ===")
    print()
    
    # 1. Install Node.js dependencies
    print("📦 Installing Node.js dependencies...")
    try:
        result = subprocess.run(['npm', 'install', 'prismarine-realms', 'prismarine-auth', 'sqlite3'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Dependencies installed successfully")
        else:
            print(f"❌ Dependency installation failed: {result.stderr}")
            return False
    except FileNotFoundError:
        print("❌ Node.js not found. Please install Node.js first.")
        return False
    
    # 2. Get Microsoft account credentials
    print("\n🔐 Microsoft Account Setup")
    print("To use automated realm invitations, you need to provide your Microsoft account credentials.")
    print("This is the account that OWNS the Minecraft realm you want to manage.")
    print()
    
    email = input("Enter your Microsoft account email (Minecraft account): ").strip()
    if not email:
        print("❌ Email is required")
        return False
    
    # 3. Setup authentication
    print(f"\n🔑 Setting up authentication for: {email}")
    print("This will open a browser window for Microsoft authentication...")
    
    try:
        result = subprocess.run([
            'node', 'minecraft_realm_automation_cli.js', 
            '--setup-auth', email
        ], capture_output=True, text=True, timeout=120)
        
        if result.returncode == 0:
            print("✅ Authentication setup successful")
        else:
            print(f"❌ Authentication setup failed: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Authentication setup timed out")
        return False
    except Exception as e:
        print(f"❌ Authentication error: {e}")
        return False
    
    # 4. Test realm access
    print("\n🎮 Testing realm access...")
    try:
        result = subprocess.run([
            'node', 'minecraft_realm_automation_cli.js', 
            '--list-realms'
        ], capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            import json
            data = json.loads(result.stdout)
            if data.get('success') and data.get('realms'):
                realms = data['realms']
                print(f"✅ Found {len(realms)} realm(s):")
                for i, realm in enumerate(realms, 1):
                    print(f"   {i}. {realm['name']} (Owner: {realm['owner']})")
                
                # 5. Configure realm in database
                if realms:
                    print("\n🔧 Configuring realm in Discord bot database...")
                    
                    # Ask user to select realm
                    if len(realms) == 1:
                        selected_realm = realms[0]
                        print(f"Auto-selecting realm: {selected_realm['name']}")
                    else:
                        while True:
                            try:
                                choice = int(input(f"Select realm (1-{len(realms)}): ")) - 1
                                if 0 <= choice < len(realms):
                                    selected_realm = realms[choice]
                                    break
                                else:
                                    print("Invalid choice")
                            except ValueError:
                                print("Please enter a number")
                    
                    # Update database configuration
                    update_realm_config(selected_realm)
                    
                    print(f"✅ Configured realm: {selected_realm['name']}")
            else:
                print("❌ No realms found or access denied")
                return False
        else:
            print(f"❌ Realm access test failed: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Realm test error: {e}")
        return False
    
    # 6. Final setup
    print("\n🎯 Final setup...")
    
    # Create automation trigger script
    create_automation_trigger()
    
    print("\n✅ SETUP COMPLETE!")
    print("\nAutomated realm invitations are now configured.")
    print("When Discord users request realm access and get approved,")
    print("the system will automatically attempt to invite them to your Minecraft realm.")
    print()
    print("To manually test an invitation:")
    print(f"  node minecraft_realm_automation_cli.js --invite-player <username>")
    
    return True

def update_realm_config(realm_data):
    """Update the realm configuration in the Discord bot database"""
    try:
        conn = sqlite3.connect("minecraft_realm.db")
        cursor = conn.cursor()
        
        # Update or insert realm configuration
        cursor.execute('''
            INSERT OR REPLACE INTO realm_configs 
            (guild_id, realm_name, realm_id, realm_code, auto_invite, api_token, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ''', (
            872042429472178208,  # CARTEL guild ID
            realm_data['name'],
            realm_data['id'],
            realm_data['id'],  # Use realm ID as code for prismarine-realms
            1,  # Enable auto-invite
            'prismarine-auth',  # Indicate we're using prismarine authentication
        ))
        
        conn.commit()
        conn.close()
        
        print(f"✅ Updated database configuration for realm: {realm_data['name']}")
        
    except Exception as e:
        print(f"❌ Database update failed: {e}")

def create_automation_trigger():
    """Create a script to trigger the automation from Discord bot"""
    trigger_script = '''#!/usr/bin/env python3
"""
Trigger script for Minecraft realm automation
Called by the Discord bot when processing approved invitations
"""

import subprocess
import sys
import json

def trigger_automation(guild_id, username, realm_name="CASA CARTEL"):
    """Trigger the Node.js automation for a specific user"""
    try:
        result = subprocess.run([
            'node', 'minecraft_realm_automation_cli.js',
            '--invite-player', username,
            '--realm-name', realm_name
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            data = json.loads(result.stdout)
            return data.get('success', False), data.get('message', 'Unknown result')
        else:
            return False, f"Automation failed: {result.stderr}"
            
    except subprocess.TimeoutExpired:
        return False, "Automation timed out"
    except Exception as e:
        return False, f"Automation error: {e}"

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python minecraft_automation_trigger.py <guild_id> <username> [realm_name]")
        sys.exit(1)
    
    guild_id = sys.argv[1]
    username = sys.argv[2]
    realm_name = sys.argv[3] if len(sys.argv) > 3 else "CASA CARTEL"
    
    success, message = trigger_automation(guild_id, username, realm_name)
    
    result = {
        "success": success,
        "message": message
    }
    
    print(json.dumps(result))
'''
    
    with open('minecraft_automation_trigger.py', 'w') as f:
        f.write(trigger_script)
    
    # Make executable
    os.chmod('minecraft_automation_trigger.py', 0o755)

if __name__ == "__main__":
    setup_automation()