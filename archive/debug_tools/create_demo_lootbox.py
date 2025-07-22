#!/usr/bin/env python3
"""
Demo script to create a test lootbox case for Discord demonstration
"""

import sqlite3
import json
from datetime import datetime

def create_demo_lootbox():
    """Create a demonstration lootbox with premium prizes"""
    
    # Connect to lootbox database
    conn = sqlite3.connect('lootbox_system.db')
    cursor = conn.cursor()
    
    # Demo guild ID (your test server)
    guild_id = 872042429472178208
    creator_id = 1361945247331913850  # Bot manager ID
    
    # Create "Premium CARTEL Case" lootbox
    cursor.execute('''
        INSERT OR REPLACE INTO lootbox_configs 
        (guild_id, name, description, cost_currency, cost_amount, max_daily_opens, 
         custom_image_url, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        guild_id,
        "Premium CARTEL Case",
        "🎰 Exclusive high-value rewards with CS:GO-style animations",
        "fake_btc",
        0.001,
        10,
        "https://cartel.b-cdn.net/audio/C1-removebg-preview.png",
        creator_id
    ))
    
    lootbox_id = cursor.lastrowid
    print(f"✅ Created lootbox: Premium CARTEL Case (ID: {lootbox_id})")
    
    # Premium prizes with authentic gambling rarities
    prizes = [
        {
            "name": "Small Coin Reward",
            "description": "+50 CARTEL Coins",
            "rarity": "common",
            "prize_type": "currency",
            "prize_value": json.dumps({"currency": "fake_btc", "amount": 0.00005}),
            "weight": 60.0
        },
        {
            "name": "Medium Coin Reward",
            "description": "+200 CARTEL Coins",
            "rarity": "uncommon", 
            "prize_type": "currency",
            "prize_value": json.dumps({"currency": "fake_btc", "amount": 0.0002}),
            "weight": 25.0
        },
        {
            "name": "Large Coin Reward",
            "description": "+500 CARTEL Coins",
            "rarity": "rare",
            "prize_type": "currency",
            "prize_value": json.dumps({"currency": "fake_btc", "amount": 0.0005}),
            "weight": 10.0
        },
        {
            "name": "VIP Access Role",
            "description": "Exclusive VIP Discord Role",
            "rarity": "epic",
            "prize_type": "role",
            "prize_value": json.dumps({"role_name": "VIP Member"}),
            "weight": 4.0
        },
        {
            "name": "Bitcoin Jackpot",
            "description": "+0.01 BTC Bonus",
            "rarity": "legendary",
            "prize_type": "currency",
            "prize_value": json.dumps({"currency": "fake_btc", "amount": 0.01}),
            "weight": 0.9
        },
        {
            "name": "MEGA PRIZE",
            "description": "+0.1 BTC + Admin Role",
            "rarity": "mythic",
            "prize_type": "currency",
            "prize_value": json.dumps({"currency": "fake_btc", "amount": 0.1, "bonus_role": "Elite Member"}),
            "weight": 0.1
        }
    ]
    
    # Insert prizes
    for prize in prizes:
        cursor.execute('''
            INSERT INTO lootbox_prizes 
            (lootbox_id, name, description, rarity, prize_type, prize_value, weight)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            lootbox_id,
            prize["name"],
            prize["description"],
            prize["rarity"],
            prize["prize_type"],
            prize["prize_value"],
            prize["weight"]
        ))
        
        print(f"  ✅ Added {prize['rarity'].upper()} prize: {prize['name']}")
    
    conn.commit()
    conn.close()
    
    print(f"\n🎰 DEMO LOOTBOX CREATED SUCCESSFULLY! 🎰")
    print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"📦 Name: Premium CARTEL Case")
    print(f"💰 Cost: 0.001 BTC per opening")
    print(f"🎯 Daily Limit: 10 openings per user")
    print(f"🎁 Prizes: 6 different rarities (Common → Mythic)")
    print(f"🎮 Usage: Type '/lootbox open' in Discord")
    print(f"🛠️  Management: Type '/lootbox manage' for admin controls")
    print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    return lootbox_id

if __name__ == "__main__":
    create_demo_lootbox()