#!/usr/bin/env python3
"""
Test script for SKU ID change lifecycle notifications
"""

import os
import sys
import asyncio
import discord
from unittest.mock import Mock, AsyncMock, patch

def test_sku_lifecycle_notifications():
    """Test the SKU ID change lifecycle notification functionality"""
    print("Testing SKU ID Change Lifecycle Notifications")
    print("=" * 50)
    
    # Test 1: Check if lifecycle notification code exists in change_sku_id command
    print("1. Checking if lifecycle notification code exists in change_sku_id command...")
    try:
        with open('bot.py', 'r') as f:
            content = f.read()
            
        if 'SKU ID Configuration Updated' in content:
            print("   ✓ Lifecycle notification embed title found")
        else:
            print("   ✗ Lifecycle notification embed title not found")
            
        if 'get_all_lifecycle_channels()' in content and 'change_sku_id' in content:
            print("   ✓ Lifecycle channel retrieval found in SKU change command")
        else:
            print("   ✗ Lifecycle channel retrieval not found")
            
        if 'Bot Manager Action • Monetization System' in content:
            print("   ✓ Proper footer for bot manager action found")
        else:
            print("   ✗ Bot manager action footer not found")
            
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 2: Check notification content structure
    print("\n2. Checking notification content structure...")
    try:
        with open('bot.py', 'r') as f:
            content = f.read()
            
        notification_elements = [
            'Previous SKU:',
            'New SKU:',
            'Updated by:',
            'User ID:',
            'Files Updated',
            'Bot restart recommended',
            'New purchases will use updated SKU ID',
            'Existing licenses remain valid'
        ]
        
        found_elements = 0
        for element in notification_elements:
            if element in content:
                found_elements += 1
                print(f"   ✓ Found: {element}")
            else:
                print(f"   ✗ Missing: {element}")
        
        print(f"   Found {found_elements}/{len(notification_elements)} notification elements")
        
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 3: Check error handling for notification failures
    print("\n3. Checking error handling for notification failures...")
    try:
        with open('bot.py', 'r') as f:
            content = f.read()
            
        if 'Failed to send SKU ID change notification to guild' in content:
            print("   ✓ Guild-specific error handling found")
        else:
            print("   ✗ Guild-specific error handling not found")
            
        if 'Failed to send SKU ID change lifecycle notifications' in content:
            print("   ✓ General notification error handling found")
        else:
            print("   ✗ General notification error handling not found")
            
        if 'notification_count' in content:
            print("   ✓ Notification counting mechanism found")
        else:
            print("   ✗ Notification counting mechanism not found")
            
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 4: Verify logging integration
    print("\n4. Checking logging integration...")
    try:
        with open('bot.py', 'r') as f:
            content = f.read()
            
        if 'Sent SKU ID change notification to' in content:
            print("   ✓ Success logging found")
        else:
            print("   ✗ Success logging not found")
            
        if 'SKU ID change notifications sent to' in content:
            print("   ✓ Summary logging found")
        else:
            print("   ✗ Summary logging not found")
            
        if 'No valid lifecycle channels found for SKU ID change notification' in content:
            print("   ✓ No channels warning found")
        else:
            print("   ✗ No channels warning not found")
            
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 5: Check integration with guild_config_db
    print("\n5. Checking integration with guild_config_db...")
    try:
        with open('bot.py', 'r') as f:
            content = f.read()
            
        if 'if guild_config_db:' in content and 'change_sku_id' in content:
            print("   ✓ Guild config database check found")
        else:
            print("   ✗ Guild config database check not found")
            
        if 'get_all_lifecycle_channels()' in content:
            print("   ✓ Lifecycle channels retrieval method found")
        else:
            print("   ✗ Lifecycle channels retrieval method not found")
            
    except Exception as e:
        print(f"   Error: {e}")
    
    # Test 6: Verify notification timing (after successful update)
    print("\n6. Checking notification timing...")
    try:
        with open('bot.py', 'r') as f:
            content = f.read()
            
        # Find the change_sku_id command and check order of operations
        sku_command_start = content.find('async def change_sku_id_command')
        if sku_command_start != -1:
            sku_command_section = content[sku_command_start:sku_command_start + 8000]
            
            notification_pos = sku_command_section.find('# Send lifecycle notification to all configured channels first')
            log_pos = sku_command_section.find('# Log the change after notifications')
            success_pos = sku_command_section.find('# Send response to user')
            
            if notification_pos < log_pos < success_pos and notification_pos != -1 and log_pos != -1 and success_pos != -1:
                print("   ✓ Correct order: Notification -> Log -> Response")
            else:
                print(f"   ✗ Incorrect operation order (notification: {notification_pos}, log: {log_pos}, response: {success_pos})")
        else:
            print("   ✗ change_sku_id command not found")
            
    except Exception as e:
        print(f"   Error: {e}")
    
    print("\n" + "=" * 50)
    print("SKU ID Lifecycle Notifications Test Complete")

async def test_notification_mock():
    """Mock test for notification functionality"""
    print("\n7. Running mock notification test...")
    
    try:
        # Mock the necessary components
        mock_guild = Mock()
        mock_guild.name = "Test Guild"
        mock_guild.get_channel.return_value = Mock()
        mock_guild.get_channel.return_value.send = AsyncMock()
        mock_guild.get_channel.return_value.name = "test-channel"
        
        mock_bot = Mock()
        mock_bot.get_guild.return_value = mock_guild
        
        mock_guild_config = Mock()
        mock_guild_config.get_all_lifecycle_channels.return_value = [("123456789", "987654321")]
        
        mock_interaction = Mock()
        mock_interaction.user.display_name = "TestUser"
        mock_interaction.user.id = 123456789
        
        # Simulate the notification logic
        lifecycle_channels = mock_guild_config.get_all_lifecycle_channels()
        notification_count = 0
        
        for guild_id, channel_id in lifecycle_channels:
            guild = mock_bot.get_guild(int(guild_id))
            if guild:
                channel = guild.get_channel(int(channel_id))
                if channel and hasattr(channel, 'send'):
                    # Create embed (simplified)
                    embed_data = {
                        'title': '🔧 SKU ID Configuration Updated',
                        'description': 'Discord monetization SKU ID has been updated by bot manager.',
                        'color': 0x00ff00
                    }
                    
                    await channel.send(embed=embed_data)
                    notification_count += 1
        
        if notification_count > 0:
            print(f"   ✓ Mock test successful - {notification_count} notifications sent")
        else:
            print("   ✗ Mock test failed - no notifications sent")
            
    except Exception as e:
        print(f"   Error in mock test: {e}")

if __name__ == "__main__":
    # Run synchronous tests
    test_sku_lifecycle_notifications()
    
    # Run async mock test
    try:
        asyncio.run(test_notification_mock())
    except Exception as e:
        print(f"Error running async test: {e}")