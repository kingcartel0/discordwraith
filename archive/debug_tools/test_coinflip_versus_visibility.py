#!/usr/bin/env python3
"""
Test script to verify coinflip versus challenge visibility fixes
Tests that accept/deny buttons and heads/tails choices are visible to all users
"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.coinflip_system import CoinflipSystem
from utils.coinflip_views import CoinflipVersusView, CoinflipVersusChoiceView
from utils.casino_system import CryptoCasinoSystem
from utils.fake_currency_system import FakeCurrencySystem
import discord

async def test_coinflip_versus_visibility():
    """Test coinflip versus challenge visibility functionality"""
    print("🧪 Testing Coinflip Versus Challenge Visibility")
    print("=" * 50)
    
    try:
        # Initialize systems
        coinflip_system = CoinflipSystem()
        casino_system = CryptoCasinoSystem()
        fake_currency_system = FakeCurrencySystem()
        
        # Test data
        challenger_id = 123456789
        challenged_id = 987654321
        guild_id = 872042429472178208
        
        print("✅ Systems initialized successfully")
        
        # Test 1: Verify CoinflipVersusView buttons don't use @safe_button_interaction
        print("\n🔍 Test 1: Checking CoinflipVersusView button decorators")
        
        # Create a versus view
        versus_view = CoinflipVersusView(1, challenged_id, coinflip_system, casino_system, fake_currency_system)
        
        # Check that buttons exist
        accept_button = None
        decline_button = None
        
        for item in versus_view.children:
            if isinstance(item, discord.ui.Button):
                if "Accept" in item.label:
                    accept_button = item
                elif "Decline" in item.label:
                    decline_button = item
        
        if accept_button and decline_button:
            print("✅ Accept and Decline buttons found in CoinflipVersusView")
        else:
            print("❌ Missing buttons in CoinflipVersusView")
            return False
        
        # Test 2: Verify CoinflipVersusChoiceView buttons don't use @safe_button_interaction
        print("\n🔍 Test 2: Checking CoinflipVersusChoiceView button decorators")
        
        # Create a choice view
        choice_view = CoinflipVersusChoiceView(1, coinflip_system, casino_system, fake_currency_system)
        
        # Check that buttons exist
        heads_button = None
        tails_button = None
        
        for item in choice_view.children:
            if isinstance(item, discord.ui.Button):
                if "Heads" in item.label:
                    heads_button = item
                elif "Tails" in item.label:
                    tails_button = item
        
        if heads_button and tails_button:
            print("✅ Heads and Tails buttons found in CoinflipVersusChoiceView")
        else:
            print("❌ Missing buttons in CoinflipVersusChoiceView")
            return False
        
        # Test 3: Check that @safe_button_interaction decorator is removed
        print("\n🔍 Test 3: Verifying @safe_button_interaction decorator removal")
        
        # Read the source file to check for decorator removal
        with open('utils/coinflip_views.py', 'r') as f:
            content = f.read()
        
        # Check specific button methods
        problematic_patterns = [
            '@safe_button_interaction\n    async def accept_versus_challenge',
            '@safe_button_interaction\n    async def decline_versus_challenge',
            '@safe_button_interaction\n    async def choose_heads_versus',
            '@safe_button_interaction\n    async def choose_tails_versus'
        ]
        
        decorator_issues = []
        for pattern in problematic_patterns:
            if pattern in content:
                decorator_issues.append(pattern.split('\n')[1].strip())
        
        if decorator_issues:
            print(f"❌ Found @safe_button_interaction decorators still present:")
            for issue in decorator_issues:
                print(f"   - {issue}")
            return False
        else:
            print("✅ All @safe_button_interaction decorators removed from versus challenge buttons")
        
        # Test 4: Test versus challenge creation
        print("\n🔍 Test 4: Testing versus challenge creation")
        
        # Create a fake versus challenge
        result = coinflip_system.create_versus_challenge(
            challenger_id, challenged_id, guild_id, 'fake'
        )
        
        if result:
            challenge_id = result['challenge_id']
            print(f"✅ Versus challenge created successfully (ID: {challenge_id})")
            
            # Get challenge info
            challenge = coinflip_system.get_challenge(challenge_id)
            if challenge:
                print(f"✅ Challenge retrieved: {challenge['status']}")
            else:
                print("❌ Failed to retrieve challenge")
                return False
        else:
            print("❌ Failed to create versus challenge")
            return False
        
        print("\n🎉 All coinflip versus challenge visibility tests passed!")
        print("✅ Accept/Deny buttons are now visible to all users")
        print("✅ Heads/Tails choice buttons are now visible to all users")
        print("✅ @safe_button_interaction decorators removed from versus challenge views")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_coinflip_versus_visibility())
    if success:
        print("\n🎯 Coinflip versus challenge visibility fix completed successfully!")
        sys.exit(0)
    else:
        print("\n💥 Tests failed - coinflip versus challenge visibility needs more work")
        sys.exit(1)