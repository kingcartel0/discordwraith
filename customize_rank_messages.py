#!/usr/bin/env python3
"""
Rank Up Message Customization System
Easily modify rank up celebrations, messages, colors, and behavior
"""

import discord
from datetime import datetime, timezone

class RankUpCustomizer:
    def __init__(self):
        # 🎨 VISUAL CUSTOMIZATION
        self.celebration_colors = {
            1: 0x95a5a6,  # Newcomer - Gray
            2: 0x3498db,  # Member - Blue  
            3: 0x2ecc71,  # Active - Green
            4: 0xf39c12,  # Contributor - Orange
            5: 0xe74c3c,  # Veteran - Red
            6: 0x9b59b6,  # Elite - Purple
            7: 0x1abc9c,  # Legend - Teal
            8: 0xe67e22,  # Master - Dark Orange
            9: 0x8e44ad,  # Grandmaster - Dark Purple
            10: 0xd4af37  # Champion - Gold
        }
        
        # 🏷️ RANK NAMES & EMOJIS
        self.rank_data = {
            1: {"name": "🆕 Newcomer", "emoji": "🆕", "points": 0},
            2: {"name": "👤 Member", "emoji": "👤", "points": 100},
            3: {"name": "⚡ Active", "emoji": "⚡", "points": 500},
            4: {"name": "🌟 Contributor", "emoji": "🌟", "points": 1000},
            5: {"name": "🔥 Veteran", "emoji": "🔥", "points": 2500},
            6: {"name": "💎 Elite", "emoji": "💎", "points": 5000},
            7: {"name": "👑 Legend", "emoji": "👑", "points": 10000},
            8: {"name": "🏆 Master", "emoji": "🏆", "points": 25000},
            9: {"name": "🎯 Grandmaster", "emoji": "🎯", "points": 50000},
            10: {"name": "⭐ Champion", "emoji": "⭐", "points": 100000}
        }
        
        # 🎊 CELEBRATION MESSAGES
        self.celebration_titles = {
            "default": "🎉 RANK UP CELEBRATION! 🎉",
            "epic": "🌟 LEGENDARY ACHIEVEMENT UNLOCKED! 🌟",
            "formal": "📈 Rank Advancement Notification",
            "casual": "🎊 Level Up! 🎊",
            "motivational": "🚀 Another Milestone Reached! 🚀"
        }
        
        # 💬 CUSTOM MESSAGES PER RANK
        self.rank_messages = {
            1: "Welcome to the community!",
            2: "You're officially part of the crew!",
            3: "Your activity is noticed and appreciated!",
            4: "Thank you for your valuable contributions!",
            5: "Your experience shows - keep leading!",
            6: "Elite status achieved - you're amazing!",
            7: "Legendary member - you inspire others!",
            8: "Master level reached - incredible dedication!",
            9: "Grandmaster achieved - nearly at the top!",
            10: "CHAMPION STATUS - You're the ultimate member!"
        }
        
        # 🎯 ACHIEVEMENT DESCRIPTIONS
        self.achievement_descriptions = {
            1: "First steps taken",
            2: "Community member",
            3: "Active participant", 
            4: "Valuable contributor",
            5: "Experienced veteran",
            6: "Elite community member",
            7: "Legendary status",
            8: "Master achievement",
            9: "Grandmaster level",
            10: "Ultimate champion"
        }
    
    def create_rank_up_embed(self, user, old_rank, new_rank, points, style="default"):
        """Create customized rank up embed"""
        
        # Get rank information
        old_info = self.rank_data.get(old_rank, {"name": f"Rank {old_rank}", "emoji": "📊"})
        new_info = self.rank_data.get(new_rank, {"name": f"Rank {new_rank}", "emoji": "⭐"})
        
        # Create embed with custom color
        embed = discord.Embed(
            title=self.celebration_titles.get(style, self.celebration_titles["default"]),
            description=f"**{user.display_name}** has achieved a new rank!",
            color=self.celebration_colors.get(new_rank, 0xFFD700),
            timestamp=datetime.now(timezone.utc)
        )
        
        # Rank progression field
        embed.add_field(
            name="📈 Rank Progression",
            value=f"{old_info['emoji']} {old_info['name']} → **{new_info['emoji']} {new_info['name']}**",
            inline=False
        )
        
        # Points field
        embed.add_field(
            name="🎯 Total Points",
            value=f"**{points:,}** points earned",
            inline=True
        )
        
        # Custom achievement message
        achievement_msg = self.rank_messages.get(new_rank, "Keep up the great work!")
        embed.add_field(
            name="🏆 Achievement",
            value=achievement_msg,
            inline=True
        )
        
        # Add achievement description
        description = self.achievement_descriptions.get(new_rank, "Rank achieved")
        embed.add_field(
            name="✨ Status",
            value=description,
            inline=True
        )
        
        # User avatar
        embed.set_thumbnail(url=user.display_avatar.url)
        
        # Custom footer
        embed.set_footer(
            text="🎮 CARTEL Ranking System • Keep climbing!",
            icon_url=user.display_avatar.url
        )
        
        return embed
    
    def get_celebration_options(self):
        """Get all available customization options"""
        return {
            "styles": list(self.celebration_titles.keys()),
            "ranks": list(self.rank_data.keys()),
            "colors": self.celebration_colors,
            "messages": self.rank_messages
        }

# 🛠️ EASY CUSTOMIZATION EXAMPLES
def demonstrate_customizations():
    """Show different customization examples"""
    customizer = RankUpCustomizer()
    
    print("🎨 RANK UP MESSAGE CUSTOMIZATION OPTIONS")
    print("="*50)
    
    print("\n📝 Available Celebration Styles:")
    for style, title in customizer.celebration_titles.items():
        print(f"  {style}: {title}")
    
    print("\n🏆 Current Rank System:")
    for rank, data in customizer.rank_data.items():
        points = data['points']
        name = data['name']
        print(f"  Rank {rank}: {name} ({points:,} points)")
    
    print("\n💬 Custom Messages Per Rank:")
    for rank, message in customizer.rank_messages.items():
        rank_name = customizer.rank_data[rank]['name']
        print(f"  {rank_name}: {message}")
    
    print("\n🎨 Color Schemes:")
    for rank, color in customizer.celebration_colors.items():
        rank_name = customizer.rank_data[rank]['name']
        print(f"  {rank_name}: #{color:06x}")

if __name__ == "__main__":
    demonstrate_customizations()