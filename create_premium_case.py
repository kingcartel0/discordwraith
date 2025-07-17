#!/usr/bin/env python3
"""
Create Premium Case lootbox with high-value prizes and AI-generated artwork
"""

import os
import asyncio
import asyncpg
from datetime import datetime

# Database connection
DATABASE_URL = os.environ.get('DATABASE_URL')

async def create_premium_case():
    """Create the Premium Case lootbox with high-value prizes"""
    
    conn = await asyncpg.connect(DATABASE_URL)
    
    try:
        # Check if Premium Case already exists
        existing = await conn.fetchrow(
            "SELECT lootbox_id FROM lootbox_system WHERE name = 'Premium Case'"
        )
        
        if existing:
            print("Premium Case already exists! Skipping creation.")
            return
        
        # Create Premium Case lootbox
        lootbox_id = await conn.fetchval("""
            INSERT INTO lootbox_system (name, description, image_url, cost, currency, daily_limit, enabled)
            VALUES ($1, $2, $3, $4, $5, $6, $7)
            RETURNING lootbox_id
        """, 
        "Premium Case", 
        "Exclusive high-value rewards including Discord Nitro, gift cards, cryptocurrency, and premium server currency bonuses", 
        "https://i.ibb.co/gsSdmWb/C1-removebg-preview.png",  # Working thumbnail
        0.50,  # Cost: 0.50 currency
        "CARTEL Dollars",
        5,  # Daily limit: 5 opens
        True
        )
        
        print(f"Created Premium Case with ID: {lootbox_id}")
        
        # Define premium prizes with high values
        prizes = [
            # Common tier (40% chance)
            {
                "name": "Small Currency Bonus",
                "description": "A modest boost to your server currency balance",
                "rarity": "common",
                "type": "currency",
                "value": 5.00,
                "currency": "CARTEL Dollars",
                "icon": "💰"
            },
            {
                "name": "Daily Streak Bonus",
                "description": "Extra currency for maintaining your daily activity",
                "rarity": "common", 
                "type": "currency",
                "value": 7.50,
                "currency": "CARTEL Dollars",
                "icon": "🔥"
            },
            
            # Rare tier (25% chance)
            {
                "name": "Medium Currency Pack",
                "description": "A decent amount of server currency to spend",
                "rarity": "rare",
                "type": "currency", 
                "value": 15.00,
                "currency": "CARTEL Dollars",
                "icon": "💎"
            },
            {
                "name": "Steam Gift Card $10",
                "description": "Steam digital gift card worth $10 USD",
                "rarity": "rare",
                "type": "gift_card",
                "value": 10.00,
                "currency": "USD",
                "icon": "🎮"
            },
            
            # Epic tier (20% chance)
            {
                "name": "Discord Nitro Basic",
                "description": "1 month of Discord Nitro Basic subscription",
                "rarity": "epic",
                "type": "digital_service",
                "value": 2.99,
                "currency": "USD", 
                "icon": "💜"
            },
            {
                "name": "Large Currency Pack",
                "description": "A substantial amount of server currency",
                "rarity": "epic",
                "type": "currency",
                "value": 35.00,
                "currency": "CARTEL Dollars",
                "icon": "💸"
            },
            {
                "name": "Amazon Gift Card $15",
                "description": "Amazon digital gift card worth $15 USD",
                "rarity": "epic",
                "type": "gift_card",
                "value": 15.00,
                "currency": "USD",
                "icon": "📦"
            },
            
            # Legendary tier (10% chance)
            {
                "name": "Discord Nitro Premium",
                "description": "1 month of Discord Nitro Premium subscription", 
                "rarity": "legendary",
                "type": "digital_service",
                "value": 9.99,
                "currency": "USD",
                "icon": "👑"
            },
            {
                "name": "Steam Gift Card $25",
                "description": "Steam digital gift card worth $25 USD",
                "rarity": "legendary",
                "type": "gift_card",
                "value": 25.00,
                "currency": "USD",
                "icon": "🎮"
            },
            {
                "name": "Cryptocurrency Bonus",
                "description": "Small amount of popular cryptocurrency",
                "rarity": "legendary",
                "type": "cryptocurrency",
                "value": 0.0003,
                "currency": "BTC",
                "icon": "₿"
            },
            
            # Mythic tier (5% chance)
            {
                "name": "Amazon Gift Card $50",
                "description": "Amazon digital gift card worth $50 USD",
                "rarity": "mythic",
                "type": "gift_card",
                "value": 50.00,
                "currency": "USD",
                "icon": "🏆"
            },
            {
                "name": "Discord Nitro Premium (3 months)",
                "description": "3 months of Discord Nitro Premium subscription",
                "rarity": "mythic",
                "type": "digital_service",
                "value": 29.97,
                "currency": "USD",
                "icon": "👑"
            },
            {
                "name": "Ultimate Currency Jackpot",
                "description": "Massive server currency reward for the ultimate winner",
                "rarity": "mythic",
                "type": "currency",
                "value": 500.00,
                "currency": "CARTEL Dollars",
                "icon": "💯"
            }
        ]
        
        # Insert all prizes
        for prize in prizes:
            await conn.execute("""
                INSERT INTO lootbox_prizes (lootbox_id, name, description, rarity, type, value, currency, icon)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """, 
            lootbox_id,
            prize["name"],
            prize["description"], 
            prize["rarity"],
            prize["type"],
            prize["value"],
            prize["currency"],
            prize["icon"]
            )
        
        print(f"Added {len(prizes)} prizes to Premium Case")
        
        # Update lootbox odds for balanced gameplay
        await conn.execute("""
            UPDATE lootbox_system 
            SET odds = $1 
            WHERE lootbox_id = $2
        """, 
        {
            "common": 40,
            "rare": 25, 
            "epic": 20,
            "legendary": 10,
            "mythic": 5
        },
        lootbox_id
        )
        
        print("Premium Case created successfully!")
        print("Features:")
        print("- 13 premium prizes across 5 rarity tiers")
        print("- Real gift cards and Discord Nitro prizes")
        print("- Cryptocurrency rewards")
        print("- High-value server currency bonuses")
        print("- Balanced odds for exciting gameplay")
        print("- Daily limit of 5 opens per user")
        print("- Cost: 0.50 CARTEL Dollars per open")
        
    except Exception as e:
        print(f"Error creating Premium Case: {e}")
        raise
    finally:
        await conn.close()

if __name__ == "__main__":
    asyncio.run(create_premium_case())