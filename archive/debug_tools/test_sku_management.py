#!/usr/bin/env python3
"""
Test script for SKU ID management command functionality
"""

import os
import sys
import re

def test_sku_id_management():
    """Test the SKU ID management functionality"""
    print("Testing SKU ID Management Command Functionality")
    print("=" * 50)
    
    # Test 1: Check current SKU ID in monetization.py
    print("1. Checking current SKU ID in monetization.py...")
    try:
        with open('utils/monetization.py', 'r') as f:
            content = f.read()
            sku_match = re.search(r'license_sku_id\s*=\s*[\'\"](.*?)[\'\"]', content)
            if sku_match:
                current_sku = sku_match.group(1)
                print(f"   Current SKU ID: {current_sku}")
            else:
                print("   No SKU ID found in monetization.py")
    except Exception as e:
        print(f"   Error reading monetization.py: {e}")
    
    # Test 2: Check if SKU ID is used in entitlement validation
    print("\n2. Checking SKU ID usage in entitlement validation...")
    try:
        with open('utils/monetization.py', 'r') as f:
            content = f.read()
            if 'entitlement.sku_id' in content:
                print("   ✓ SKU ID validation found in entitlement handling")
            else:
                print("   ✗ No SKU ID validation found")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 3: Verify the change_sku_id command exists in bot.py
    print("\n3. Checking if change_sku_id command exists in bot.py...")
    try:
        with open('bot.py', 'r') as f:
            content = f.read()
            if 'change_sku_id' in content:
                print("   ✓ change_sku_id command found in bot.py")
                # Count how many times it appears
                count = content.count('change_sku_id')
                print(f"   Command appears {count} times in the file")
            else:
                print("   ✗ change_sku_id command not found")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 4: Check command parameters and validation
    print("\n4. Checking command parameters and validation...")
    try:
        with open('bot.py', 'r') as f:
            content = f.read()
            if 'new_sku_id: str' in content:
                print("   ✓ Command parameter validation found")
            if 'int(new_sku_id)' in content:
                print("   ✓ SKU ID format validation found")
            if 'is_bot_manager' in content and 'change_sku_id' in content:
                print("   ✓ Bot manager permission check found")
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 5: Check file update functionality
    print("\n5. Checking file update functionality...")
    try:
        with open('bot.py', 'r') as f:
            content = f.read()
            if 'config_files_updated' in content:
                print("   ✓ File update tracking found")
            if 'utils/monetization.py' in content:
                print("   ✓ Monetization file update found")
    except Exception as e:
        print(f"   Error: {e}")
    
    print("\n" + "=" * 50)
    print("SKU ID Management Test Complete")

if __name__ == "__main__":
    test_sku_id_management()