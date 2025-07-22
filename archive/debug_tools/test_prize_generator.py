import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.prize_generator import PrizeGenerator

class MockBot:
    def __init__(self):
        self.config = None

async def test_prize_generator():
    """Test the prize generator system"""
    
    # Create mock bot
    bot = MockBot()
    
    # Create prize generator
    generator = PrizeGenerator(bot)
    
    print("=== PRIZE GENERATOR TEST ===")
    print(f"Available games: {generator.get_all_games()}")
    print()
    
    # Test each game
    for game in generator.get_all_games():
        print(f"🎮 {game.title()}:")
        print(f"  Prize types: {generator.get_prize_types_for_game(game)}")
        
        # Test each rarity
        for rarity in ['common', 'uncommon', 'rare', 'epic', 'legendary', 'mythic']:
            prize = generator.get_random_prize(game, rarity)
            if prize:
                print(f"  {rarity.title()}: {prize['name']} ({prize['type']})")
        print()
    
    # Test image generation
    print("Testing image generation...")
    try:
        image_data = await generator.generate_prize_image(
            "Test Prize",
            "weapon_skin",
            "A beautiful test prize for demonstration",
            "legendary"
        )
        if image_data:
            print("✅ Image generation successful!")
            print(f"Generated image size: {len(image_data)} bytes")
        else:
            print("❌ Image generation failed")
    except Exception as e:
        print(f"❌ Image generation error: {e}")
    
    # Test rarity colors
    print("\n=== RARITY COLOR SCHEMES ===")
    for rarity, colors in generator.rarity_colors.items():
        print(f"{rarity.title()}: {colors}")
    
    print("\n=== TEST COMPLETE ===")

if __name__ == "__main__":
    asyncio.run(test_prize_generator())