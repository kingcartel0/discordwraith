#!/usr/bin/env python3
"""
Apply custom rank up messages to the leaderboard system
Modify this file to change how rank up celebrations look and behave
"""

import discord
import psycopg2
import os
from datetime import datetime, timezone

# 🎨 EASY CUSTOMIZATION SECTION - MODIFY THESE VALUES!

# 1. CELEBRATION STYLES (choose one)
CELEBRATION_STYLE = "epic"  # Options: "default", "epic", "formal", "casual", "motivational"

# 2. CUSTOM RANK NAMES & EMOJIS (modify as desired)
CUSTOM_RANKS = {
    1: {"name": "🌱 Seedling", "emoji": "🌱"},
    2: {"name": "🌿 Sprout", "emoji": "🌿"}, 
    3: {"name": "🌳 Growing", "emoji": "🌳"},
    4: {"name": "🌟 Shining", "emoji": "🌟"},
    5: {"name": "🔥 Blazing", "emoji": "🔥"},
    6: {"name": "💎 Diamond", "emoji": "💎"},
    7: {"name": "👑 Royal", "emoji": "👑"},
    8: {"name": "🏆 Champion", "emoji": "🏆"},
    9: {"name": "🌌 Cosmic", "emoji": "🌌"},
    10: {"name": "⭐ Legendary", "emoji": "⭐"}
}

# 3. CELEBRATION MESSAGES (one for each rank)
CUSTOM_MESSAGES = {
    1: "Welcome to CARTEL! Your journey begins now! 🚀",
    2: "You're growing strong! Keep it up! 💪",
    3: "Your activity is really showing! Amazing! ✨",
    4: "You're shining bright in our community! 🌟",
    5: "Blazing through the ranks! Incredible! 🔥",
    6: "Diamond tier achieved! You're precious to us! 💎",
    7: "Royal status unlocked! You rule! 👑",
    8: "Champion level! You're absolutely incredible! 🏆",
    9: "Cosmic achievement! You're out of this world! 🌌",
    10: "LEGENDARY STATUS! You are the ultimate CARTEL member! ⭐"
}

# 4. CELEBRATION COLORS (hex colors for each rank)
CUSTOM_COLORS = {
    1: 0x90EE90,  # Light Green
    2: 0x32CD32,  # Lime Green
    3: 0x228B22,  # Forest Green
    4: 0xFFD700,  # Gold
    5: 0xFF4500,  # Orange Red
    6: 0x9400D3,  # Violet
    7: 0x4B0082,  # Indigo
    8: 0xFF1493,  # Deep Pink
    9: 0x8A2BE2,  # Blue Violet
    10: 0xDC143C  # Crimson
}

# 5. ACHIEVEMENT TYPES (what they accomplished)
ACHIEVEMENT_TYPES = {
    1: "First steps in CARTEL",
    2: "Active community member",
    3: "Dedicated participant",
    4: "Valuable contributor", 
    5: "Experienced member",
    6: "Elite community leader",
    7: "Royal CARTEL member",
    8: "Championship achievement",
    9: "Cosmic-level dedication",
    10: "Legendary CARTEL status"
}

# 6. ADDITIONAL SETTINGS
CELEBRATION_TITLES = {
    "default": "🎉 RANK UP CELEBRATION! 🎉",
    "epic": "🌟 EPIC ACHIEVEMENT UNLOCKED! 🌟", 
    "formal": "📈 Rank Advancement Notification",
    "casual": "🎊 You Leveled Up! 🎊",
    "motivational": "🚀 Another Milestone Conquered! 🚀"
}

