
#!/usr/bin/env python3
"""
Add maximum CARTEL Dollars balance for testing user 1390661822658379787
"""

import sys
import os
sys.path.append('.')

from utils.fake_currency_system import fake_currency_system

def add_max_test_balance():
    """Add maximum test balance to user 1390661822658379787"""
    
    user_id = 1390661822658379787
    guild_id = 872042429472178208  # CARTEL guild ID from the logs
    test_amount = 1000000.0  # 1 million CARTEL Dollars for testing
    
    print(f"🎰 Adding {test_amount} CARTEL Dollars to user {user_id} for testing...")
    
    try:
        # Get current balance
        current_balance = fake_currency_system.get_balance(user_id, guild_id)
        print(f"📊 Current balance: {current_balance} CARTEL Dollars")
        
        # Add massive test amount
        success = fake_currency_system.add_balance(
            user_id=user_id,
            guild_id=guild_id,
            currency='currency',  # Unified currency system
            amount=test_amount,
            description="Testing balance - maximum CARTEL Dollars added"
        )
        
        if success:
            new_balance = fake_currency_system.get_balance(user_id, guild_id)
            print(f"✅ Success! Added {test_amount} CARTEL Dollars")
            print(f"💰 New balance: {new_balance} CARTEL Dollars")
            print(f"📈 Total increase: {new_balance - current_balance} CARTEL Dollars")
            
            # Display currency info
            currency_name = fake_currency_system.get_currency_display_name()
            currency_symbol = fake_currency_system.get_currency_symbol()
            print(f"💎 Currency: {currency_name} ({currency_symbol})")
            
        else:
            print("❌ Failed to add test balance")
            
    except Exception as e:
        print(f"💥 Error adding test balance: {e}")

if __name__ == "__main__":
    add_max_test_balance()
