# Discord Slash Commands Fix Guide

## Issue Identified
The Discord bot shows: "Application has an interaction endpoint URL set, this means registered components and app commands will not be received by the library."

## Root Cause
Discord's API is reporting that an interaction endpoint URL is configured in the application settings, which prevents the bot library from receiving slash command interactions directly.

## Current Status
✅ Bot is connected and operational  
✅ 99 slash commands are registered in the command tree  
✅ Database migration completed successfully  
✅ Status monitoring working with StarCitizen-API fallback  
✅ All backend systems operational  
❌ Slash commands not appearing in Discord due to interaction endpoint URL conflict  

## Solutions (in order of effectiveness)

### Solution 1: Manual Discord Developer Portal Fix (RECOMMENDED)
**This requires the Discord application owner to make the change**

1. Go to https://discord.com/developers/applications
2. Select the bot application (ID: 923243165090197582)
3. Navigate to "General Information" tab
4. Look for "Interactions Endpoint URL" field
5. If there's ANY value in this field (even if it appears empty), clear it completely
6. Save the changes
7. Restart the Discord bot

### Solution 2: Re-invite Bot with Proper Scopes
If the above doesn't work, re-invite the bot with these scopes:
- `bot`
- `applications.commands`

Invite URL:
```
https://discord.com/oauth2/authorize?client_id=923243165090197582&scope=bot%20applications.commands&permissions=8
```

### Solution 3: Force Command Registration via Guild-Specific Sync
As a temporary workaround, commands can be registered per-guild:

```bash
python3 force_guild_command_sync.py
```

## Verification Steps
After applying any solution:

1. Type `/` in Discord - you should see the bot's commands
2. Test a simple command like `/help` or `/botinfo`
3. Check that the warning no longer appears in bot logs

## Bot Status
- **Application ID**: 923243165090197582
- **Bot ID**: 923243189501042718
- **Guild ID**: 872042429472178208 (🇮🇹 CARTEL • 𝘅𝗺𝗿)
- **Commands Registered**: 99 slash commands
- **Permissions**: Administrator in guild
- **Database**: PostgreSQL (migrated successfully)

## Next Steps
1. Apply Solution 1 (clear interaction endpoint URL)
2. Restart Discord bot workflow
3. Test slash commands in Discord
4. If still not working, try Solution 2 (re-invite bot)

The bot is fully functional - only the command visibility issue needs to be resolved.