#!/usr/bin/env python3
"""
Test military aircraft detection directly
"""

def test_military_detection(callsign):
    """Test if callsign would be detected as military"""
    callsign = callsign.strip().upper()
    
    # This is the exact logic from enhanced_military_tracker_clean.py
    authentic_military_patterns = {
        'RCH': True,      # REACH flights (verified authentic)
        'SPAR': True,     # Special Air Mission (verified)
        'SAM': True,      # Special Air Mission (must validate numbers)
        'AF1': True,      # Air Force One
        'AF2': True,      # Air Force Two
        'CNV': True,      # CONVOY flights (verified authentic like CNV4769)
        'C': True,        # Coast Guard callsigns (like C6592)
        'JANET': True,    # Janet flights (verified)
    }
    
    for pattern, is_verified in authentic_military_patterns.items():
        if pattern in callsign:  # Changed from startswith to contains for better matching
            if pattern == 'SAM':
                # Special validation for SAM - must be SAM + 2-3 digits (not SAMU medical)
                if callsign.startswith('SAM') and not callsign.startswith('SAMU'):
                    remaining = callsign[3:]
                    if remaining.isdigit() and 2 <= len(remaining) <= 3:
                        return True, f"SAM validation passed: {remaining}"
            elif pattern == 'SPAR':
                # SPAR (Special Air Mission) - SPAR + numbers
                if callsign.startswith('SPAR'):
                    remaining = callsign[4:]
                    if remaining.isdigit() and len(remaining) >= 2:
                        return True, f"SPAR validation passed: {remaining}"
            elif pattern == 'RCH' or pattern == 'REACH':
                # REACH aircraft - RCH or REACH + numbers
                if callsign.startswith(('RCH', 'REACH')):
                    return True, f"REACH validation passed"
            elif pattern == 'C':
                # Coast Guard validation - C + 4 digits
                if callsign.startswith('C') and len(callsign) == 5:
                    remaining = callsign[1:]
                    if remaining.isdigit() and len(remaining) == 4:
                        return True, f"Coast Guard validation passed: {remaining}"
            else:
                return True, f"Pattern {pattern} matched"
    
    return False, "No military pattern matched"

# Test known military aircraft (including with trailing spaces as found in APIs)
test_callsigns = [
    "SPAR430",
    "SPAR430 ",  # With trailing space as found in ADS-B
    "RCH350", 
    "RCH350  ",  # With trailing spaces
    "SAMU71",
    "SAMU80",
    "SAM123",
    "REACH123",
    "C6592",
    "JANET01"
]

print("=== Testing Military Aircraft Detection Logic ===")
for callsign in test_callsigns:
    is_military, reason = test_military_detection(callsign)
    print(f"{callsign}: {'✅ MILITARY' if is_military else '❌ NOT MILITARY'} - {reason}")