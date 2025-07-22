#!/usr/bin/env python3
"""
Quick test for server banner and GIF animation integration
"""

import asyncio
from utils.lootbox_system import LootboxSystem
import discord
import os

class MockBot:
    def __init__(self):
        self.guilds = []

async def test_banner_gif_integration():
    """Test banner and GIF integration with existing lootbox"""
    print("Testing server banner and GIF integration...")
    
    # Create mock bot
    bot = MockBot()
    
    # Initialize lootbox system
    lootbox_system = LootboxSystem(bot)
    
    # Test with existing lootbox
    try:
        # Get existing lootbox
        guild_id = 872042429472178208
        lootbox_config = await lootbox_system.get_lootbox_config(guild_id, "Test Lootbox")
        
        if not lootbox_config:
            print("No existing lootbox found, creating one...")
            lootbox_id = await lootbox_system.create_lootbox(
                guild_id=guild_id,
                name="Quick Test Box",
                description="Quick test for banner and GIF",
                creator_id=1361945247331913850,
                cost_currency="fake_btc",
                cost_amount=0.001
            )
            
            # Add prize
            await lootbox_system.add_prize(
                lootbox_id=lootbox_id,
                name="Banner Test Prize",
                description="Testing banner integration",
                rarity="rare",
                prize_type="currency",
                prize_value={"amount": 100, "currency": "fake_btc"}
            )
            
            lootbox_config = await lootbox_system.get_lootbox_config_by_id(lootbox_id)
        
        # Get prizes
        prizes = await lootbox_system.get_lootbox_prizes(lootbox_config['id'])
        if not prizes:
            print("No prizes found")
            return
        
        print(f"Testing with lootbox: {lootbox_config['name']}")
        print(f"Prize count: {len(prizes)}")
        
        # Test animation generation
        animation_frames, winner_gif = await lootbox_system.generate_spinning_animation(
            guild_id=guild_id,
            lootbox_config=lootbox_config,
            final_prize=prizes[0],
            prizes=prizes
        )
        
        print(f"Generated {len(animation_frames)} frames")
        print(f"Winner GIF size: {len(winner_gif)} bytes")
        
        # Save GIF
        with open("banner_test.gif", "wb") as f:
            f.write(winner_gif)
        
        print("Test completed successfully!")
        print("- Animation frames generated")
        print("- Winner GIF with banner background created")
        print("- GIF saved as banner_test.gif")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_banner_gif_integration())