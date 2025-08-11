#!/usr/bin/env python3
"""
Background Role Assignment Script
Runs continuously and assigns roles in batches to avoid timeouts
"""
import discord
import os
import asyncio
import json
from datetime import datetime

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
PROGRESS_FILE = "role_assignment_progress.json"

def load_progress():
    """Load progress from file"""
    try:
        with open(PROGRESS_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {
            "completed_users": [],
            "assigned_count": 0,
            "skipped_protected": 0,
            "already_had_role": 0,
            "errors": 0,
            "last_processed": None,
            "start_time": datetime.now().isoformat()
        }

def save_progress(progress):
    """Save progress to file"""
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(progress, f, indent=2)

async def background_role_assignment():
    """Background role assignment with progress tracking"""
    
    intents = discord.Intents.default()
    intents.guilds = True
    intents.members = True
    
    bot = discord.Client(intents=intents)
    
    @bot.event
    async def on_ready():
        print(f"🚀 Background Role Assignment Started - {bot.user}")
        
        try:
            # Load previous progress
            progress = load_progress()
            print(f"📊 Loaded progress: {progress['assigned_count']} assigned, {progress['skipped_protected']} skipped")
            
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
            
            print(f"🎯 Target: {target_role.name}")
            print(f"👥 Guild: {guild.name} ({len(guild.members)} members)")
            
            batch_count = 0
            batch_size = 50
            
            for member in guild.members:
                try:
                    # Skip if already processed
                    if member.id in progress["completed_users"]:
                        continue
                    
                    # Skip bots
                    if member.bot:
                        progress["completed_users"].append(member.id)
                        continue
                    
                    # Check if user already has the role
                    if target_role in member.roles:
                        progress["already_had_role"] += 1
                        progress["completed_users"].append(member.id)
                        continue
                    
                    # Check protected roles
                    user_role_ids = {role.id for role in member.roles}
                    if user_role_ids & PROTECTED_ROLE_IDS:
                        progress["skipped_protected"] += 1
                        progress["completed_users"].append(member.id)
                        protected_roles = [role.name for role in member.roles if role.id in PROTECTED_ROLE_IDS]
                        print(f"⏭️ Skipped {member.display_name} (has: {', '.join(protected_roles[:2])})")
                        continue
                    
                    # Assign the role
                    await member.add_roles(target_role, reason="Bulk role assignment")
                    progress["assigned_count"] += 1
                    progress["completed_users"].append(member.id)
                    print(f"✅ [{progress['assigned_count']}] Assigned to {member.display_name}")
                    
                    batch_count += 1
                    
                    # Save progress every batch_size users
                    if batch_count % batch_size == 0:
                        progress["last_processed"] = datetime.now().isoformat()
                        save_progress(progress)
                        print(f"💾 Progress saved - {progress['assigned_count']} assigned, {progress['skipped_protected']} skipped")
                        
                        # Brief pause between batches
                        await asyncio.sleep(2)
                    else:
                        # Small delay between individual assignments
                        await asyncio.sleep(0.3)
                    
                except discord.Forbidden:
                    progress["errors"] += 1
                    progress["completed_users"].append(member.id)
                    print(f"❌ No permission: {member.display_name}")
                except Exception as e:
                    progress["errors"] += 1
                    progress["completed_users"].append(member.id)
                    print(f"❌ Error with {member.display_name}: {e}")
            
            # Final save and summary
            progress["completed_time"] = datetime.now().isoformat()
            save_progress(progress)
            
            print(f"\n🎉 Bulk Role Assignment Complete!")
            print(f"✅ Roles assigned: {progress['assigned_count']}")
            print(f"⏭️ Skipped (protected): {progress['skipped_protected']}")
            print(f"📝 Already had role: {progress['already_had_role']}")
            print(f"❌ Errors: {progress['errors']}")
            
        except Exception as e:
            print(f"❌ Critical error: {e}")
        
        await bot.close()
    
    # Run the bot
    token = os.getenv('DISCORD_TOKEN')
    if token:
        await bot.start(token)
    else:
        print("❌ No Discord token found")

if __name__ == "__main__":
    print("🎯 Background Bulk Role Assignment")
    print("=" * 40)
    asyncio.run(background_role_assignment())