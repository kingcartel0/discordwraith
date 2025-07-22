#!/usr/bin/env python3
"""
Generate Correct Discord Bot Invite URL
The bot needs to be re-invited with applications.commands scope
"""

import discord

# Bot details
APPLICATION_ID = "923243165090197582"
BOT_NAME = "whitelist"

# Required permissions for the CARTEL bot
permissions = discord.Permissions(
    administrator=True,  # Current permission
    send_messages=True,
    read_messages=True,
    embed_links=True,
    attach_files=True,
    read_message_history=True,
    use_external_emojis=True,
    add_reactions=True,
    manage_messages=True,
    manage_roles=True,
    manage_channels=True,
    kick_members=True,
    ban_members=True,
    use_application_commands=True,  # This is not enough - need OAuth2 scope too
)

# Generate OAuth2 URL with applications.commands scope
scopes = ["bot", "applications.commands"]
invite_url = discord.utils.oauth_url(
    client_id=APPLICATION_ID,
    permissions=permissions,
    scopes=scopes
)

print("🔧 DISCORD BOT INVITE URL GENERATOR")
print("=" * 60)
print(f"Bot Name: {BOT_NAME}")
print(f"Application ID: {APPLICATION_ID}")
print()
print("❌ ISSUE IDENTIFIED:")
print("The bot was invited without 'applications.commands' scope.")
print("This prevents slash commands from registering, even with correct permissions.")
print()
print("✅ SOLUTION:")
print("Re-invite the bot using this URL with proper OAuth2 scopes:")
print()
print("🔗 CORRECTED INVITE URL:")
print(invite_url)
print()
print("📋 SCOPES INCLUDED:")
for scope in scopes:
    print(f"  ✓ {scope}")
print()
print("🔑 PERMISSIONS INCLUDED:")
print(f"  ✓ Administrator (value: {permissions.administrator})")
print(f"  ✓ Use Application Commands (value: {permissions.use_application_commands})")
print()
print("⚠️  IMPORTANT:")
print("After re-inviting with this URL, commands should sync immediately.")
print("The bot will retain all existing permissions and functionality.")