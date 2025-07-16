
#!/usr/bin/env python3
"""
Example usage of the Prize Delivery System
"""

import asyncio
from utils.prize_delivery_system import PrizeDeliverySystem
from datetime import datetime, timedelta

async def example_usage():
    """Example of how to use the prize delivery system"""
    
    # Mock bot for example
    class MockBot:
        def get_guild(self, guild_id):
            return None
        def get_user(self, user_id):
            return None
            
    bot = MockBot()
    prize_delivery = PrizeDeliverySystem(bot)
    
    guild_id = 872042429472178208  # Example guild ID
    user_id = 123456789  # Example user ID
    
    print("🎁 Prize Delivery System Example Usage")
    print("=" * 50)
    
    # 1. Add external prizes
    print("\n1. Adding External Prizes:")
    
    # Discord Nitro gift
    nitro_id = await prize_delivery.add_external_prize(
        prize_type="nitro_gift",
        prize_name="Discord Nitro 1 Month",
        prize_code="https://discord.gift/abc123...",
        prize_value=9.99,
        guild_id=guild_id,
        added_by=user_id,
        expires_at=datetime.now() + timedelta(days=30),
        notes="Redeem this link in Discord to get 1 month of Nitro!"
    )
    print(f"   Added Nitro gift with ID: {nitro_id}")
    
    # Steam gift card
    steam_id = await prize_delivery.add_external_prize(
        prize_type="steam_gift",
        prize_name="$25 Steam Gift Card",
        prize_code="STEAM-GIFT-CODE-HERE",
        prize_value=25.00,
        guild_id=guild_id,
        added_by=user_id,
        notes="Redeem this code on Steam to add $25 to your wallet!"
    )
    print(f"   Added Steam gift card with ID: {steam_id}")
    
    # Karuta gems
    karuta_id = await prize_delivery.add_external_prize(
        prize_type="karuta_gems",
        prize_name="5000 Karuta Gems",
        prize_code="Use: k!claim-gems 5000 [your-code]",
        prize_value=50.00,
        guild_id=guild_id,
        added_by=user_id,
        notes="Use this command in any server with Karuta bot!"
    )
    print(f"   Added Karuta gems with ID: {karuta_id}")
    
    # 2. Configure role prizes
    print("\n2. Configuring Role Prizes:")
    
    # VIP role (permanent)
    vip_success = await prize_delivery.configure_role_prize(
        guild_id=guild_id,
        prize_name="VIP Role",
        role_id=123456789012345678,  # Example role ID
        duration_hours=None,  # Permanent
        auto_assign=True,
        created_by=user_id
    )
    print(f"   VIP role configured: {vip_success}")
    
    # Temporary MVP role (24 hours)
    mvp_success = await prize_delivery.configure_role_prize(
        guild_id=guild_id,
        prize_name="MVP Status",
        role_id=987654321098765432,  # Example role ID
        duration_hours=24,  # 24 hours
        auto_assign=True,
        created_by=user_id
    )
    print(f"   MVP role configured: {mvp_success}")
    
    # 3. Example prize delivery
    print("\n3. Example Prize Deliveries:")
    
    # Currency prize
    currency_prize = {
        'name': 'Big Currency Bonus',
        'description': 'Large amount of server currency',
        'prize_type': 'currency',
        'prize_value': {
            'currency': 'currency',
            'amount': 1000.0
        },
        'rarity': 'rare'
    }
    
    currency_success = await prize_delivery.deliver_prize(
        user_id=user_id,
        guild_id=guild_id,
        prize_data=currency_prize,
        lootbox_id=3,  # Example lootbox ID
        prize_id=1     # Example prize ID
    )
    print(f"   Currency prize delivered: {currency_success}")
    
    # Role prize
    role_prize = {
        'name': 'VIP Role',
        'description': 'Exclusive VIP access',
        'prize_type': 'role',
        'prize_value': {
            'role_name': 'VIP',
            'role_id': 123456789012345678
        },
        'rarity': 'legendary'
    }
    
    role_success = await prize_delivery.deliver_prize(
        user_id=user_id,
        guild_id=guild_id,
        prize_data=role_prize,
        lootbox_id=3,
        prize_id=2
    )
    print(f"   Role prize delivered: {role_success}")
    
    # External prize
    external_prize = {
        'name': 'Discord Nitro Gift',
        'description': 'Premium Discord subscription',
        'prize_type': 'external',
        'external_type': 'nitro_gift',
        'rarity': 'mythic'
    }
    
    external_success = await prize_delivery.deliver_prize(
        user_id=user_id,
        guild_id=guild_id,
        prize_data=external_prize,
        lootbox_id=3,
        prize_id=3
    )
    print(f"   External prize delivered: {external_success}")
    
    # 4. View prizes
    print("\n4. Managing External Prizes:")
    
    all_prizes = await prize_delivery.get_external_prizes(guild_id)
    print(f"   Total external prizes: {len(all_prizes)}")
    
    available_prizes = await prize_delivery.get_external_prizes(guild_id, status='available')
    print(f"   Available prizes: {len(available_prizes)}")
    
    claimed_prizes = await prize_delivery.get_external_prizes(guild_id, status='claimed')
    print(f"   Claimed prizes: {len(claimed_prizes)}")
    
    print("\n✅ Prize Delivery System Example Complete!")
    print("\nKey Features Demonstrated:")
    print("• External prize management (Nitro, Steam, Karuta)")
    print("• Role prize configuration with auto-assignment")
    print("• Automatic DM notifications")
    print("• Prize delivery tracking")
    print("• Bot manager controls")
    print("\nTo use in Discord:")
    print("• /lootbox delivery - Access the management interface")
    print("• All prizes automatically send DMs to winners")
    print("• Role prizes are automatically assigned")
    print("• External prizes are automatically claimed and delivered")

if __name__ == "__main__":
    asyncio.run(example_usage())
