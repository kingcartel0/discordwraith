#!/usr/bin/env python3
"""Advanced Bunny.net diagnostic tool"""

import os
import requests

def diagnose_bunny_setup():
    """Diagnose Bunny.net configuration issues"""
    print("=== Advanced Bunny.net Diagnostic ===\n")
    
    # Get current configuration
    api_key = os.environ.get('BUNNY_API_KEY', '')
    storage_zone = os.environ.get('BUNNY_STORAGE_ZONE', '')
    cdn_url = os.environ.get('BUNNY_CDN_URL', '')
    
    print("1. Current Configuration:")
    print(f"   BUNNY_API_KEY: {api_key[:8]}...{api_key[-4:]} ({len(api_key)} chars)")
    print(f"   BUNNY_STORAGE_ZONE: {storage_zone}")
    print(f"   BUNNY_CDN_URL: {cdn_url}")
    
    print("\n2. Configuration Issues Found:")
    issues = []
    
    # Check if storage zone looks like a domain instead of zone name
    if 'bunnycdn.com' in storage_zone:
        issues.append("⚠️ STORAGE_ZONE appears to be a domain, should be zone name only")
        print(f"   • Current: {storage_zone}")
        print(f"   • Should be: yourzonename (without domain)")
    
    # Check API key format
    if len(api_key) < 30:
        issues.append("⚠️ API key seems too short for storage zone password")
    elif len(api_key) > 60:
        issues.append("⚠️ API key seems too long for storage zone password")
    
    print(f"\n3. Issues to fix: {len(issues)}")
    for issue in issues:
        print(f"   {issue}")
    
    print("\n4. Correct Configuration Format:")
    print("   BUNNY_API_KEY=your_storage_zone_password_here")
    print("   BUNNY_STORAGE_ZONE=yourzonename")
    print("   BUNNY_CDN_URL=https://cdn.joincartel.org")
    
    print("\n5. How to find correct values:")
    print("   • Login to Bunny.net dashboard")
    print("   • Go to Storage section")
    print("   • Click on your storage zone")
    print("   • Zone name is shown at the top (use this for BUNNY_STORAGE_ZONE)")
    print("   • Click 'FTP & API Access' tab")
    print("   • Copy the Password field (use this for BUNNY_API_KEY)")
    
    # Test with current config anyway
    print("\n6. Testing Current Configuration:")
    if api_key and storage_zone:
        test_url = f"https://storage.bunnycdn.com/{storage_zone}/test.txt"
        print(f"   Testing URL: {test_url}")
        
        try:
            response = requests.put(
                test_url,
                data=b"test",
                headers={
                    'AccessKey': api_key,
                    'Content-Type': 'application/octet-stream'
                },
                timeout=10
            )
            print(f"   Response: {response.status_code} - {response.text}")
            
            if response.status_code == 201:
                print("   ✅ SUCCESS! Configuration is working")
            elif response.status_code == 401:
                print("   ❌ 401 Unauthorized - Wrong API key (use storage zone password)")
            elif response.status_code == 404:
                print("   ❌ 404 Not Found - Wrong storage zone name")
            else:
                print(f"   ❌ Unexpected error: {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ Connection error: {e}")
    
    print("\n=== Diagnostic Complete ===")

if __name__ == "__main__":
    diagnose_bunny_setup()