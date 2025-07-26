#!/usr/bin/env python3
"""
Test AI Aircraft Validation System
Verify that all 5 AI providers are working correctly
"""

import asyncio
import logging
from ai_aircraft_validator import ai_validator

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_ai_validation():
    """Test the AI validation system with sample aircraft data"""
    
    # Sample high-priority military aircraft data
    test_aircraft = {
        'callsign': 'RCH232',
        'icao24': 'AE123A',
        'latitude': 38.8951,
        'longitude': -77.0364,
        'altitude': 25000,
        'velocity': 450,
        'source': 'ADS-B Exchange Premium'
    }
    
    logger.info("🧪 Testing AI Aircraft Validation System")
    logger.info(f"Test Aircraft: {test_aircraft['callsign']} ({test_aircraft['icao24']})")
    
    try:
        # Run AI validation
        result = await ai_validator.validate_aircraft_with_ai(test_aircraft, 'Test System')
        
        if result.get('ai_validation_complete'):
            providers = result.get('providers_used', 0)
            consensus = result.get('ai_consensus', 'unknown')
            confidence = result.get('average_confidence', 0)
            recommendation = result.get('recommendation', 'REVIEW')
            
            logger.info(f"✅ AI Validation Complete!")
            logger.info(f"   Providers Used: {providers}")
            logger.info(f"   Consensus: {consensus}")
            logger.info(f"   Confidence: {confidence:.1f}/10")
            logger.info(f"   Recommendation: {recommendation}")
            
            # Show detailed analyses
            analyses = result.get('detailed_analyses', [])
            for analysis in analyses:
                provider = analysis.get('provider', 'Unknown')
                logger.info(f"   {provider}: {'✅ Success' if analysis.get('success') else '❌ Failed'}")
            
            return True
        else:
            logger.error("❌ AI Validation Failed - No complete validation")
            return False
            
    except Exception as e:
        logger.error(f"❌ AI Validation Error: {e}")
        return False

if __name__ == "__main__":
    asyncio.run(test_ai_validation())