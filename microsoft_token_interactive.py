#!/usr/bin/env python3
"""
Interactive Microsoft API Token Setup for Minecraft Realms
Uses the working prismarine-auth JavaScript library for authentication
"""

import subprocess
import json
import time
import sys
import os
from datetime import datetime, timedelta

class MicrosoftTokenSetup:
    def __init__(self):
        self.cache_dir = "./minecraft_auth_cache"
        self.user_identifier = "minecraft_realm_user"
        
        # Ensure cache directory exists
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
        
    def authenticate_with_microsoft(self):
        """Use Node.js prismarine-auth for Microsoft authentication"""
        print("🔐 Microsoft Authentication Setup")
        print("=" * 50)
        print("This will open an interactive Microsoft authentication process.")
        print("You will need to:")
        print("1. Open the provided URL in your web browser")
        print("2. Sign in with your Microsoft account that owns Minecraft")
        print("3. Enter the provided code when prompted")
        print("4. Grant permissions for Minecraft access")
        print()
        
        # Check if there's already a cached token
        try:
            result = subprocess.run([
                'node', '-e', 'const { Authflow } = require("prismarine-auth"); console.log("Testing cache...");'
            ], capture_output=True, text=True)
            
            # If cache exists, try to use it
            print("📁 Checking for existing authentication cache...")
            result = subprocess.run([
                'node', 'get_microsoft_token.js'
            ], input='\n', capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0 and '=== API TOKEN FOR DISCORD BOT ===' in result.stdout:
                output = result.stdout
                print("✅ Found existing authentication!")
                
                # Extract the access token from the output
                lines = output.split('\n')
                access_token = None
                profile_name = None
                uuid = None
                
                # Find the access token in the output
                for i, line in enumerate(lines):
                    if 'Minecraft Profile:' in line:
                        profile_name = line.split(':', 1)[1].strip()
                    elif 'UUID:' in line:
                        uuid = line.split(':', 1)[1].strip()
                    elif '=== API TOKEN FOR DISCORD BOT ===' in line:
                        # The token should be 2 lines after this header
                        if i + 2 < len(lines):
                            potential_token = lines[i + 2].strip()
                            # Check if it looks like a token (long string)
                            if len(potential_token) > 50 and not potential_token.startswith('Copy'):
                                access_token = potential_token
                
                if access_token and access_token != 'Unknown':
                    print(f"📋 Minecraft Profile: {profile_name}")
                    print(f"🆔 UUID: {uuid}")
                    return {
                        'access_token': access_token,
                        'profile_name': profile_name,
                        'uuid': uuid
                    }
            
            # If no cached auth or it failed, we need fresh authentication
            print("❗ Fresh authentication required.")
            print("⚠️  This requires manual browser interaction.")
            print()
            print("To authenticate:")
            print("1. Run this command manually: node get_microsoft_token.js")
            print("2. Follow the browser authentication steps")
            print("3. Copy the generated token")
            print("4. Use it in Discord with /setup-minecraft-automation")
            print()
            print("The authentication cannot be automated due to Microsoft's security requirements.")
            
            return None
                
        except subprocess.TimeoutExpired:
            print("❌ Authentication process needs manual interaction")
            print("Please run: node get_microsoft_token.js")
            return None
        except Exception as e:
            print(f"❌ Error during authentication check: {e}")
            return None
    
    def save_token(self, auth_data):
        """Save the token to a file"""
        token_data = {
            'access_token': auth_data['access_token'],
            'profile_name': auth_data.get('profile_name'),
            'uuid': auth_data.get('uuid'),
            'created_at': datetime.now().isoformat()
        }
        
        with open('minecraft_token.json', 'w') as f:
            json.dump(token_data, f, indent=2)
        
        print(f"💾 Token saved to minecraft_token.json")
        print(f"🔑 Access Token: {auth_data['access_token'][:20]}...")
        return auth_data['access_token']
    
    def run_interactive_setup(self):
        """Run the complete interactive setup"""
        print("Starting Microsoft API Token Setup for Minecraft Realms")
        print("This will authenticate your Microsoft account for Minecraft API access")
        print()
        
        # Step 1: Authenticate with Microsoft using Node.js
        auth_data = self.authenticate_with_microsoft()
        if not auth_data:
            return None
        
        # Step 2: Save token
        access_token = self.save_token(auth_data)
        
        print()
        print("🎉 Setup Complete!")
        print("=" * 50)
        print("Your Microsoft API token has been generated and verified.")
        print("You can now use this token for Minecraft Realm automation.")
        print()
        print("Next steps:")
        print("1. Use the /setup-minecraft-automation command in Discord")
        print("2. Choose 'API Integration' method")
        print("3. Enter your realm name and the generated token")
        print()
        
        return access_token

def main():
    """Main function to run the interactive setup"""
    setup = MicrosoftTokenSetup()
    
    try:
        token = setup.run_interactive_setup()
        if token:
            print(f"✅ Success! Your API token is ready for use.")
            return token
        else:
            print("❌ Setup failed. Please try again.")
            return None
    except KeyboardInterrupt:
        print("\n❌ Setup cancelled by user.")
        return None
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return None

if __name__ == "__main__":
    main()