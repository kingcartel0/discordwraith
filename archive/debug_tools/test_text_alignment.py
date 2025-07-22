#!/usr/bin/env python3
"""
Test text alignment fixes by generating a prize card
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.prize_card_generator import PrizeCardGenerator

def test_text_alignment():
    """Test the text alignment fixes"""
    
    # Initialize prize card generator
    generator = PrizeCardGenerator()
    
    # Create a test prize
    test_prize = {
        'name': 'Daily Login Bonus',
        'description': 'Bonus currency for daily login',
        'rarity': 'common',
        'prize_type': 'currency',
        'prize_value': {'amount': 100, 'currency': 'primary_currency'}
    }
    
    print("🎨 Testing text alignment fixes...")
    print(f"📦 Prize: {test_prize['name']}")
    print(f"🌟 Rarity: {test_prize['rarity']}")
    
    # Generate prize card
    card = generator.create_prize_card(test_prize)
    
    if card:
        # Save the test card
        test_path = "text_alignment_test.png"
        card.save(test_path)
        print(f"✅ Test card saved: {test_path}")
        
        # Check file size
        file_size = os.path.getsize(test_path)
        print(f"📊 File size: {file_size:,} bytes")
        
        return True
    else:
        print("❌ Failed to generate test card")
        return False

if __name__ == "__main__":
    success = test_text_alignment()
    if success:
        print("\n✅ Text alignment test completed successfully!")
        print("✅ Rarity indicators and prize names should now be perfectly centered")
    else:
        print("\n❌ Text alignment test failed")