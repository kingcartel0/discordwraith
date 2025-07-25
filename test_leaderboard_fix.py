#!/usr/bin/env python3
"""
Test script to verify leaderboard system functionality
"""

import asyncio
import os
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_leaderboard_system():
    """Test the leaderboard functionality"""
    
    logger.info("🧪 Testing leaderboard system...")
    
    try:
        # Import the ranking system
        from utils.simple_ranking_system import get_simple_ranking_system
        
        # Create a mock bot object
        class MockBot:
            pass
        
        bot = MockBot()
        ranking_system = get_simple_ranking_system(bot)
        
        guild_id = 872042429472178208
        
        # Test get_leaderboard
        logger.info("Testing get_leaderboard function...")
        leaderboard_data = await ranking_system.get_leaderboard(guild_id, 10)
        
        if leaderboard_data:
            logger.info(f"✅ Leaderboard retrieved: {len(leaderboard_data)} users")
            for i, user in enumerate(leaderboard_data[:3]):
                rank_info = user['rank_info']
                logger.info(f"  #{i+1}: User {user['user_id']} - {rank_info['emoji']} {rank_info['name']} ({user['total_points']} pts)")
        else:
            logger.warning("❌ No leaderboard data found")
        
        # Test get_user_rank_data
        logger.info("Testing get_user_rank_data function...")
        test_user_id = 123456789012345678  # From sample data
        user_data = await ranking_system.get_user_rank_data(guild_id, test_user_id)
        
        if user_data:
            rank_info = user_data['rank_info']
            logger.info(f"✅ User stats retrieved: {rank_info['emoji']} {rank_info['name']} - {user_data['total_points']} points (Rank #{user_data['rank_position']})")
        else:
            logger.warning("❌ No user data found")
        
        # Test rank calculation
        logger.info("Testing rank calculation...")
        test_points = [0, 100, 500, 1000, 2500, 5000, 10000]
        for points in test_points:
            rank_info = ranking_system.get_rank_by_points(points)
            logger.info(f"  {points} points → {rank_info['emoji']} {rank_info['name']} (Level {rank_info['level']})")
        
        logger.info("✅ Leaderboard system test completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_leaderboard_system())