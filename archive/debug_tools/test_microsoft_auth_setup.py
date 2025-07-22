#!/usr/bin/env python3
"""
Test script to help with Microsoft authentication setup for Minecraft Realms
"""

import asyncio
import aiohttp
import sqlite3
import sys

async def test_auth_and_setup():
    print('=== Microsoft Authentication Setup Guide ===
')
    
    print('Step 1: Complete Microsoft Authentication')
    print('Please go to: https://www.microsoft.com/link')
    print('Enter code: W9GXUDQS')
    print('Sign in with the Microsoft account that OWNS your Minecraft Realm
')
    
    print('Step 2: After authentication, you will get a new API token')
    print('Step 3: Update the realm configuration with the new token
')
    
    # Check current database state
    try:
        conn = sqlite3.connect('minecraft_realm.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM realm_configs WHERE guild_id = 872042429472178208')
        config = cursor.fetchone()
        
        if config:
            print('Current Configuration:')
            print(f'  Guild ID: {config[0]}')
            print(f'  Realm Name: {config[1]}')
            print(f'  Realm ID: {config[2]}')
            print(f'  Auto-invite: {config[3]}')
            print(f'  Method: {config[4]}')
            print(f'  API Token: {"Set" if config[5] else "Not Set"}')
        
        conn.close()
        
    except Exception as e:
        print(f'Database error: {e}')
    
    print('
=== Required Account Permissions ===')
    print('Your Microsoft account MUST:')
    print('• Own the Minecraft Realm with ID: 14805006')
    print('• Have active Minecraft Java Edition license')
    print('• Have Realms subscription active')
    print('• Be the realm owner or have admin permissions')
    
    print('
=== Next Steps ===')
    print('1. Complete the authentication at microsoft.com/link')
    print('2. Copy the generated API token')
    print('3. Run: /setup-minecraft-automation in Discord')
    print('4. Choose "API Integration"')
    print('5. Paste the new token')

if __name__ == "__main__":
    asyncio.run(test_auth_and_setup())
