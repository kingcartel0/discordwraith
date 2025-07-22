#!/usr/bin/env python3
"""
Quick script to generate AI artwork for lootbox testing
"""

import asyncio
import os
from utils.comprehensive_ai_artwork import ComprehensiveAIArtwork

async def generate_test_artwork():
    """Generate AI artwork for common prize types"""
    
    # Initialize the AI artwork system
    ai_artwork = ComprehensiveAIArtwork()
    
    # Test prizes to generate artwork for
    test_prizes = [
        {
            'id': 1,
            'name': 'Bitcoin Bonus',
            'description': 'Extra cryptocurrency',
            'prize_type': 'currency',
            'rarity': 'rare'
        },
        {
            'id': 2,
            'name': 'Premium Role',
            'description': 'VIP access',
            'prize_type': 'role',
            'rarity': 'epic'
        },
        {
            'id': 3,
            'name': 'Mystery Box',
            'description': 'Random reward',
            'prize_type': 'item',
            'rarity': 'common'
        }
    ]
    
    print("Generating AI artwork for test prizes...")
    
    for prize in test_prizes:
        try:
            print(f"Generating artwork for: {prize['name']}")
            
            # Generate artwork using the comprehensive system
            artwork = await ai_artwork.generate_artwork_for_prize(
                prize, 
                guild_id=872042429472178208,  # Test guild ID
                lootbox_id=1,
                force_regenerate=True
            )
            
            if artwork:
                print(f"✓ Successfully generated artwork for {prize['name']}")
            else:
                print(f"✗ Failed to generate artwork for {prize['name']}")
                
        except Exception as e:
            print(f"Error generating artwork for {prize['name']}: {e}")
    
    print("Test artwork generation completed!")

if __name__ == "__main__":
    asyncio.run(generate_test_artwork())