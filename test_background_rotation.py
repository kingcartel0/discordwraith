
import asyncio
import sys
import os
import logging

# Add utils to path
sys.path.append('utils')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def test_rotation():
    try:
        from server_background_rotator import ServerBackgroundRotator
        import discord
        from discord.ext import commands
        
        intents = discord.Intents.default()
        intents.message_content = True
        bot = commands.Bot(command_prefix='!', intents=intents)
        
        @bot.event
        async def on_ready():
            print(f'🖼️ Testing Background Rotator as {bot.user}')
            rotator = ServerBackgroundRotator(bot)
            
            # Perform immediate rotation test
            print('🔄 Starting background rotation...')
            await rotator.perform_rotation()
            print('✅ Background rotation test completed - check lifecycle channel!')
            await bot.close()
        
        token = os.environ.get('DISCORD_TOKEN')
        if token:
            print('🔑 Discord token found, starting bot...')
            await bot.start(token)
        else:
            print('❌ No Discord token found')
            
    except Exception as e:
        print(f'❌ Test failed: {e}')
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🚀 Starting background rotation test...")
    asyncio.run(test_rotation())
