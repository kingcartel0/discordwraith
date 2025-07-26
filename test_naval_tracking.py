#!/usr/bin/env python3
"""
Test Naval Vessel Tracking System
"""

import asyncio
import logging
from naval_vessel_tracker import NavalVesselTracker

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_naval_tracking():
    """Test the naval vessel tracking system"""
    logger.info("🚢 Testing Naval Vessel Tracking System")
    
    # Create tracker instance
    tracker = NavalVesselTracker()
    
    try:
        # Test one monitoring cycle
        logger.info("Starting test monitoring cycle...")
        success = await tracker.run_monitoring_cycle()
        
        if success:
            logger.info("✅ Naval vessel tracking test completed successfully")
        else:
            logger.error("❌ Naval vessel tracking test failed")
            
    except Exception as e:
        logger.error(f"Error during naval tracking test: {e}")
    
    finally:
        # Clean up session
        if tracker.session and not tracker.session.closed:
            await tracker.session.close()
            logger.info("HTTP session closed")

if __name__ == "__main__":
    asyncio.run(test_naval_tracking())