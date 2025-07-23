
#!/usr/bin/env python3
"""
Send immediate test updates to channel 1359716142188335104
"""

import asyncio
import discord
from utils.comprehensive_test_sender import ComprehensiveTestSender
import os
from dotenv import load_dotenv

load_dotenv()

async def send_test():
    intents = discord.Intents.default()
    intents.message_content = True
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"Bot connected as {bot.user}")
        
        test_sender = ComprehensiveTestSender(bot)
        channel_id = 1359716142188335104
        
        print(f"Sending comprehensive test to channel {channel_id}...")
        
        # Send all test updates
        success = await test_sender.send_comprehensive_test_suite(channel_id)
        
        if success:
            print("✅ Successfully sent all test updates!")
        else:
            print("❌ Failed to send test updates")
        
        await bot.close()
    
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        print("❌ DISCORD_TOKEN not found in environment")
        return
    
    await bot.start(token)

if __name__ == "__main__":
    asyncio.run(send_test())
