#!/usr/bin/env python3
"""
Add sample ranking data to test the system with real users
"""

import asyncio
import logging
from utils.custom_ranking_system import CustomRankingSystem

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def add_sample_data():
    """Add sample ranking data for testing"""
    try:
        class MockBot:
            pass
        
        bot = MockBot()
        ranking_system = CustomRankingSystem(bot)
        
        # Sample guild and user data
        guild_id = 872042429472178208  # CARTEL guild
        sample_users = [
            {"user_id": 123456789012345678, "points": 2500, "messages": 150, "voice": 45},
            {"user_id": 234567890123456789, "points": 1200, "messages": 80, "voice": 30},
            {"user_id": 345678901234567890, "points": 750, "messages": 50, "voice": 20},
            {"user_id": 456789012345678901, "points": 300, "messages": 25, "voice": 10},
            {"user_id": 567890123456789012, "points": 150, "messages": 15, "voice": 5},
        ]
        
        logger.info("🎯 Adding sample ranking data...")
        
        for user_data in sample_users:
            # Add message points
            for _ in range(user_data["messages"]):
                await ranking_system.add_points(guild_id, user_data["user_id"], 1, "message")
            
            # Add voice points (2 points per minute)
            voice_points = user_data["voice"] * 2
            await ranking_system.add_points(guild_id, user_data["user_id"], voice_points, "voice")
            
            logger.info(f"✅ Added data for user {user_data['user_id']}: {user_data['points']} target points")
        
        # Test leaderboard
        leaderboard = await ranking_system.get_leaderboard(guild_id, 10)
        logger.info(f"\n🏆 Generated leaderboard with {len(leaderboard)} entries:")
        
        for i, entry in enumerate(leaderboard[:5], 1):
            rank_info = entry['rank_info']
            logger.info(f"  #{i} User {entry['user_id']} - {entry['total_points']:,} pts - {rank_info['emoji']} {rank_info['name']}")
        
        logger.info("✅ Sample data added successfully! Leaderboard should now show real data.")
        
    except Exception as e:
        logger.error(f"❌ Error adding sample data: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(add_sample_data())