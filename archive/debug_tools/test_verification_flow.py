#!/usr/bin/env python3
"""
Comprehensive RSI verification flow diagnostic
"""

import asyncio
import logging
from utils.sc_verifier import StarCitizenVerifier

# Set up detailed logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_verification_flow():
    """Test the complete verification flow with detailed diagnostics"""
    print("=== RSI VERIFICATION DIAGNOSTIC ===")
    
    verifier = StarCitizenVerifier()
    
    # Test 1: Organization lookup
    print("\n1. Testing organization lookup...")
    try:
        org_sid = await verifier._get_organization_sid("CARTEL")
        if org_sid:
            print(f"✅ Organization SID found: {org_sid}")
        else:
            print("❌ Organization SID not found")
            return
    except Exception as e:
        print(f"❌ Organization lookup failed: {e}")
        return
    
    # Test 2: Profile URL generation
    print("\n2. Testing profile URL generation...")
    try:
        test_handle = "TestUser"
        profile_url = await verifier.get_citizen_profile_url(test_handle)
        print(f"✅ Profile URL generated: {profile_url}")
    except Exception as e:
        print(f"❌ Profile URL generation failed: {e}")
    
    # Test 3: Biography checking (simulated)
    print("\n3. Testing biography verification...")
    try:
        test_code = "CARTEL-1234567890"
        # This will fail for non-existent user but shows the process
        bio_result = await verifier.check_profile_biography(test_handle, test_code)
        print(f"Biography check result: {bio_result}")
    except Exception as e:
        print(f"Biography check error (expected for test user): {e}")
    
    # Test 4: Membership verification
    print("\n4. Testing membership verification...")
    try:
        membership_result = await verifier.verify_membership(test_handle, "CARTEL")
        print(f"Membership verification result: {membership_result}")
    except Exception as e:
        print(f"❌ Membership verification failed: {e}")
    
    # Test 5: Error handling scenarios
    print("\n5. Testing error scenarios...")
    
    # Test with empty handle
    try:
        empty_result = await verifier.verify_membership("", "CARTEL")
        print(f"Empty handle result: {empty_result}")
    except Exception as e:
        print(f"Empty handle error: {e}")
    
    # Test with invalid organization
    try:
        invalid_org_result = await verifier.verify_membership(test_handle, "NONEXISTENT")
        print(f"Invalid org result: {invalid_org_result}")
    except Exception as e:
        print(f"Invalid org error: {e}")
    
    print("\n=== DIAGNOSTIC COMPLETE ===")
    print("\nCommon RSI sync failures:")
    print("1. Handle not found in organization")
    print("2. Profile privacy settings blocking access")
    print("3. Verification code not properly added to profile")
    print("4. Network connectivity issues")
    print("5. RSI website temporary unavailability")

if __name__ == "__main__":
    asyncio.run(test_verification_flow())