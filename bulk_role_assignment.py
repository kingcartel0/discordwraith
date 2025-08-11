import discord
import os
import asyncio
from datetime import datetime

# Target role ID to assign
TARGET_ROLE_ID = 1237977527880777800

# Protected role IDs - users with these roles will be skipped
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

# Guild ID (CARTEL server)
GUILD_ID = 872042429472178208

async def bulk_role_assignment():
    """Assign target role to all users except those with protected roles"""
    
    # Bot setup
    intents = discord.Intents.default()
    intents.guilds = True
    intents.members = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"✅ Bot connected as {bot.user}")
        
        try:
            # Get the guild
            guild = bot.get_guild(GUILD_ID)
            if not guild:
                print(f"❌ Guild {GUILD_ID} not found")
                await bot.close()
                return
            
            print(f"📍 Found guild: {guild.name}")
            
            # Get the target role
            target_role = guild.get_role(TARGET_ROLE_ID)
            if not target_role:
                print(f"❌ Target role {TARGET_ROLE_ID} not found")
                await bot.close()
                return
            
            print(f"🎯 Target role: {target_role.name}")
            
            # Get protected roles for logging
            protected_roles = []
            for role_id in PROTECTED_ROLE_IDS:
                role = guild.get_role(role_id)
                if role:
                    protected_roles.append(role.name)
            
            print(f"🛡️ Protected roles ({len(protected_roles)}): {', '.join(protected_roles)}")
            
            # Get all members
            members = guild.members
            print(f"👥 Total members in guild: {len(members)}")
            
            # Track statistics
            assigned_count = 0
            skipped_protected = 0
            already_had_role = 0
            errors = 0
            
            print(f"\n🚀 Starting bulk role assignment...")
            print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            for member in members:
                try:
                    # Skip bots
                    if member.bot:
                        continue
                    
                    # Check if user already has the target role
                    if target_role in member.roles:
                        already_had_role += 1
                        continue
                    
                    # Check if user has any protected roles
                    user_role_ids = {role.id for role in member.roles}
                    if user_role_ids & PROTECTED_ROLE_IDS:  # Intersection check
                        skipped_protected += 1
                        protected_role_names = [role.name for role in member.roles if role.id in PROTECTED_ROLE_IDS]
                        print(f"⏭️ Skipped {member.display_name} (has: {', '.join(protected_role_names)})")
                        continue
                    
                    # Assign the role
                    await member.add_roles(target_role, reason="Bulk role assignment")
                    assigned_count += 1
                    print(f"✅ Assigned role to {member.display_name}")
                    
                    # Add small delay to avoid rate limiting
                    await asyncio.sleep(0.5)
                    
                except discord.Forbidden:
                    errors += 1
                    print(f"❌ No permission to assign role to {member.display_name}")
                except discord.HTTPException as e:
                    errors += 1
                    print(f"❌ Error assigning role to {member.display_name}: {e}")
                except Exception as e:
                    errors += 1
                    print(f"❌ Unexpected error with {member.display_name}: {e}")
            
            # Print final statistics
            print(f"\n📊 Bulk Role Assignment Complete!")
            print(f"⏰ Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"✅ Roles assigned: {assigned_count}")
            print(f"⏭️ Skipped (protected roles): {skipped_protected}")
            print(f"📝 Already had role: {already_had_role}")
            print(f"❌ Errors: {errors}")
            print(f"👥 Total processed: {len([m for m in members if not m.bot])}")
            
        except Exception as e:
            print(f"❌ Error during bulk role assignment: {e}")
        
        await bot.close()
    
    # Get token and run
    token = os.getenv('DISCORD_TOKEN') or os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ No Discord token found")
        return
    
    try:
        await bot.start(token)
    except Exception as e:
        print(f"❌ Error running bot: {e}")

if __name__ == "__main__":
    print("🎯 Bulk Role Assignment Script")
    print("=" * 50)
    print(f"Target Role ID: {TARGET_ROLE_ID}")
    print(f"Protected Role IDs: {len(PROTECTED_ROLE_IDS)} roles")
    print(f"Guild ID: {GUILD_ID}")
    print("=" * 50)
    
    asyncio.run(bulk_role_assignment())