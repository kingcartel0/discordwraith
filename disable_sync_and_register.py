#!/usr/bin/env python3
"""
Disable bot's automatic sync and manually register all commands via HTTP API
"""

import requests
import os
import json
from dotenv import load_dotenv

load_dotenv(override=True)

def register_commands_via_api():
    """Register commands directly via Discord HTTP API to bypass rate limits"""
    
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord bot token found")
        return False
    
    # Extract application ID from token
    import base64
    try:
        app_id = base64.b64decode(token.split('.')[0] + '==').decode('utf-8')
        print(f"✅ Application ID: {app_id}")
    except:
        print("❌ Could not extract application ID from token")
        return False
    
    headers = {
        'Authorization': f'Bot {token}',
        'Content-Type': 'application/json'
    }
    
    # Define all commands to register
    commands = [
        # Sticky commands
        {
            "name": "sticky",
            "description": "Create a sticky message that reposts automatically",
            "options": [
                {
                    "name": "message",
                    "description": "The message to make sticky",
                    "type": 3,  # STRING
                    "required": True
                }
            ]
        },
        {
            "name": "unsticky", 
            "description": "Remove sticky message from this channel"
        },
        {
            "name": "stickstop",
            "description": "Temporarily disable sticky message reposting"
        },
        {
            "name": "stickstart",
            "description": "Re-enable sticky message reposting"
        },
        # Ticket commands
        {
            "name": "ticket-panel",
            "description": "Create a ticket panel",
            "options": [
                {
                    "name": "channel",
                    "description": "Channel to create the panel in",
                    "type": 7,  # CHANNEL
                    "required": True
                }
            ]
        },
        {
            "name": "ticket-config",
            "description": "Configure ticket panel settings"
        },
        {
            "name": "ticket-stats",
            "description": "View ticket system statistics"
        },
        # Essential commands
        {
            "name": "verify",
            "description": "Verify your Star Citizen account",
            "options": [
                {
                    "name": "handle",
                    "description": "Your Star Citizen handle",
                    "type": 3,  # STRING
                    "required": True
                }
            ]
        },
        {
            "name": "status",
            "description": "Check bot and server status"
        },
        {
            "name": "help",
            "description": "Show help information"
        },
        {
            "name": "ping",
            "description": "Check bot latency"
        },
        {
            "name": "botinfo",
            "description": "Display bot information"
        },
        {
            "name": "lootbox",
            "description": "Open a lootbox"
        },
        {
            "name": "balance",
            "description": "Check your balance"
        },
        {
            "name": "coinflip",
            "description": "Flip a coin",
            "options": [
                {
                    "name": "amount",
                    "description": "Amount to bet",
                    "type": 4,  # INTEGER
                    "required": False
                }
            ]
        },
        {
            "name": "inventory",
            "description": "View your inventory"
        },
        {
            "name": "profile",
            "description": "View user profile"
        },
        {
            "name": "leaderboard",
            "description": "View leaderboard"
        },
        {
            "name": "setup",
            "description": "Setup bot for this server"
        },
        {
            "name": "config",
            "description": "Configure bot settings"
        }
    ]
    
    # Register commands via HTTP API
    url = f'https://discord.com/api/v10/applications/{app_id}/commands'
    
    print(f"🚀 Registering {len(commands)} commands via HTTP API...")
    
    try:
        response = requests.put(url, headers=headers, json=commands)
        
        if response.status_code == 200:
            registered = response.json()
            print(f"✅ Successfully registered {len(registered)} commands!")
            
            sticky_cmds = [c for c in registered if 'stick' in c['name']]
            ticket_cmds = [c for c in registered if 'ticket' in c['name']]
            
            print(f"\n📋 Registration Summary:")
            print(f"📌 Sticky: {len(sticky_cmds)} commands")
            print(f"🎫 Ticket: {len(ticket_cmds)} commands")
            print(f"🔧 Total: {len(registered)} commands")
            
            return True
        else:
            print(f"❌ Registration failed: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error registering commands: {e}")
        return False

if __name__ == "__main__":
    success = register_commands_via_api()
    if success:
        print("\n🎉 Command registration complete!")
        print("✅ All commands should now be visible in Discord")
    else:
        print("\n❌ Command registration failed")