#!/usr/bin/env python3
"""
Test script to debug status monitoring and outage reporting system
"""

import asyncio
import os
import sys
import json
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

# Add project root to path
sys.path.append('/home/runner/workspace')

async def test_status_monitoring():
    """Test the status monitoring system"""
    print("=== Testing Status Monitoring System ===")
    
    try:
        from utils.status_monitor import SCStatusMonitor
        from utils.guild_config import GuildConfigDatabase
        
        # Create mock bot object
        class MockBot:
            def get_guild(self, guild_id):
                return MockGuild(guild_id)
        
        class MockGuild:
            def __init__(self, guild_id):
                self.id = guild_id
                self.name = f"Test Guild {guild_id}"
            
            def get_channel(self, channel_id):
                return MockChannel(channel_id)
        
        class MockChannel:
            def __init__(self, channel_id):
                self.id = channel_id
                self.name = f"test-channel-{channel_id}"
            
            async def send(self, embed=None, **kwargs):
                print(f"📤 Would send message to channel {self.id}")
                if embed:
                    print(f"   Title: {embed.title}")
                    print(f"   Description: {embed.description}")
                    print(f"   Color: {embed.color}")
                return True
        
        # Initialize components
        bot = MockBot()
        guild_db = GuildConfigDatabase()
        monitor = SCStatusMonitor(bot, guild_db)
        
        print("✅ Status monitor initialized")
        
        # Test fetching status data
        print("\n--- Testing Status Data Fetch ---")
        status_data = await monitor.fetch_status_data()
        if status_data:
            print(f"✅ Successfully fetched status data")
            print(f"   Components: {len(status_data.get('components', []))}")
            print(f"   Incidents: {len(status_data.get('incidents', []))}")
            print(f"   Maintenances: {len(status_data.get('scheduled_maintenances', []))}")
            
            # Parse component status
            components = status_data.get('components', [])
            component_status = monitor.parse_component_status(components)
            print(f"   Parsed components: {list(component_status.keys())}")
            
            for key, data in component_status.items():
                status = data.get('status', 'unknown')
                print(f"     {key}: {status}")
        else:
            print("❌ Failed to fetch status data")
            return False
        
        # Test guild configuration
        print("\n--- Testing Guild Configuration ---")
        guilds_with_updates = await monitor.get_guilds_with_updates_channels()
        print(f"✅ Found {len(guilds_with_updates)} guilds with updates channels")
        
        for guild_data in guilds_with_updates:
            guild = guild_data['guild']
            channel = guild_data['channel']
            print(f"   Guild: {guild.name} (ID: {guild.id})")
            print(f"   Channel: {channel.name} (ID: {channel.id})")
        
        # Test status change detection
        print("\n--- Testing Status Change Detection ---")
        
        # Simulate a status change by modifying component status
        if component_status:
            # Create a fake previous status
            previous_status = {}
            for key, data in component_status.items():
                previous_status[key] = data.copy()
                previous_status[key]['status'] = 'operational'  # Assume everything was operational
            
            monitor.last_status_check = previous_status
            
            # Now check for changes
            changes = []
            for component_key, current_data in component_status.items():
                if component_key in monitor.last_status_check:
                    last_status = monitor.last_status_check[component_key].get('status')
                    current_status_val = current_data.get('status')
                    
                    if last_status != current_status_val:
                        changes.append({
                            'component': component_key,
                            'name': current_data.get('name'),
                            'old_status': last_status,
                            'new_status': current_status_val,
                            'updated_at': current_data.get('updated_at')
                        })
            
            if changes:
                print(f"✅ Detected {len(changes)} status changes:")
                for change in changes:
                    print(f"   {change['name']}: {change['old_status']} → {change['new_status']}")
                
                # Test sending status change update
                if guilds_with_updates:
                    print("\n--- Testing Status Change Notification ---")
                    await monitor.send_status_change_update(guilds_with_updates, changes, component_status)
                    print("✅ Status change notification sent")
            else:
                print("ℹ️  No status changes detected")
        
        # Test incident handling
        print("\n--- Testing Incident Handling ---")
        incidents = status_data.get('incidents', [])
        if incidents:
            latest_incident = incidents[0]
            print(f"✅ Found incident: {latest_incident.get('name', 'Unknown')}")
            print(f"   Status: {latest_incident.get('status', 'unknown')}")
            print(f"   Impact: {latest_incident.get('impact', 'unknown')}")
            
            if guilds_with_updates:
                print("--- Testing Incident Notification ---")
                await monitor.send_incident_update(guilds_with_updates, latest_incident)
                print("✅ Incident notification sent")
        else:
            print("ℹ️  No incidents found")
        
        # Test maintenance handling
        print("\n--- Testing Maintenance Handling ---")
        maintenances = status_data.get('scheduled_maintenances', [])
        if maintenances:
            latest_maintenance = maintenances[0]
            print(f"✅ Found maintenance: {latest_maintenance.get('name', 'Unknown')}")
            print(f"   Status: {latest_maintenance.get('status', 'unknown')}")
            
            if guilds_with_updates:
                print("--- Testing Maintenance Notification ---")
                await monitor.send_announcement_update(guilds_with_updates, latest_maintenance)
                print("✅ Maintenance notification sent")
        else:
            print("ℹ️  No scheduled maintenances found")
        
        return True
        
    except Exception as e:
        print(f"❌ Status monitoring test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Run comprehensive status monitoring tests"""
    print("Starting status monitoring debug tests...\n")
    
    test_result = await test_status_monitoring()
    
    print(f"\n=== Test Results ===")
    print(f"Status Monitoring: {'✅ PASS' if test_result else '❌ FAIL'}")
    
    if test_result:
        print("\n🎉 Status monitoring system is operational!")
        print("If outage reports aren't being sent, check:")
        print("1. Are there actual status changes in the API data?")
        print("2. Is the monitoring loop running continuously?")
        print("3. Are guild update channels properly configured?")
    else:
        print("\n⚠️  Issues detected in status monitoring system")

if __name__ == "__main__":
    asyncio.run(main())