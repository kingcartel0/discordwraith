#!/usr/bin/env python3
import os
import requests
import base64
from dotenv import load_dotenv

load_dotenv()

def check_registered_commands():
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord bot token found")
        return
    
    # Extract application ID from token
    try:
        app_id = base64.b64decode(token.split('.')[0] + '==').decode('utf-8')
        print(f"✅ Application ID: {app_id}")
    except:
        print("❌ Could not extract application ID from token")
        return
    
    headers = {
        'Authorization': f'Bot {token}',
        'Content-Type': 'application/json'
    }
    
    # Get currently registered commands
    url = f'https://discord.com/api/v10/applications/{app_id}/commands'
    
    try:
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            commands = response.json()
            print(f"\n📋 CURRENTLY REGISTERED COMMANDS ({len(commands)}):")
            print("=" * 60)
            
            categories = {
                'Sticky': [],
                'Ticket': [],
                'Star Citizen': [],
                'Economy': [],
                'Utility': [],
                'Other': []
            }
            
            for cmd in commands:
                name = cmd['name']
                desc = cmd['description']
                
                if 'stick' in name:
                    categories['Sticky'].append((name, desc))
                elif 'ticket' in name:
                    categories['Ticket'].append((name, desc))
                elif name in ['verify', 'sc-ship', 'sc-status']:
                    categories['Star Citizen'].append((name, desc))
                elif name in ['balance', 'coinflip', 'lootbox', 'inventory', 'leaderboard', 'profile']:
                    categories['Economy'].append((name, desc))
                elif name in ['ping', 'help', 'status', 'botinfo', 'setup', 'config']:
                    categories['Utility'].append((name, desc))
                else:
                    categories['Other'].append((name, desc))
            
            for category, cmds in categories.items():
                if cmds:
                    print(f"\n🏷️  {category} Commands ({len(cmds)}):")
                    for name, desc in cmds:
                        print(f"   /{name} - {desc}")
                        
            print(f"\n📊 TOTAL: {len(commands)} commands registered")
            
        else:
            print(f"❌ Failed to fetch commands: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    check_registered_commands()