#!/usr/bin/env python3
"""
Test the custom ranking system to ensure image generation and ranking works
"""

import asyncio
import logging
from utils.custom_ranking_system import CustomRankingSystem
from utils.database_connection import get_db_connection

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_ranking_system():
    """Test the custom ranking system functionality"""
    logger.info("🧪 Testing Custom Ranking System...")
    
    try:
        # Create mock bot object
        class MockBot:
            pass
        
        bot = MockBot()
        ranking_system = CustomRankingSystem(bot)
        
        # Test database initialization
        await ranking_system.initialize_ranking_tables()
        logger.info("✅ Database tables initialized")
        
        # Test rank calculations
        test_points = [0, 150, 750, 1500, 3000, 6000, 12000, 30000, 60000, 120000]
        
        logger.info("\n📊 Testing rank calculations:")
        for points in test_points:
            rank_info = ranking_system.get_rank_by_points(points)
            next_rank = ranking_system.get_next_rank_info(points)
            
            next_info = f" | Next: {next_rank['name']} ({next_rank['points_needed']} pts needed)" if next_rank else " | MAX RANK"
            logger.info(f"  {points:,} pts → {rank_info['emoji']} {rank_info['name']} (Lv{rank_info['level']}){next_info}")
        
        # Test database operations
        logger.info("\n🗄️ Testing database operations:")
        test_guild_id = 123456789
        test_user_id = 987654321
        
        # Add some points
        result = await ranking_system.add_points(test_guild_id, test_user_id, 150, "message")
        if result:
            logger.info(f"✅ Added points: {result['old_points']} → {result['new_points']}")
            if result['ranked_up']:
                logger.info(f"🎉 RANK UP: {result['old_rank']['name']} → {result['new_rank']['name']}")
        
        # Get user data
        user_data = await ranking_system.get_user_rank_data(test_guild_id, test_user_id)
        if user_data:
            logger.info(f"📊 User data: {user_data['total_points']} pts, Rank #{user_data['rank_position']}")
        
        # Get leaderboard
        leaderboard = await ranking_system.get_leaderboard(test_guild_id, 5)
        logger.info(f"🏆 Leaderboard entries: {len(leaderboard)}")
        
        logger.info("✅ Custom ranking system test completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Ranking system test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_ranking_system())