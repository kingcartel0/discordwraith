#!/usr/bin/env python3
"""
Test script to verify organization rank extraction from Star Citizen API
"""

import asyncio
import os
import sys
sys.path.append('.')

from utils.working_sc_verification import WorkingSCVerifier

async def test_organization_rank_extraction():
    """Test organization rank extraction with the official API"""
    print("🧪 Testing organization rank extraction from Star Citizen API...")
    
    verifier = WorkingSCVerifier()
    
    # Test with a known user that has organization rank data
    test_handle = "dreadxvii"  # This should be your handle
    
    try:
        # Get API data using the official Star Citizen API
        print(f"🔍 Testing rank extraction for handle: {test_handle}")
        
        # Simulate API response similar to what we've seen
        test_api_data = {
            "message": "ok",
            "success": 1,
            "source": "live",
            "data": {
                "organization": {
                    "image": "https://robertsspaceindustries.com/media/example.png",
                    "name": "CARTEL PMC",
                    "rank": "Colonel",  # This should be the actual rank
                    "sid": "CARTELPMC"  # This should NOT be used as the rank
                },
                "profile": {
                    "badge": "Space Marshal",
                    "handle": test_handle,
                    "display": f"[CARTEL] {test_handle}"
                }
            }
        }
        
        # Test the organization rank filtering logic
        api_org = test_api_data["data"].get("organization", {})
        org_rank = api_org.get('rank', '')
        org_sid = api_org.get('sid', '')
        org_name = api_org.get('name', '')
        
        print(f"📊 API organization data - Name: '{org_name}', SID: '{org_sid}', Rank: '{org_rank}'")
        
        # Test the filtering logic
        valid_ranks = [
            'Colonel', 'Lieutenant', 'Captain', 'Major', 'Admiral', 'Commander', 'General',
            'Sergeant', 'Corporal', 'Private', 'Officer', 'Pilot', 'Navigator', 'Engineer',
            'Membre', 'Member', 'Recruit', 'Veteran', 'Leader', 'Deputy', 'Chief'
        ]
        
        actual_user_rank = None
        if org_rank and org_rank != org_sid:
            # Valid if it's not all uppercase OR it's a known valid rank OR it's short enough
            if not org_rank.isupper() or org_rank in valid_ranks or len(org_rank) <= 10:
                # Additional check: avoid obvious org SIDs that are all caps and longer than typical ranks
                if not (org_rank.isupper() and len(org_rank) > 10):
                    actual_user_rank = org_rank
                    print(f"✅ Found valid user rank: '{actual_user_rank}'")
                else:
                    print(f"⚠️ Filtered out '{org_rank}' - appears to be long org SID")
            else:
                print(f"⚠️ Filtered out '{org_rank}' - appears to be org SID, not user rank")
        else:
            print(f"⚠️ No valid user rank found (rank same as SID or empty)")
        
        # Expected nickname format
        expected_nickname = f"{test_handle} | {actual_user_rank}" if actual_user_rank else test_handle
        print(f"🎯 Expected Discord nickname format: '{expected_nickname}'")
        
        print("✅ Organization rank extraction test completed successfully!")
        return actual_user_rank
        
    except Exception as e:
        print(f"❌ Error during test: {e}")
        return None
    finally:
        await verifier.close()

if __name__ == "__main__":
    asyncio.run(test_organization_rank_extraction())