def update_rank_system():
    """Update the database with custom rank configurations"""
    try:
        conn = psycopg2.connect(os.getenv('DATABASE_URL'))
        cur = conn.cursor()
        
        print("🎨 APPLYING CUSTOM RANK UP MESSAGES...")
        print("="*50)
        
        # Show what we're applying
        print(f"📋 Celebration Style: {CELEBRATION_STYLE}")
        print(f"🎨 Title: {CELEBRATION_TITLES[CELEBRATION_STYLE]}")
        
        print("\n🏆 Custom Rank System:")
        for rank, data in CUSTOM_RANKS.items():
            message = CUSTOM_MESSAGES.get(rank, "Great achievement!")
            color = f"#{CUSTOM_COLORS.get(rank, 0xFFD700):06x}"
            achievement = ACHIEVEMENT_TYPES.get(rank, "Rank achieved")
            
            print(f"  Rank {rank}: {data['emoji']} {data['name']}")
            print(f"    Color: {color}")
            print(f"    Message: {message}")
            print(f"    Achievement: {achievement}")
            print()
        
        # Create or update rank configuration table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS rank_configurations (
                id SERIAL PRIMARY KEY,
                guild_id BIGINT NOT NULL,
                rank_number INTEGER NOT NULL,
                rank_name TEXT NOT NULL,
                rank_emoji TEXT NOT NULL,
                celebration_message TEXT NOT NULL,
                celebration_color INTEGER NOT NULL,
                achievement_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(guild_id, rank_number)
            )
        """)
        
        guild_id = 872042429472178208  # CARTEL guild
        
        # Insert custom rank configurations
        for rank, rank_data in CUSTOM_RANKS.items():
            cur.execute("""
                INSERT INTO rank_configurations 
                (guild_id, rank_number, rank_name, rank_emoji, celebration_message, celebration_color, achievement_type)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (guild_id, rank_number) 
                DO UPDATE SET 
                    rank_name = EXCLUDED.rank_name,
                    rank_emoji = EXCLUDED.rank_emoji,
                    celebration_message = EXCLUDED.celebration_message,
                    celebration_color = EXCLUDED.celebration_color,
                    achievement_type = EXCLUDED.achievement_type
            """, (
                guild_id,
                rank,
                rank_data['name'],
                rank_data['emoji'],
                CUSTOM_MESSAGES.get(rank, "Great achievement!"),
                CUSTOM_COLORS.get(rank, 0xFFD700),
                ACHIEVEMENT_TYPES.get(rank, "Rank achieved")
            ))
        
        # Store celebration style preference
        cur.execute("""
            CREATE TABLE IF NOT EXISTS guild_rank_preferences (
                guild_id BIGINT PRIMARY KEY,
                celebration_style TEXT DEFAULT 'default',
                custom_footer TEXT DEFAULT '🎮 CARTEL Ranking System',
                mention_user BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cur.execute("""
            INSERT INTO guild_rank_preferences (guild_id, celebration_style)
            VALUES (%s, %s)
            ON CONFLICT (guild_id)
            DO UPDATE SET celebration_style = EXCLUDED.celebration_style
        """, (guild_id, CELEBRATION_STYLE))
        
        conn.commit()
        cur.close()
        conn.close()
        
        print("✅ CUSTOM RANK SYSTEM APPLIED SUCCESSFULLY!")
        print("🎉 Next rank up will use your custom messages!")
        
    except Exception as e:
        print(f"❌ Error applying custom rank system: {e}")

def show_preview():
    """Show a preview of what rank up messages will look like"""
    print("\n🔮 RANK UP MESSAGE PREVIEW")
    print("="*50)
    
    sample_rank = 5  # Veteran/Blazing rank
    old_rank = 4
    new_rank = 5
    
    old_data = CUSTOM_RANKS.get(old_rank, {"name": "Previous Rank", "emoji": "📊"})
    new_data = CUSTOM_RANKS.get(new_rank, {"name": "New Rank", "emoji": "⭐"})
    
    print(f"Title: {CELEBRATION_TITLES[CELEBRATION_STYLE]}")
    print(f"Description: **SampleUser** has achieved a new rank!")
    print(f"Rank Progression: {old_data['emoji']} {old_data['name']} → **{new_data['emoji']} {new_data['name']}**")
    print(f"Achievement Message: {CUSTOM_MESSAGES.get(new_rank, 'Great work!')}")
    print(f"Achievement Type: {ACHIEVEMENT_TYPES.get(new_rank, 'Rank achieved')}")
    print(f"Color: #{CUSTOM_COLORS.get(new_rank, 0xFFD700):06x}")
    print(f"Footer: 🎮 CARTEL Ranking System")

if __name__ == "__main__":
    show_preview()
    print("\n" + "="*50)
    update_rank_system()