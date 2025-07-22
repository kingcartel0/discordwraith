#!/usr/bin/env python3
"""Test script to verify Discord guild API integration"""

import json
import os
import asyncio
import sys
sys.path.append('.')

from utils.guild_config import GuildConfigDatabase

async def test_guild_config_api():
    """Test the complete guild configuration API functionality"""
    
    guild_id = 872042429472178208
    bot_token = os.getenv('DISCORD_BOT_TOKEN')
    
    print(f"Testing guild configuration for guild ID: {guild_id}")
    print(f"Bot token available: {'Yes' if bot_token else 'No'}")
    
    # Test database configuration retrieval
    try:
        guild_config_db = GuildConfigDatabase()
        db_config = guild_config_db.get_guild_config(guild_id)
        print(f"\nDatabase configuration:")
        if db_config:
            print(f"  Organization: {db_config.get('organization', 'Not set')}")
            print(f"  Verified role: {db_config.get('verified_role_name', 'Not set')}")
            print(f"  Log channel: {db_config.get('log_channel_id', 'Not set')}")
            print(f"  Updates channel: {db_config.get('updates_channel_id', 'Not set')}")
            print(f"  Lifecycle channel: {db_config.get('lifecycle_channel_id', 'Not set')}")
        else:
            print("  No configuration found in database")
    except Exception as e:
        print(f"  Database error: {e}")
    
    # Test Discord API access
    if bot_token:
        try:
            import aiohttp
            
            async with aiohttp.ClientSession() as session:
                # Get guild info
                async with session.get(
                    f"https://discord.com/api/v10/guilds/{guild_id}",
                    headers={'Authorization': f'Bot {bot_token}'}
                ) as resp:
                    if resp.status == 200:
                        guild_data = await resp.json()
                        print(f"\nGuild information:")
                        print(f"  Name: {guild_data.get('name')}")
                        print(f"  Member count: {guild_data.get('approximate_member_count', 'Unknown')}")
                        print(f"  ID: {guild_data.get('id')}")
                    else:
                        print(f"  Guild API error: {resp.status}")
                
                # Get channels
                async with session.get(
                    f"https://discord.com/api/v10/guilds/{guild_id}/channels",
                    headers={'Authorization': f'Bot {bot_token}'}
                ) as resp:
                    if resp.status == 200:
                        channels_data = await resp.json()
                        text_channels = [ch for ch in channels_data if ch.get('type') == 0]
                        print(f"\nText channels ({len(text_channels)} found):")
                        for channel in text_channels[:5]:  # Show first 5
                            print(f"  #{channel.get('name')} (ID: {channel.get('id')})")
                        if len(text_channels) > 5:
                            print(f"  ... and {len(text_channels) - 5} more")
                    else:
                        print(f"  Channels API error: {resp.status}")
                
                # Get roles
                async with session.get(
                    f"https://discord.com/api/v10/guilds/{guild_id}/roles",
                    headers={'Authorization': f'Bot {bot_token}'}
                ) as resp:
                    if resp.status == 200:
                        roles_data = await resp.json()
                        roles = [role for role in roles_data if role.get('name') != '@everyone']
                        print(f"\nRoles ({len(roles)} found):")
                        for role in roles[:5]:  # Show first 5
                            print(f"  @{role.get('name')} (ID: {role.get('id')})")
                        if len(roles) > 5:
                            print(f"  ... and {len(roles) - 5} more")
                    else:
                        print(f"  Roles API error: {resp.status}")
                        
        except Exception as e:
            print(f"Discord API test error: {e}")
    
    print("\nTest completed successfully!")

if __name__ == "__main__":
    asyncio.run(test_guild_config_api())