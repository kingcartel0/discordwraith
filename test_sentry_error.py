#!/usr/bin/env python3
"""Test script to verify Sentry error monitoring integration"""

import os
import sys
sys.path.append('.')

from utils.sentry_integration import initialize_sentry, capture_bot_error

def test_sentry_error():
    """Test Sentry error reporting with intentional division by zero"""
    print("Initializing Sentry...")
    sentry_initialized = initialize_sentry()
    
    if sentry_initialized:
        print("Sentry initialized successfully. Testing error reporting...")
        
        try:
            # Intentional division by zero to test Sentry
            division_by_zero = 1 / 0
        except Exception as e:
            print(f"Caught error: {e}")
            capture_bot_error(e, {"component": "sentry_test", "test_type": "division_by_zero"})
            print("Error sent to Sentry successfully!")
            return True
    else:
        print("Sentry initialization failed")
        return False

if __name__ == "__main__":
    test_sentry_error()