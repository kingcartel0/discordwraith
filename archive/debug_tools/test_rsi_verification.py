#!/usr/bin/env python3
"""
Test script to diagnose RSI verification issues
"""

import asyncio
import requests
import logging
from utils.sc_verifier import StarCitizenVerifier

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_rsi_connection():
    """Test RSI website connectivity and verification system"""
    print("Testing RSI verification system...")
    
    # Test basic connectivity
    try:
        response = requests.get("https://robertsspaceindustries.com", timeout=10)
        print(f"RSI Connection Status: {response.status_code}")
        if response.status_code == 403:
            print("⚠️  RSI is blocking requests (403 Forbidden)")
        elif response.status_code == 200:
            print("✅ RSI connection successful")
    except Exception as e:
        print(f"❌ RSI connection failed: {e}")
    
    # Test verification system
    try:
        verifier = StarCitizenVerifier()
        
        # Test with a known organization
        print("\nTesting organization lookup...")
        org_sid = await verifier._get_organization_sid("CARTEL")
        if org_sid:
            print(f"✅ Found CARTEL organization SID: {org_sid}")
        else:
            print("❌ Could not find CARTEL organization")
            
        # Try alternative method
        print("\nTesting alternative verification method...")
        # Test with direct profile lookup
        test_handle = "TestHandle"
        result = await verifier.verify_membership(test_handle, "CARTEL")
        print(f"Verification result for {test_handle}: {result}")
        
    except Exception as e:
        print(f"❌ Verification system error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_rsi_connection())