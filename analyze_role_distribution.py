import discord
import os
import asyncio
from collections import Counter

# Configuration
TARGET_ROLE_ID = 1237977527880777800
PROTECTED_ROLE_IDS = {
    1232845790376886292,
    1373869762106490903, 
    1382939307425398784,
    1043684407447392287,
    1100154831714385954,
    915040622602227724,
    1042935274541420634,
    1382516939598987287,
    887443375849091163,
    1042932763159974030
}
GUILD_ID = 872042429472178208

async def analyze_role_distribution():
    """Analyze the actual role distribution in the server"""
    
    intents = discord.Intents.default()
    intents.guilds = True
    intents.members = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"🔍 Analyzing role distribution...")
        
        try:
            guild = bot.get_guild(GUILD_ID)
            if not guild:
                print(f"❌ Guild not found")
                await bot.close()
                return
            
            target_role = guild.get_role(TARGET_ROLE_ID)
            if not target_role:
                print(f"❌ Target role not found")
                await bot.close()
                return
            
            print(f"📊 Guild: {guild.name}")
            print(f"👥 Total members: {len(guild.members)}")
            print(f"🎯 Target role: {target_role.name}")
            
            # Get protected roles
            protected_roles = {}
            for role_id in PROTECTED_ROLE_IDS:
                role = guild.get_role(role_id)
                if role:
                    protected_roles[role_id] = role.name
            
            print(f"🛡️ Protected roles: {len(protected_roles)}")
            for role_id, role_name in protected_roles.items():
                role_obj = guild.get_role(role_id)
                member_count = len(role_obj.members) if role_obj else 0
                print(f"  - {role_name}: {member_count} members")
            
            # Analyze member status
            stats = {
                'total_members': 0,
                'bots': 0,
                'offline_members': 0,
                'online_members': 0,
                'has_target_role': 0,
                'has_protected_role': 0,
                'eligible_for_role': 0,
                'protected_role_breakdown': Counter()
            }
            
            for member in guild.members:
                stats['total_members'] += 1
                
                if member.bot:
                    stats['bots'] += 1
                    continue
                
                # Check online status
                if member.status == discord.Status.offline:
                    stats['offline_members'] += 1
                else:
                    stats['online_members'] += 1
                
                # Check if has target role
                if target_role in member.roles:
                    stats['has_target_role'] += 1
                    continue
                
                # Check protected roles
                user_role_ids = {role.id for role in member.roles}
                protected_intersection = user_role_ids & PROTECTED_ROLE_IDS
                
                if protected_intersection:
                    stats['has_protected_role'] += 1
                    for protected_role_id in protected_intersection:
                        if protected_role_id in protected_roles:
                            stats['protected_role_breakdown'][protected_roles[protected_role_id]] += 1
                else:
                    stats['eligible_for_role'] += 1
            
            print(f"\n📈 Member Analysis:")
            print(f"👥 Total members: {stats['total_members']}")
            print(f"🤖 Bots: {stats['bots']}")
            print(f"📴 Offline members: {stats['offline_members']}")
            print(f"🟢 Online members: {stats['online_members']}")
            print(f"✅ Already has target role: {stats['has_target_role']}")
            print(f"🛡️ Has protected roles: {stats['has_protected_role']}")
            print(f"🎯 Eligible for role assignment: {stats['eligible_for_role']}")
            
            print(f"\n🛡️ Protected role breakdown:")
            for role_name, count in stats['protected_role_breakdown'].most_common():
                print(f"  - {role_name}: {count} members")
            
            # Calculate percentages
            non_bot_members = stats['total_members'] - stats['bots']
            if non_bot_members > 0:
                print(f"\n📊 Percentages (excluding bots):")
                print(f"📴 Offline: {stats['offline_members']/non_bot_members*100:.1f}%")
                print(f"✅ Has target role: {stats['has_target_role']/non_bot_members*100:.1f}%")
                print(f"🛡️ Protected: {stats['has_protected_role']/non_bot_members*100:.1f}%")
                print(f"🎯 Eligible: {stats['eligible_for_role']/non_bot_members*100:.1f}%")
            
        except Exception as e:
            print(f"❌ Error during analysis: {e}")
        
        await bot.close()
    
    # Run the bot
    token = os.getenv('DISCORD_TOKEN')
    if token:
        await bot.start(token)
    else:
        print("❌ No Discord token found")

if __name__ == "__main__":
    asyncio.run(analyze_role_distribution())