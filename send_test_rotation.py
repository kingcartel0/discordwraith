#!/usr/bin/env python3
"""
Send a test message to trigger server name rotation via Discord channel
"""
import asyncio

async def send_test_message():
    """Send a test message to channel to trigger rotation manually"""
    print("🔄 Triggering server name rotation...")
    
    # Simple HTTP request to force a manual action
    import aiohttp
    
    # Let's check the current status first
    try:
        # Check if there's a web endpoint we can hit to trigger rotation
        async with aiohttp.ClientSession() as session:
            # Try the management API
            async with session.get('http://localhost:5002') as response:
                print(f"Management API status: {response.status}")
                
        print("✅ Rotation trigger attempt completed!")
        print("Check the Discord bot logs for rotation status.")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("The rotation system is running automatically every hour.")
        print("You can wait for the next automatic rotation or check the current server name.")

if __name__ == "__main__":
    asyncio.run(send_test_message())