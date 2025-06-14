#!/usr/bin/env python3
"""
Direct test of monetization system components
"""

import os
import sys
import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add utils to path
sys.path.append('utils')

from monetization import monetization_system

def test_license_generation():
    """Test license code generation"""
    print("Testing license code generation...")
    
    # Generate multiple license codes
    for i in range(5):
        license_code = monetization_system.generate_license_code()
        print(f"Generated license {i+1}: {license_code}")
        
        # Verify format
        if license_code.startswith("CARTEL-") and len(license_code) == 22:
            print(f"✓ License {license_code} format is correct")
        else:
            print(f"✗ License {license_code} format is incorrect")

def test_transaction_id_generation():
    """Test transaction ID generation"""
    print("\nTesting transaction ID generation...")
    
    # Generate multiple transaction IDs
    for i in range(3):
        transaction_id = monetization_system.generate_transaction_id()
        print(f"Generated transaction ID {i+1}: {transaction_id}")
        
        # Verify format (should be UUID-like)
        if len(transaction_id) >= 32:
            print(f"✓ Transaction ID {transaction_id} format is correct")
        else:
            print(f"✗ Transaction ID {transaction_id} format is incorrect")

def test_database_operations():
    """Test database operations"""
    print("\nTesting database operations...")
    
    try:
        # Test storing a purchase record
        test_entitlement_id = "test_entitlement_12345"
        test_user_id = 272659147974148096  # Bot owner ID
        test_license_code = monetization_system.generate_license_code()
        test_sku_id = "1383301263688601702"
        test_transaction_id = monetization_system.generate_transaction_id()
        
        print(f"Storing test purchase record...")
        print(f"- Entitlement ID: {test_entitlement_id}")
        print(f"- User ID: {test_user_id}")
        print(f"- License Code: {test_license_code}")
        print(f"- SKU ID: {test_sku_id}")
        print(f"- Transaction ID: {test_transaction_id}")
        
        success = monetization_system.store_purchase_record(
            test_entitlement_id,
            test_user_id,
            test_license_code,
            test_sku_id,
            test_transaction_id
        )
        
        if success:
            print("✓ Purchase record stored successfully")
            
            # Test searching by transaction ID
            print(f"\nSearching by transaction ID: {test_transaction_id}")
            result = monetization_system.search_by_transaction_id(test_transaction_id)
            if result:
                print(f"✓ Found record: {result}")
            else:
                print("✗ No record found by transaction ID")
            
            # Test searching by license code
            print(f"\nSearching by license code: {test_license_code}")
            result = monetization_system.search_by_license_code(test_license_code)
            if result:
                print(f"✓ Found record: {result}")
            else:
                print("✗ No record found by license code")
                
        else:
            print("✗ Failed to store purchase record")
            
    except Exception as e:
        print(f"✗ Database operation failed: {e}")
        import traceback
        traceback.print_exc()

def test_guild_configuration():
    """Test guild configuration lookup"""
    print("\nTesting guild configuration...")
    
    try:
        import psycopg2
        
        database_url = os.getenv('DATABASE_URL')
        
        with psycopg2.connect(database_url) as conn:
            with conn.cursor() as cursor:
                # Check guild configurations
                cursor.execute('SELECT guild_id, lifecycle_channel_id FROM guild_config WHERE lifecycle_channel_id IS NOT NULL')
                configs = cursor.fetchall()
                
                print(f"Found {len(configs)} guild configurations with lifecycle channels:")
                for guild_id, channel_id in configs:
                    print(f"- Guild {guild_id}: Channel {channel_id}")
                
                if not configs:
                    print("No lifecycle channels configured - notifications won't be sent")
                    
    except Exception as e:
        print(f"✗ Guild configuration check failed: {e}")

if __name__ == "__main__":
    print("=== Monetization System Test Suite ===")
    
    test_license_generation()
    test_transaction_id_generation() 
    test_database_operations()
    test_guild_configuration()
    
    print("\n=== Test Suite Complete ===")