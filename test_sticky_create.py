#!/usr/bin/env python3
"""
Test sticky message creation for the specified channel
"""
import asyncio
import sys
import os
sys.path.append('.')

async def create_test_sticky():
    """Create a test sticky message in the channel"""
    print("🔄 Creating test sticky message...")
    
    try:
        # Import the sticky system directly
        from utils.sticky_message_commands import StickyMessageSystem
        
        # Mock bot object
        class MockBot:
            def get_channel(self, channel_id):
                class MockChannel:
                    def __init__(self):
                        self.id = channel_id
                        self.name = "test-channel"
                        self.guild = MockGuild()
                    
                    async def send(self, embed=None, content=None):
                        class MockMessage:
                            def __init__(self):
                                self.id = 1234567890
                        return MockMessage()
                
                class MockGuild:
                    def __init__(self):
                        self.id = 872042429472178208
                        self.name = "CARTEL"
                        self.icon = None
                        self.banner = None
                
                return MockChannel()
        
        bot = MockBot()
        sticky_system = StickyMessageSystem(bot)
        
        # Create sticky message for the channel
        channel_id = 1395066027833954365
        guild_id = 872042429472178208
        content = "This is a test sticky message that should repost automatically when new messages are sent!"
        
        sticky_msg, result = await sticky_system.create_sticky_message(
            guild_id=guild_id,
            channel_id=channel_id,
            content=content
        )
        
        if sticky_msg:
            print(f"✅ Sticky message created successfully: {result}")
        else:
            print(f"❌ Failed to create sticky message: {result}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(create_test_sticky())