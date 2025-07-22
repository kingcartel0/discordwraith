#!/usr/bin/env python3
"""
Microsoft Authentication Token Refresh Tool for Minecraft Realm System

This script provides a comprehensive solution for refreshing expired Microsoft 
authentication tokens required for automated Minecraft realm invitations.
"""

import os
import sys
import json
import time
import logging
from pathlib import Path
from typing import Dict, Optional, Tuple

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AuthTokenRefresher:
    """Handles Microsoft authentication token refresh for Minecraft realm access."""
    
    def __init__(self, cache_dir: str = "minecraft_auth_cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        
    def check_token_status(self) -> Dict[str, Dict]:
        """
        Check the status of all authentication tokens in the cache directory.
        
        Returns:
            Dict containing token status for each cache file
        """
        status = {}
        
        # Get all cache files
        cache_files = list(self.cache_dir.glob("*_live-cache.json"))
        
        if not cache_files:
            logger.warning("No authentication cache files found")
            return status
            
        for cache_file in cache_files:
            prefix = cache_file.name.split('_')[0]
            
            try:
                with open(cache_file, 'r') as f:
                    cache_data = json.load(f)
                
                if not cache_data or 'token' not in cache_data:
                    status[prefix] = {
                        'status': 'empty',
                        'file': str(cache_file),
                        'message': 'Cache file is empty or missing token data'
                    }
                    continue
                
                token_info = cache_data['token']
                obtained_time = cache_data.get('obtainedOn', 0) / 1000  # Convert from milliseconds
                expires_in = token_info.get('expires_in', 86400)  # Default 24 hours
                
                current_time = time.time()
                expiry_time = obtained_time + expires_in
                
                if current_time > expiry_time:
                    status[prefix] = {
                        'status': 'expired',
                        'file': str(cache_file),
                        'obtained': time.ctime(obtained_time),
                        'expired': time.ctime(expiry_time),
                        'message': f'Token expired {int((current_time - expiry_time) / 3600)} hours ago'
                    }
                else:
                    time_remaining = expiry_time - current_time
                    status[prefix] = {
                        'status': 'valid',
                        'file': str(cache_file),
                        'expires': time.ctime(expiry_time),
                        'message': f'Token valid for {int(time_remaining / 3600)} hours'
                    }
                    
            except (json.JSONDecodeError, FileNotFoundError, KeyError) as e:
                status[prefix] = {
                    'status': 'error',
                    'file': str(cache_file),
                    'message': f'Error reading cache file: {str(e)}'
                }
                
        return status
    
    def clear_expired_tokens(self) -> int:
        """
        Clear all expired or empty authentication tokens.
        
        Returns:
            Number of tokens cleared
        """
        status = self.check_token_status()
        cleared_count = 0
        
        for prefix, info in status.items():
            if info['status'] in ['expired', 'empty', 'error']:
                try:
                    # Clear all related cache files for this prefix
                    for suffix in ['live-cache.json', 'mca-cache.json', 'xbl-cache.json']:
                        cache_file = self.cache_dir / f"{prefix}_{suffix}"
                        if cache_file.exists():
                            cache_file.write_text('{}')
                            logger.info(f"Cleared {cache_file.name}")
                            cleared_count += 1
                            
                except Exception as e:
                    logger.error(f"Error clearing cache for {prefix}: {e}")
                    
        return cleared_count
    
    def generate_authentication_guide(self) -> str:
        """
        Generate a comprehensive guide for users to refresh their authentication tokens.
        
        Returns:
            Formatted guide string
        """
        guide = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                    MINECRAFT REALM AUTHENTICATION REFRESH                   ║
╚══════════════════════════════════════════════════════════════════════════════╝

🔑 AUTHENTICATION TOKENS HAVE EXPIRED

Your Microsoft authentication tokens for Minecraft realm automation have expired.
To restore automated realm invitation functionality, you need to refresh these tokens.

📋 STEP-BY-STEP REFRESH PROCESS:

1️⃣  INTERACTIVE BROWSER AUTHENTICATION (Recommended)
   Run this command in your terminal:
   
   python microsoft_token_interactive.py
   
   This will:
   • Open your default web browser
   • Guide you through Microsoft authentication
   • Automatically save new tokens
   • Restore full realm automation

2️⃣  DISCORD COMMAND AUTHENTICATION
   Use the Discord slash command:
   
   /generate-microsoft-token
   
   This provides:
   • Step-by-step instructions in Discord
   • Browser-based authentication flow
   • Secure token generation

3️⃣  MANUAL NODE.JS AUTHENTICATION
   Run this command if Python method fails:
   
   node get_microsoft_token.js
   
   Follow the prompts for device code authentication.

🔧 TECHNICAL DETAILS:

Cache Status Check:
• Run: python refresh_auth_tokens.py --check
• Shows detailed token status for all accounts

Token Cleanup:
• Run: python refresh_auth_tokens.py --clear
• Removes all expired/invalid tokens

⚠️  IMPORTANT NOTES:

• Authentication is required for automated realm invitations
• Manual realm management still works without tokens
• Tokens expire every 24 hours and need periodic refresh
• Multiple Microsoft accounts can be configured

🎯 AFTER AUTHENTICATION:

Once tokens are refreshed:
• Test with: /minecraft-realm admin → "Test Auto-Invite"
• Verify automated invitations work correctly
• Monitor realm system logs for any issues

💡 TROUBLESHOOTING:

If authentication fails:
1. Clear browser cache and cookies
2. Try incognito/private browsing mode
3. Ensure Microsoft account has Minecraft access
4. Check internet connectivity

For additional help, use: /minecraft-realm admin → "System Status"

╔══════════════════════════════════════════════════════════════════════════════╗
║                        Ready to refresh tokens?                             ║
║                   Run: python microsoft_token_interactive.py                ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
        return guide

def main():
    """Main function to handle command line arguments and display token status."""
    
    refresher = AuthTokenRefresher()
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "--check":
            print("\n🔍 CHECKING AUTHENTICATION TOKEN STATUS...\n")
            status = refresher.check_token_status()
            
            if not status:
                print("❌ No authentication tokens found")
                print("   Authentication setup required for automated realm invitations")
                return
            
            for prefix, info in status.items():
                status_icon = {
                    'valid': '✅',
                    'expired': '❌',
                    'empty': '⚠️',
                    'error': '🔥'
                }.get(info['status'], '❓')
                
                print(f"{status_icon} Account {prefix}:")
                print(f"   Status: {info['status'].upper()}")
                print(f"   Message: {info['message']}")
                print(f"   File: {info['file']}")
                print()
                
        elif command == "--clear":
            print("\n🧹 CLEARING EXPIRED AUTHENTICATION TOKENS...\n")
            cleared = refresher.clear_expired_tokens()
            print(f"✅ Cleared {cleared} expired token files")
            print("   Run authentication refresh to generate new tokens")
            
        elif command == "--guide":
            print(refresher.generate_authentication_guide())
            
        else:
            print(f"Unknown command: {command}")
            print("Available commands: --check, --clear, --guide")
            
    else:
        # Default behavior: show comprehensive status and guide
        print("\n🔍 MICROSOFT AUTHENTICATION STATUS CHECK\n")
        
        status = refresher.check_token_status()
        
        if not status:
            print("❌ No authentication cache files found")
            print(refresher.generate_authentication_guide())
            return
            
        # Show current status
        expired_count = 0
        valid_count = 0
        
        for prefix, info in status.items():
            status_icon = {
                'valid': '✅',
                'expired': '❌', 
                'empty': '⚠️',
                'error': '🔥'
            }.get(info['status'], '❓')
            
            print(f"{status_icon} Account {prefix}: {info['message']}")
            
            if info['status'] in ['expired', 'empty', 'error']:
                expired_count += 1
            elif info['status'] == 'valid':
                valid_count += 1
                
        print(f"\n📊 SUMMARY: {valid_count} valid, {expired_count} expired/invalid tokens")
        
        if expired_count > 0:
            print(refresher.generate_authentication_guide())
        else:
            print("\n✅ All authentication tokens are valid!")
            print("   Automated realm invitations should work correctly.")

if __name__ == "__main__":
    main()