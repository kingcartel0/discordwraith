#!/usr/bin/env python3

import asyncio
import sys
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
from utils.lootbox_views import LootboxOpenView
import discord
from discord.ext import commands

async def test_winner_display():
    """Test the winner display functionality"""
    
    # Initialize the lootbox system
    lootbox_system = LootboxSystem()
    
    # Get a test lootbox
    guild_id = 872042429472178208
    lootboxes = lootbox_system.get_guild_lootboxes(guild_id)
    
    if not lootboxes:
        print("No lootboxes found for testing")
        return
    
    test_lootbox = lootboxes[0]
    print(f"Testing with lootbox: {test_lootbox['name']}")
    print(f"Lootbox config: {test_lootbox}")
    
    # Test the opening functionality
    user_id = 1361945247331913850  # Bot manager ID
    
    print("\n=== Testing Lootbox Opening ===")
    
    # Open the lootbox
    result = lootbox_system.open_lootbox(user_id, guild_id, test_lootbox['id'])
    
    if result:
        print(f"✅ Lootbox opened successfully!")
        print(f"Prize: {result['prize']['name']}")
        print(f"Rarity: {result['prize']['rarity']}")
        print(f"Prize Type: {result['prize']['prize_type']}")
        print(f"Description: {result['prize']['description']}")
        print(f"Animation GIF size: {len(result['animation_gif'])/1024/1024:.1f}MB")
        print(f"Cost paid: {result['cost_paid']}")
        print(f"Remaining opens: {result['remaining_opens']}")
        
        # Check if the result has all required fields for winner display
        required_fields = ['lootbox_name', 'prize', 'animation_gif', 'cost_paid', 'currency', 'remaining_opens']
        missing_fields = [field for field in required_fields if field not in result]
        
        if missing_fields:
            print(f"❌ Missing fields: {missing_fields}")
        else:
            print(f"✅ All required fields present for winner display")
            
        # Check prize structure
        prize = result['prize']
        prize_fields = ['name', 'description', 'rarity', 'prize_type', 'prize_value']
        missing_prize_fields = [field for field in prize_fields if field not in prize]
        
        if missing_prize_fields:
            print(f"❌ Missing prize fields: {missing_prize_fields}")
        else:
            print(f"✅ All prize fields present")
            
        print(f"\n=== Winner Display Test ===")
        print(f"🏆 WINNER: {result['prize']['name']}")
        print(f"🎯 Rarity: {result['prize']['rarity']}")
        print(f"📝 Description: {result['prize']['description']}")
        print(f"💰 Value: {result['prize']['prize_value']}")
        print(f"💸 Cost: {result['cost_paid']} {result['currency']}")
        print(f"📊 Remaining: {result['remaining_opens']} opens")
        
    else:
        print("❌ Failed to open lootbox")

if __name__ == "__main__":
    asyncio.run(test_winner_display())