#!/usr/bin/env python3
"""
Check Discord bot registration and command status
"""
import os
import asyncio
import aiohttp
import json

async def check_bot_status():
    """Check bot application status and command registration"""
    token = os.environ.get('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ DISCORD_BOT_TOKEN not found")
        return
    
    headers = {
        'Authorization': f'Bot {token}',
        'Content-Type': 'application/json'
    }
    
    async with aiohttp.ClientSession() as session:
        try:
            # Check application info
            async with session.get('https://discord.com/api/v10/applications/@me', headers=headers) as resp:
                if resp.status == 200:
                    app_data = await resp.json()
                    print(f"✅ Bot Application: {app_data.get('name', 'unknown')}")
                    print(f"✅ Bot ID: {app_data.get('id', 'unknown')}")
                    print(f"✅ Bot Public: {app_data.get('bot_public', False)}")
                    print(f"✅ Slash Commands Enabled: {'interactions_endpoint_url' in app_data}")
                else:
                    print(f"❌ Application check failed: {resp.status}")
                    
            # Check current global commands
            async with session.get('https://discord.com/api/v10/applications/@me/commands', headers=headers) as resp:
                if resp.status == 200:
                    commands = await resp.json()
                    print(f"✅ Global Commands Registered: {len(commands)}")
                    
                    if commands:
                        print("📋 Sample Commands:")
                        for i, cmd in enumerate(commands[:10]):
                            print(f"  {i+1}. /{cmd['name']} - {cmd.get('description', 'No description')}")
                        if len(commands) > 10:
                            print(f"  ... and {len(commands) - 10} more commands")
                    else:
                        print("❌ NO COMMANDS REGISTERED GLOBALLY")
                        
                elif resp.status == 429:
                    print("⚠️ Rate limited - commands may still be syncing")
                else:
                    print(f"❌ Command check failed: {resp.status}")
                    
        except Exception as e:
            print(f"❌ Error checking bot status: {e}")

if __name__ == '__main__':
    asyncio.run(check_bot_status())