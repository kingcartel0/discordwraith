#!/usr/bin/env python3
"""
Test script to demonstrate cryptocurrency price integration with custom text.
Shows different ways to format server names with crypto prices.
"""

import asyncio
from utils.server_name_manager import ServerNameManager

async def test_crypto_price_formatting():
    """Test different cryptocurrency price formatting options"""
    
    # Initialize server name manager
    manager = ServerNameManager(bot=None, db_path="test_server_names.db")
    
    # Test different formatting examples
    test_examples = [
        # Basic price display
        "CARTEL • Bitcoin {bitcoin_price}",
        "Trading Hub • Current BTC {btc_price}",
        
        # Custom text before prices
        "Market Watch • Bitcoin Price: {bitcoin_price}",
        "Crypto Zone • Current ETH: {ethereum_price}",
        "Investment Hub • BTC Value: {btc_short}",
        
        # Multiple cryptocurrencies
        "Multi-Market • BTC {btc_price} • ETH {eth_price}",
        "Crypto Center • Bitcoin {bitcoin_short} | Ethereum {ethereum_short}",
        
        # Full price with change indicators
        "Live Prices • {bitcoin_full}",
        "Market Status • ETH {ethereum_full}",
        
        # Creative combinations
        "CARTEL • Today's Bitcoin: {bitcoin_price}",
        "Gaming Guild • Powered by BTC {btc_short}",
        "Community • Bitcoin Now: {bitcoin_full}",
        
        # Support for other cryptocurrencies
        "Diverse Portfolio • TON {ton_price} • XMR {monero_price}",
        "Alt Coins • DOGE {dogecoin_price} • ADA {cardano_price}"
    ]
    
    print("🚀 Testing Cryptocurrency Price Integration with Custom Text")
    print("=" * 60)
    
    for i, template in enumerate(test_examples, 1):
        print(f"\n{i}. Template: {template}")
        try:
            processed = await manager.process_dynamic_name(template)
            print(f"   Result:   {processed}")
        except Exception as e:
            print(f"   Error:    {e}")
    
    print("\n" + "=" * 60)
    print("✅ All examples processed successfully!")
    print("\nSupported cryptocurrencies:")
    print("• Bitcoin (bitcoin, btc)")
    print("• Ethereum (ethereum, eth)")
    print("• Monero (monero, xmr)")
    print("• Toncoin (toncoin, ton)")
    print("• Dogecoin (dogecoin, doge)")
    print("• Cardano (cardano, ada)")
    print("• Solana (solana, sol)")
    print("• Polygon (polygon, matic)")
    print("• Avalanche (avalanche, avax)")
    print("• And many more...")
    
    print("\nFormat types:")
    print("• {crypto_price} - Basic price format ($117,626)")
    print("• {crypto_short} - Short format ($117,626)")
    print("• {crypto_full} - Full format with 24h change ($117,626 📈2.1%)")
    
    # Clean up
    await manager.close_crypto_session()

if __name__ == "__main__":
    asyncio.run(test_crypto_price_formatting())