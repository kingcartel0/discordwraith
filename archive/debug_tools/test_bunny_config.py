#!/usr/bin/env python3
"""Test Bunny.net configuration and authentication"""

import os
import requests
from utils.image_host import ImageHostManager

def test_bunny_config():
    """Test Bunny.net configuration"""
    print("=== Bunny.net Configuration Test ===\n")
    
    # Check environment variables
    print("1. Environment Variables:")
    bunny_api_key = os.environ.get('BUNNY_API_KEY', '')
    bunny_storage_zone = os.environ.get('BUNNY_STORAGE_ZONE', '')
    bunny_cdn_url = os.environ.get('BUNNY_CDN_URL', '')
    
    print(f"   • BUNNY_API_KEY: {'✅ Set' if bunny_api_key else '❌ Missing'}")
    print(f"   • BUNNY_STORAGE_ZONE: {'✅ Set' if bunny_storage_zone else '❌ Missing'}")
    print(f"   • BUNNY_CDN_URL: {'✅ Set' if bunny_cdn_url else '❌ Missing'}")
    
    if bunny_api_key:
        print(f"   • API Key format: {bunny_api_key[:8]}...{bunny_api_key[-4:]} ({len(bunny_api_key)} chars)")
    
    # Test configuration
    print("\n2. Configuration Status:")
    host_manager = ImageHostManager()
    print(f"   • Bunny.net enabled: {'✅ Yes' if host_manager.enabled else '❌ No'}")
    print(f"   • Storage zone: {bunny_storage_zone}")
    print(f"   • CDN URL: {bunny_cdn_url}")
    
    # Test authentication with a small test file
    print("\n3. Authentication Test:")
    if host_manager.enabled:
        try:
            # Create a small test file
            test_content = b"Test file for Bunny.net authentication"
            test_filename = "auth_test.txt"
            
            # Construct the upload URL
            upload_url = f"https://storage.bunnycdn.com/{bunny_storage_zone}/lootbox/{test_filename}"
            
            headers = {
                'AccessKey': bunny_api_key,
                'Content-Type': 'application/octet-stream'
            }
            
            print(f"   • Testing upload to: {upload_url}")
            print(f"   • Using AccessKey: {bunny_api_key[:8]}...{bunny_api_key[-4:]}")
            
            response = requests.put(upload_url, data=test_content, headers=headers, timeout=10)
            
            print(f"   • Response status: {response.status_code}")
            print(f"   • Response text: {response.text}")
            
            if response.status_code == 201:
                print("   ✅ Authentication SUCCESS - Upload worked!")
                cdn_url = f"{bunny_cdn_url}/lootbox/{test_filename}"
                print(f"   • File available at: {cdn_url}")
                
                # Test if file is accessible
                try:
                    access_response = requests.get(cdn_url, timeout=5)
                    if access_response.status_code == 200:
                        print("   ✅ File is accessible via CDN")
                    else:
                        print(f"   ⚠️ File not accessible via CDN: {access_response.status_code}")
                except Exception as e:
                    print(f"   ⚠️ Error accessing file via CDN: {e}")
                    
            elif response.status_code == 401:
                print("   ❌ Authentication FAILED - 401 Unauthorized")
                print("   💡 Solution: Use Storage Zone Password instead of Account API Key")
                print("   📍 Location: Dashboard → Storage → [Zone] → FTP & API Access → Password")
            else:
                print(f"   ❌ Upload failed with status {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ Error during authentication test: {e}")
    else:
        print("   ⚠️ Bunny.net not enabled - missing configuration")
    
    print("\n4. Recommendations:")
    if not host_manager.enabled:
        print("   • Set all required environment variables")
    elif bunny_api_key and bunny_storage_zone:
        print("   • If getting 401 errors, use Storage Zone Password instead of Account API Key")
        print("   • Storage Zone Password found in: Dashboard → Storage → [Zone] → FTP & API Access")
        print("   • This is different from your main account API key")
    
    print("\n=== Configuration Test Complete ===")

if __name__ == "__main__":
    test_bunny_config()