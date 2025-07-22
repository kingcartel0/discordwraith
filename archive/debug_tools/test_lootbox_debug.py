#!/usr/bin/env python3
import asyncio
import sys
sys.path.append('.')

from utils.lootbox_system import LootboxSystem
import sqlite3

async def test_lootbox_system():
    """Test the lootbox system to identify winner screen issues"""
    print("Testing lootbox system...")
    
    # Create a mock bot object
    class MockBot:
        def __init__(self):
            self.guilds = []
    
    bot = MockBot()
    lootbox = LootboxSystem(bot)
    
    # Check if any lootboxes exist
    try:
        conn = sqlite3.connect('lootbox_system.db')
        cursor = conn.cursor()
        cursor.execute('SELECT id, name, description FROM lootbox_configs LIMIT 5')
        results = cursor.fetchall()
        print(f"Available lootboxes: {len(results)}")
        
        if results:
            for row in results:
                print(f"ID: {row[0]}, Name: {row[1]}, Description: {row[2]}")
            
            # Test opening the first lootbox
            lootbox_id = results[0][0]
            print(f"\nTesting lootbox ID: {lootbox_id}")
            
            try:
                # Mock user and guild IDs
                user_id = 123456789
                guild_id = 987654321
                
                result = await lootbox.open_lootbox(user_id, guild_id, lootbox_id)
                print(f"Lootbox opened successfully!")
                print(f"Prize: {result['prize']['name']}")
                print(f"Animation GIF size: {len(result['animation_gif'])} bytes")
                
                # Save the animation GIF for inspection
                with open("test_lootbox_animation.gif", "wb") as f:
                    f.write(result['animation_gif'])
                print("Saved animation to test_lootbox_animation.gif")
                
            except Exception as e:
                print(f"Error opening lootbox: {e}")
                import traceback
                traceback.print_exc()
        else:
            print("No lootboxes found in database")
            
        conn.close()
            
    except Exception as e:
        print(f"Error accessing database: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_lootbox_system())