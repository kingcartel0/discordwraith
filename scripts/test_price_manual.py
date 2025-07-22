#!/usr/bin/env python3
"""
Manually test the price refresh system
"""
import asyncio
import aiohttp
import json

async def test_prices():
    """Test cryptocurrency price fetching"""
    try:
        async with aiohttp.ClientSession() as session:
            url = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,the-open-network&vs_currencies=usd"
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"Bitcoin: ${data['bitcoin']['usd']:,}")
                    print(f"Ethereum: ${data['ethereum']['usd']:,}")
                    print(f"TON: ${data['the-open-network']['usd']:.2f}")
                    
                    # Test server name formatting
                    btc_price = data['bitcoin']['usd']
                    template = "🇷🇺 CARTEL • 𝗯𝘁𝗰 ${{bitcoin}}"
                    formatted = template.replace("{{bitcoin}}", f"{btc_price:,.0f}")
                    print(f"\nServer name would be: {formatted}")
                else:
                    print(f"API error: {response.status}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == '__main__':
    asyncio.run(test_prices())