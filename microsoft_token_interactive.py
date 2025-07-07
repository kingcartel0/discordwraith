#!/usr/bin/env python3
"""
Interactive Microsoft API Token Setup for Minecraft Realms
Handles the OAuth2 device flow authentication process
"""

import requests
import json
import time
import sys
import os
from datetime import datetime, timedelta

class MicrosoftTokenSetup:
    def __init__(self):
        self.client_id = "00000000-0000-0000-0000-000000000000"  # Use proper Azure app registration
        self.scope = "https://graph.microsoft.com/.default"
        self.device_code_url = "https://login.microsoftonline.com/common/oauth2/v2.0/devicecode"
        self.token_url = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
        
    def start_device_flow(self):
        """Start the device authorization flow"""
        print("🔐 Microsoft Authentication Setup")
        print("=" * 50)
        
        # Request device code
        data = {
            'client_id': self.client_id,
            'scope': self.scope
        }
        
        try:
            response = requests.post(self.device_code_url, data=data)
            response.raise_for_status()
            device_info = response.json()
            
            print(f"✅ Device code generated successfully!")
            print(f"📱 Please visit this URL: {device_info['verification_uri']}")
            print(f"🔑 Enter this code: {device_info['user_code']}")
            print(f"⏰ You have {device_info['expires_in']} seconds to complete authentication")
            print()
            print("Instructions:")
            print("1. Open the URL in your browser")
            print("2. Sign in with your Microsoft account")
            print("3. Enter the code shown above")
            print("4. Grant permissions for Minecraft access")
            print("5. Return here and wait for confirmation")
            print()
            
            return device_info
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Error starting authentication: {e}")
            return None
    
    def poll_for_token(self, device_info):
        """Poll for the access token after user completes authentication"""
        device_code = device_info['device_code']
        interval = device_info['interval']
        expires_at = datetime.now() + timedelta(seconds=device_info['expires_in'])
        
        print("🔄 Waiting for authentication...")
        print("(You can safely close this after completing authentication in your browser)")
        print()
        
        while datetime.now() < expires_at:
            data = {
                'grant_type': 'urn:ietf:params:oauth:grant-type:device_code',
                'client_id': self.client_id,
                'device_code': device_code
            }
            
            try:
                response = requests.post(self.token_url, data=data)
                result = response.json()
                
                if response.status_code == 200:
                    # Success!
                    print("✅ Authentication successful!")
                    return result
                    
                elif result.get('error') == 'authorization_pending':
                    print("⏳ Still waiting for authentication...")
                    time.sleep(interval)
                    continue
                    
                elif result.get('error') == 'slow_down':
                    print("⏳ Slowing down polling...")
                    time.sleep(interval + 5)
                    continue
                    
                elif result.get('error') == 'expired_token':
                    print("❌ Authentication expired. Please restart the process.")
                    return None
                    
                else:
                    print(f"❌ Authentication error: {result.get('error_description', 'Unknown error')}")
                    return None
                    
            except requests.exceptions.RequestException as e:
                print(f"❌ Network error: {e}")
                time.sleep(interval)
                continue
        
        print("❌ Authentication timed out. Please restart the process.")
        return None
    
    def get_xbox_token(self, access_token):
        """Exchange Microsoft token for Xbox Live token"""
        url = "https://user.auth.xboxlive.com/user/authenticate"
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        data = {
            "Properties": {
                "AuthMethod": "RPS",
                "SiteName": "user.auth.xboxlive.com",
                "RpsTicket": f"d={access_token}"
            },
            "RelyingParty": "http://auth.xboxlive.com",
            "TokenType": "JWT"
        }
        
        try:
            response = requests.post(url, headers=headers, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"❌ Error getting Xbox token: {e}")
            return None
    
    def get_xsts_token(self, xbox_token):
        """Get XSTS token for Minecraft services"""
        url = "https://xsts.auth.xboxlive.com/xsts/authorize"
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        data = {
            "Properties": {
                "SandboxId": "RETAIL",
                "UserTokens": [xbox_token['Token']]
            },
            "RelyingParty": "rp://api.minecraftservices.com/",
            "TokenType": "JWT"
        }
        
        try:
            response = requests.post(url, headers=headers, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"❌ Error getting XSTS token: {e}")
            return None
    
    def get_minecraft_token(self, xsts_token, xbox_token):
        """Get Minecraft access token"""
        url = "https://api.minecraftservices.com/authentication/login_with_xbox"
        headers = {
            'Content-Type': 'application/json'
        }
        
        # Extract user hash from Xbox token
        user_hash = xbox_token['DisplayClaims']['xui'][0]['uhs']
        
        data = {
            "identityToken": f"XBL3.0 x={user_hash};{xsts_token['Token']}"
        }
        
        try:
            response = requests.post(url, headers=headers, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"❌ Error getting Minecraft token: {e}")
            return None
    
    def verify_token(self, minecraft_token):
        """Verify the Minecraft token works"""
        url = "https://api.minecraftservices.com/minecraft/profile"
        headers = {
            'Authorization': f'Bearer {minecraft_token["access_token"]}'
        }
        
        try:
            response = requests.get(url, headers=headers)
            if response.status_code == 200:
                profile = response.json()
                print(f"✅ Token verified! Minecraft profile: {profile['name']}")
                return True
            else:
                print(f"❌ Token verification failed: {response.status_code}")
                return False
        except requests.exceptions.RequestException as e:
            print(f"❌ Error verifying token: {e}")
            return False
    
    def save_token(self, minecraft_token):
        """Save the token to a file"""
        token_data = {
            'access_token': minecraft_token['access_token'],
            'refresh_token': minecraft_token.get('refresh_token'),
            'expires_at': (datetime.now() + timedelta(seconds=minecraft_token.get('expires_in', 3600))).isoformat(),
            'created_at': datetime.now().isoformat()
        }
        
        with open('minecraft_token.json', 'w') as f:
            json.dump(token_data, f, indent=2)
        
        print(f"💾 Token saved to minecraft_token.json")
        print(f"🔑 Access Token: {minecraft_token['access_token'][:20]}...")
        return minecraft_token['access_token']
    
    def run_interactive_setup(self):
        """Run the complete interactive setup"""
        print("Starting Microsoft API Token Setup for Minecraft Realms")
        print("This will authenticate your Microsoft account for Minecraft API access")
        print()
        
        # Step 1: Start device flow
        device_info = self.start_device_flow()
        if not device_info:
            return None
        
        # Step 2: Wait for user authentication
        token_response = self.poll_for_token(device_info)
        if not token_response:
            return None
        
        print("🔄 Processing tokens...")
        
        # Step 3: Get Xbox token
        xbox_token = self.get_xbox_token(token_response['access_token'])
        if not xbox_token:
            return None
        
        # Step 4: Get XSTS token
        xsts_token = self.get_xsts_token(xbox_token)
        if not xsts_token:
            return None
        
        # Step 5: Get Minecraft token
        minecraft_token = self.get_minecraft_token(xsts_token, xbox_token)
        if not minecraft_token:
            return None
        
        # Step 6: Verify token
        if not self.verify_token(minecraft_token):
            return None
        
        # Step 7: Save token
        access_token = self.save_token(minecraft_token)
        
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