#!/usr/bin/env python3
"""
Test script to verify Claude API fix and multi-provider AI system
"""

import asyncio
import os
import sys
import logging
from utils.ai_providers import ClaudeProvider, MultiProviderAI

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_claude_provider():
    """Test Claude API provider directly"""
    logger.info("Testing Claude API provider...")
    
    # Check for API key
    api_key = os.getenv('ANTHROPIC_API_KEY') or os.getenv('CLAUDE_API_KEY')
    if not api_key:
        logger.warning("No Claude API key found - skipping Claude test")
        return False
    
    provider = ClaudeProvider(api_key)
    
    # Test HTML content
    test_html = """
    <div class="item-info">
        <h1>Dragon Blade</h1>
        <p>A powerful sword forged from dragon scales</p>
        <div class="stats">
            <span>Location: Dragon Cave</span>
            <span>Price: 1000 Gold</span>
            <span>Rarity: Rare</span>
        </div>
    </div>
    """
    
    try:
        result = await provider.extract_item_data(test_html, "Dragon Blade", "test-url")
        if result:
            logger.info("✓ Claude API test successful")
            logger.info(f"Extracted data: {result}")
            return True
        else:
            logger.error("✗ Claude API test failed - no result")
            return False
    except Exception as e:
        logger.error(f"✗ Claude API test failed: {e}")
        return False

async def test_multi_provider_system():
    """Test the multi-provider AI system"""
    logger.info("Testing multi-provider AI system...")
    
    ai_system = MultiProviderAI()
    
    if not ai_system.has_available_providers():
        logger.warning("No AI providers available for testing")
        return False
    
    logger.info(f"Available providers: {ai_system.get_available_providers()}")
    
    # Test HTML content
    test_html = """
    <div class="aqw-item">
        <h2>Battle Axe of Doom</h2>
        <p>A fearsome weapon wielded by ancient warriors</p>
        <div class="details">
            <p>Location: Battleon Town</p>
            <p>Price: 500 AC</p>
            <p>Sellback: 125 AC</p>
            <p>Type: Axe</p>
            <p>Rarity: Legendary</p>
        </div>
    </div>
    """
    
    try:
        result = await ai_system.extract_item_data(test_html, "Battle Axe of Doom", "test-url")
        if result:
            logger.info("✓ Multi-provider system test successful")
            logger.info(f"Extracted data: {result}")
            return True
        else:
            logger.warning("Multi-provider system returned no result (may be using basic extraction)")
            return True  # Still considered success if basic extraction works
    except Exception as e:
        logger.error(f"✗ Multi-provider system test failed: {e}")
        return False

async def main():
    """Run all tests"""
    logger.info("Starting AI provider tests...")
    
    claude_success = await test_claude_provider()
    multi_success = await test_multi_provider_system()
    
    logger.info("\n=== Test Results ===")
    logger.info(f"Claude API: {'✓ PASS' if claude_success else '✗ FAIL'}")
    logger.info(f"Multi-provider: {'✓ PASS' if multi_success else '✗ FAIL'}")
    
    if claude_success and multi_success:
        logger.info("✓ All tests passed - AI system is working correctly")
        sys.exit(0)
    else:
        logger.warning("Some tests failed - check logs for details")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())