#!/usr/bin/env python3
"""
Script to create a test lootbox for the user to open
"""
import sqlite3
import json
from datetime import datetime

def create_test_lootbox():
    """Create a test lootbox with sample prizes"""
    
    # Guild ID for the test server
    guild_id = 872042429472178208
    
    # Connect to lootbox database
    conn = sqlite3.connect('lootbox_system.db')
    cursor = conn.cursor()
    
    # Check if test lootbox already exists
    cursor.execute('SELECT id FROM lootbox_configs WHERE guild_id = ? AND name = ?', (guild_id, 'Test Lootbox'))
    existing = cursor.fetchone()
    
    if existing:
        print(f"Test lootbox already exists with ID: {existing[0]}")
        lootbox_id = existing[0]
    else:
        # Create test lootbox
        cursor.execute('''
            INSERT INTO lootbox_configs (guild_id, name, description, cost_currency, cost_amount, max_daily_opens, created_by)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            guild_id,
            'Test Lootbox',
            'A test lootbox for demo purposes with awesome prizes!',
            'fake_btc',
            0.001,
            10,
            1361945247331913850  # Bot manager ID
        ))
        lootbox_id = cursor.lastrowid
        print(f"Created test lootbox with ID: {lootbox_id}")
    
    # Clear existing prizes for this lootbox
    cursor.execute('DELETE FROM lootbox_prizes WHERE lootbox_id = ?', (lootbox_id,))
    
    # Add sample prizes with different rarities
    prizes = [
        # Common prizes (60% chance)
        ('Small Coin Bonus', 'Get some extra coins!', 'common', 'currency', json.dumps({'amount': 0.0001, 'currency': 'fake_btc'})),
        ('Basic Reward', 'A basic reward for participating', 'common', 'item', json.dumps({'name': 'Bronze Medal', 'description': 'A shiny bronze medal'})),
        ('Common Token', 'A common token prize', 'common', 'currency', json.dumps({'amount': 0.0002, 'currency': 'fake_btc'})),
        
        # Uncommon prizes (25% chance)
        ('Medium Coin Bonus', 'A decent coin bonus!', 'uncommon', 'currency', json.dumps({'amount': 0.0005, 'currency': 'fake_btc'})),
        ('Silver Medal', 'A silver medal for your efforts', 'uncommon', 'item', json.dumps({'name': 'Silver Medal', 'description': 'A beautiful silver medal'})),
        
        # Rare prizes (10% chance)
        ('Large Coin Bonus', 'A large coin bonus!', 'rare', 'currency', json.dumps({'amount': 0.001, 'currency': 'fake_btc'})),
        ('Gold Medal', 'A valuable gold medal', 'rare', 'item', json.dumps({'name': 'Gold Medal', 'description': 'A precious gold medal'})),
        
        # Epic prizes (4% chance)
        ('Epic Coin Jackpot', 'An epic coin jackpot!', 'epic', 'currency', json.dumps({'amount': 0.005, 'currency': 'fake_btc'})),
        ('Diamond Medal', 'A rare diamond medal', 'epic', 'item', json.dumps({'name': 'Diamond Medal', 'description': 'An extremely rare diamond medal'})),
        
        # Legendary prizes (0.9% chance)
        ('Legendary Jackpot', 'A legendary jackpot!', 'legendary', 'currency', json.dumps({'amount': 0.01, 'currency': 'fake_btc'})),
        
        # Mythic prizes (0.1% chance)
        ('Mythic Treasure', 'The ultimate mythic treasure!', 'mythic', 'currency', json.dumps({'amount': 0.05, 'currency': 'fake_btc'})),
        
        # Nothing prizes (to balance probabilities)
        ('Nothing', 'Better luck next time!', 'common', 'nothing', json.dumps({'message': 'Try again!'})),
    ]
    
    # Insert prizes
    for prize_name, description, rarity, prize_type, prize_value in prizes:
        cursor.execute('''
            INSERT INTO lootbox_prizes (lootbox_id, name, description, rarity, prize_type, prize_value)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (lootbox_id, prize_name, description, rarity, prize_type, prize_value))
    
    conn.commit()
    conn.close()
    
    print(f"Test lootbox '{lootbox_id}' created successfully with {len(prizes)} prizes!")
    print("You can now use the /lootbox open command to open the 'Test Lootbox'")
    print("Cost: 0.001 fake_btc, Daily limit: 10 opens")
    
    return lootbox_id

if __name__ == "__main__":
    create_test_lootbox()