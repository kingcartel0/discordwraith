# Set Log Channel Feature

## Overview
The `/setlogchannel` command allows Discord server administrators to configure a specific channel where all successful Star Citizen verification logs will be sent. This replaces the previous hardcoded logging system with guild-specific configuration.

## Implementation Details

### Database Schema
Added `log_channel_id` field to the existing `guild_config` table:
- Type: BIGINT (to store Discord channel IDs)
- Nullable: Yes (NULL means no log channel configured)
- Includes proper database triggers for automatic timestamp updates

### New Slash Command
- **Command**: `/setlogchannel <channel>`
- **Permission**: Administrator only
- **Parameter**: Discord TextChannel (uses Discord's built-in channel selector)
- **Functionality**: Sets the verification log channel for the current guild

### Database Methods
Added to `GuildConfigDatabase` class:
- `set_log_channel(guild_id, channel_id)` - Set log channel for a guild
- `get_log_channel_id(guild_id)` - Retrieve log channel ID for a guild

### Logging Function Updates
Modified `log_verification_to_channel()` function:
- Now accepts `guild_id` parameter
- Uses guild-specific log channel instead of hardcoded channel ID
- Falls back gracefully if no log channel is configured
- Updated all verification flows to pass guild_id parameter

### Help System Integration
Added `/setlogchannel` to both help command sections:
- Admin commands list in `/botinfo`
- Admin commands list in `/help`

## Usage Flow

1. **Admin Setup**: Server administrator runs `/setlogchannel #verification-logs`
2. **Configuration Storage**: Channel ID is stored in database linked to guild ID
3. **Verification Logging**: When users complete verification, logs are sent to the configured channel
4. **Fallback Behavior**: If no channel is configured, logging is skipped gracefully

## Benefits

- **Guild-Specific Configuration**: Each server can set their own log channel
- **Flexible Setup**: Administrators can easily change or remove log channels
- **Backward Compatibility**: Existing guilds continue working without required migration
- **Admin Control**: Only administrators can configure log channels
- **User-Friendly**: Uses Discord's native channel selector interface

## Database Migration
The feature uses automatic database schema updates through existing triggers. No manual migration required.

## Error Handling
- Validates administrator permissions
- Handles database connection errors gracefully
- Provides clear success/error feedback to administrators
- Logs all configuration changes for debugging

## Testing
The implementation has been integrated with the existing bot infrastructure and tested with:
- Database schema verification
- Command registration confirmation
- Integration with existing verification flows
- Help system updates