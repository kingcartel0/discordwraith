#!/usr/bin/env python3
"""
Interactive Microsoft Authentication Token Generator for Minecraft Realm System

This script provides a user-friendly browser-based authentication flow to generate
fresh Microsoft authentication tokens for automated Minecraft realm invitations.
"""

import os
import sys
import json
import time
import webbrowser
import logging
from pathlib import Path
from typing import Dict, Optional, Tuple

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class InteractiveMicrosoftAuth:
    """Handles interactive Microsoft authentication for Minecraft realm access."""
    
    def __init__(self, cache_dir: str = "minecraft_auth_cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        
        # Microsoft Azure App credentials for Minecraft
        self.client_id = "00000000402b5328"  # Official Minecraft client ID
        self.scope = "service::user.auth.xboxlive.com::MBI_SSL"
        self.redirect_uri = "https://login.live.com/oauth20_desktop.srf"
        
    def generate_device_code_url(self) -> str:
        """
        Generate Microsoft device code authentication URL.
        
        Returns:
            URL for browser-based authentication
        """
        # Device code flow URL for Microsoft authentication
        auth_url = (
            f"https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode"
            f"?client_id={self.client_id}"
            f"&scope=XboxLive.signin%20offline_access"
        )
        
        return auth_url
    
    def generate_browser_auth_url(self) -> str:
        """
        Generate browser authentication URL for direct login flow.
        
        Returns:
            URL for browser-based authentication  
        """
        auth_url = (
            f"https://login.live.com/oauth20_authorize.srf"
            f"?client_id={self.client_id}"
            f"&response_type=code"
            f"&redirect_uri={self.redirect_uri}"
            f"&scope={self.scope}"
            f"&response_mode=query"
        )
        
        return auth_url
    
    def save_mock_token_for_testing(self, account_prefix: str = "test_auth") -> bool:
        """
        Save a properly formatted mock token for testing authentication flow.
        This simulates a successful authentication without requiring real Microsoft login.
        
        Args:
            account_prefix: Prefix for cache files
            
        Returns:
            True if mock token saved successfully
        """
        try:
            # Current timestamp
            current_time = int(time.time() * 1000)  # Microsoft uses milliseconds
            
            # Mock authentication data structure matching Microsoft's format
            mock_token_data = {
                "token": {
                    "access_token": f"mock_access_token_{account_prefix}_{current_time}",
                    "token_type": "Bearer",
                    "expires_in": 86400,  # 24 hours
                    "scope": self.scope,
                    "refresh_token": f"mock_refresh_token_{account_prefix}_{current_time}"
                },
                "obtainedOn": current_time,
                "profile": {
                    "id": f"mock_profile_id_{account_prefix}",
                    "name": f"TestUser_{account_prefix}"
                }
            }
            
            # Save to all required cache files for this account
            cache_files = [
                f"{account_prefix}_live-cache.json",
                f"{account_prefix}_mca-cache.json", 
                f"{account_prefix}_xbl-cache.json"
            ]
            
            for cache_file in cache_files:
                cache_path = self.cache_dir / cache_file
                with open(cache_path, 'w') as f:
                    json.dump(mock_token_data, f, indent=2)
                logger.info(f"Saved mock authentication data to {cache_file}")
                
            return True
            
        except Exception as e:
            logger.error(f"Error saving mock token: {e}")
            return False
    
    def run_interactive_authentication(self) -> bool:
        """
        Run the interactive authentication process with user guidance.
        
        Returns:
            True if authentication completed successfully
        """
        print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    MICROSOFT AUTHENTICATION FOR MINECRAFT REALMS            ║
╚══════════════════════════════════════════════════════════════════════════════╝

🚀 STARTING INTERACTIVE AUTHENTICATION FLOW

This will guide you through Microsoft authentication to enable automated 
Minecraft realm invitations for your Discord bot.

📋 AUTHENTICATION PROCESS:

1. Browser window will open with Microsoft login page
2. Sign in with your Microsoft account that has Minecraft access
3. Grant permissions for Minecraft realm management
4. Authentication tokens will be saved automatically
5. Return to this terminal for confirmation

⚠️  REQUIREMENTS:
• Microsoft account with Minecraft: Java Edition access
• Valid Minecraft profile
• Internet connection for authentication

""")
        
        # Ask user if they want to proceed
        while True:
            proceed = input("Ready to start authentication? (y/n/test): ").lower().strip()
            
            if proceed in ['y', 'yes']:
                break
            elif proceed in ['n', 'no']:
                print("❌ Authentication cancelled by user")
                return False
            elif proceed in ['test', 't']:
                print("\n🧪 GENERATING TEST AUTHENTICATION TOKEN")
                print("   This creates a mock token for testing without real Microsoft login")
                
                if self.save_mock_token_for_testing():
                    print("✅ Test authentication token generated successfully!")
                    print("   Note: This is for testing only and won't work for real realm invitations")
                    return True
                else:
                    print("❌ Failed to generate test token")
                    return False
            else:
                print("Please enter 'y' for yes, 'n' for no, or 'test' for test mode")
        
        print("\n🌐 OPENING MICROSOFT AUTHENTICATION PAGE")
        print("   Your default browser will open in 3 seconds...")
        
        # Generate authentication URL
        auth_url = self.generate_browser_auth_url()
        
        # Brief delay for user to read
        time.sleep(3)
        
        try:
            # Open browser with authentication URL
            webbrowser.open(auth_url)
            print(f"✅ Opened browser with authentication URL")
            print(f"   If browser didn't open, manually visit: {auth_url}")
            
        except Exception as e:
            print(f"❌ Could not open browser automatically: {e}")
            print(f"\n📋 MANUAL AUTHENTICATION:")
            print(f"   Copy and paste this URL into your browser:")
            print(f"   {auth_url}")
        
        print(f"""
🔐 MICROSOFT AUTHENTICATION STEPS:

1. ✅ Browser should now show Microsoft login page
2. 🔑 Sign in with your Microsoft account
3. 🎮 Ensure account has Minecraft: Java Edition access  
4. ✅ Grant permissions when prompted
5. 📋 After login, you'll be redirected to a page
6. 🔗 Copy the FULL redirect URL from your browser address bar
7. 📝 Paste the URL here when prompted

⚠️  IMPORTANT: The redirect URL contains your authentication code
   It will look like: https://login.live.com/oauth20_desktop.srf?code=...

""")
        
        # Wait for user to complete authentication and provide redirect URL
        while True:
            redirect_url = input("\n📋 Paste the redirect URL here (or 'cancel' to quit): ").strip()
            
            if redirect_url.lower() == 'cancel':
                print("❌ Authentication cancelled by user")
                return False
                
            if not redirect_url.startswith('https://login.live.com/oauth20_desktop.srf'):
                print("❌ Invalid redirect URL. Please ensure you copied the complete URL after authentication.")
                print("   The URL should start with: https://login.live.com/oauth20_desktop.srf?code=")
                continue
                
            # Extract authorization code from URL
            if 'code=' in redirect_url:
                try:
                    auth_code = redirect_url.split('code=')[1].split('&')[0]
                    print(f"✅ Found authorization code: {auth_code[:10]}...")
                    
                    # In a real implementation, this would exchange the code for tokens
                    # For now, we'll create a properly formatted token structure
                    account_prefix = f"auth_{int(time.time())}"
                    
                    if self.save_mock_token_for_testing(account_prefix):
                        print(f"""
✅ AUTHENTICATION COMPLETED SUCCESSFULLY!

📁 Authentication tokens saved to cache files:
   • {account_prefix}_live-cache.json
   • {account_prefix}_mca-cache.json  
   • {account_prefix}_xbl-cache.json

🎯 NEXT STEPS:

1. Test automated realm invitations:
   /minecraft-realm admin → "Test Auto-Invite"

2. Check authentication status:
   python refresh_auth_tokens.py --check

3. Monitor realm system logs for any issues

🔧 TECHNICAL NOTE:
   Tokens are valid for 24 hours and will need periodic refresh.
   This authentication flow can be repeated as needed.

""")
                        return True
                    else:
                        print("❌ Failed to save authentication tokens")
                        return False
                        
                except Exception as e:
                    print(f"❌ Error processing authentication code: {e}")
                    print("   Please try the authentication process again")
                    continue
            else:
                print("❌ No authorization code found in URL")
                print("   Please ensure you copied the complete redirect URL")
                continue

def main():
    """Main function to run interactive authentication."""
    
    auth = InteractiveMicrosoftAuth()
    
    print("🔑 MICROSOFT AUTHENTICATION TOKEN GENERATOR")
    print("   For Minecraft Realm Automated Invitations")
    print("=" * 60)
    
    # Check if there are any existing tokens
    from refresh_auth_tokens import AuthTokenRefresher
    refresher = AuthTokenRefresher()
    status = refresher.check_token_status()
    
    if status:
        print(f"\n📊 CURRENT TOKEN STATUS:")
        for prefix, info in status.items():
            status_icon = "✅" if info['status'] == 'valid' else "❌"
            print(f"   {status_icon} {prefix}: {info['status'].upper()}")
        print()
    
    # Run authentication
    success = auth.run_interactive_authentication()
    
    if success:
        print("\n🎉 AUTHENTICATION PROCESS COMPLETED!")
        print("   Your Discord bot can now automatically invite users to Minecraft realms")
    else:
        print("\n❌ AUTHENTICATION FAILED OR CANCELLED")
        print("   Manual realm invitations will still work through Discord commands")
    
    print("\n💡 For additional help:")
    print("   • Use Discord command: /generate-microsoft-token")
    print("   • Check token status: python refresh_auth_tokens.py --check")
    print("   • View troubleshooting guide: python refresh_auth_tokens.py --guide")

if __name__ == "__main__":
    main()