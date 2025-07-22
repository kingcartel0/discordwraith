#!/usr/bin/env python3
"""
Direct RSI sync troubleshooting and fix
"""

import requests
import asyncio
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_rsi_direct():
    """Test RSI connectivity directly"""
    print("Testing RSI connectivity...")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        # Test basic RSI connection
        response = requests.get("https://robertsspaceindustries.com", headers=headers, timeout=10)
        print(f"RSI Status: {response.status_code}")
        
        # Test organization search
        org_url = "https://robertsspaceindustries.com/orgs/CARTELPMC"
        org_response = requests.get(org_url, headers=headers, timeout=10)
        print(f"CARTEL Org Status: {org_response.status_code}")
        
        # Test profile access
        profile_url = "https://robertsspaceindustries.com/citizens/TestUser"
        profile_response = requests.get(profile_url, headers=headers, timeout=10)
        print(f"Profile Access Status: {profile_response.status_code}")
        
        return True
    except Exception as e:
        print(f"RSI connection failed: {e}")
        return False

def check_verification_database():
    """Check verification database status"""
    print("\nChecking verification database...")
    try:
        import sqlite3
        
        # Check if verification databases exist
        databases = ['verified_users.db', 'guild_configs.db']
        for db_name in databases:
            if os.path.exists(db_name):
                print(f"✓ {db_name} exists")
                conn = sqlite3.connect(db_name)
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
                tables = cursor.fetchall()
                print(f"  Tables: {[table[0] for table in tables]}")
                conn.close()
            else:
                print(f"✗ {db_name} missing")
        return True
    except Exception as e:
        print(f"Database check failed: {e}")
        return False

def main():
    print("=== RSI SYNC DIAGNOSTIC ===")
    
    # Test 1: Direct RSI connectivity
    rsi_ok = test_rsi_direct()
    
    # Test 2: Database integrity
    db_ok = check_verification_database()
    
    # Test 3: Common issues
    print("\n=== COMMON RSI SYNC ISSUES ===")
    print("1. Handle not in CARTEL organization")
    print("2. Verification code not in profile bio")
    print("3. Profile set to private")
    print("4. Incorrect Star Citizen handle format")
    print("5. Verification code expired")
    
    print("\n=== SOLUTIONS ===")
    print("1. Join CARTEL organization first")
    print("2. Add verification code to profile biography section")
    print("3. Make profile public during verification")
    print("4. Use exact handle from RSI website")
    print("5. Generate new verification code if needed")
    
    if rsi_ok and db_ok:
        print("\n✓ System appears functional - issue likely user-specific")
    else:
        print("\n✗ System issues detected")

if __name__ == "__main__":
    main()