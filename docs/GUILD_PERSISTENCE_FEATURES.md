# Guild-Specific Persistence Features

## Overview
The Discord bot now properly remembers organization and role settings for each individual Discord server (guild). Each server can have its own unique configuration that persists across bot restarts.

## Database Implementation
- **Guild Configuration Database**: Stores server-specific settings in `guild_config.db`
- **Automatic Initialization**: Database tables are created automatically on first run
- **Timestamp Tracking**: Settings include creation and update timestamps

## Guild-Specific Settings

### Organization Setting
- Each server can set its own Star Citizen organization using `!setorg` or `/setorg`
- Settings are stored per-guild in the database
- Users are verified against their server's specific organization
- Fallback to default organization if no guild-specific setting exists

### Verified Role Setting  
- Each server can set its own verified role name using `!setrole` or `/setrole`
- Role assignments use the server-specific role name
- Setup command (`!setup` or `/setup`) creates roles using guild-specific names
- Fallback to default role name if no guild-specific setting exists

## Updated Commands

### Admin Commands (Both Prefix and Slash)
- `!setorg <org_name>` / `/setorg <org_name>` - Sets organization for current server
- `!setrole <role_name>` / `/setrole <role_name>` - Sets verified role for current server  
- `!setup` / `/setup` - Creates verified role using server-specific name

### User Commands
- All verification commands now use guild-specific settings automatically
- Status checks show correct role assignment based on server settings
- Verification process uses the organization set for the current server

## Helper Functions
- `get_guild_organization(guild_id)` - Retrieves organization for specific server
- `get_guild_verified_role(guild_id)` - Retrieves verified role name for specific server
- `load_guild_configurations()` - Loads all guild settings on bot startup

## Data Persistence
- Settings survive bot restarts
- Each Discord server maintains independent configuration
- Database automatically handles conflicts and updates
- Cleanup functions available for maintenance

## Benefits
- Multi-server support with isolated configurations
- No cross-server configuration conflicts
- Persistent storage across bot restarts
- Scalable architecture for multiple organizations